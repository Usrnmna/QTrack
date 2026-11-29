"""Local plan library. Callers supply the directory and own the desktop UI."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .editing import JointLimits, quantities, serialize
from .importer import MAX_BYTES, parse_plan, read_export


class LibraryFailure(ValueError):
    """A library operation failed before a new entry or name could be published."""


@dataclass(frozen=True)
class Entry:
    """Stable database identity and display metadata, independent of the source path."""
    id: int
    name: str
    parts: int


def _name(value):
    """Normalize display names without interpreting any portion as a filename."""
    value = value.strip()
    if not value or any(ord(char) < 32 for char in value):
        raise LibraryFailure("Enter a nonempty plan name without control characters.")
    return value


class PlanLibrary:
    """Store original export bytes and their display metadata in one SQLite row."""

    def __init__(self, directory: Path):
        self.path = directory / "plans.sqlite3"

    @contextmanager
    def _transaction(self):
        """Close every connection and commit or roll back before returning to the UI."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=1)) as db, db:
                db.execute("""CREATE TABLE IF NOT EXISTS plans (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    parts INTEGER NOT NULL, source BLOB NOT NULL)""")
                # Existing Phase 2 rows retain the exact imported bytes in plans.source.
                db.execute("""CREATE TABLE IF NOT EXISTS revisions (
                    id INTEGER PRIMARY KEY REFERENCES plans(id), content BLOB NOT NULL)""")
                db.execute("""CREATE TABLE IF NOT EXISTS origins (
                    id INTEGER PRIMARY KEY REFERENCES plans(id), path TEXT)""")
                db.execute("""CREATE TABLE IF NOT EXISTS stock (
                    definition TEXT PRIMARY KEY, pieces INTEGER NOT NULL CHECK(pieces >= 0))""")
                db.execute("""CREATE TABLE IF NOT EXISTS trash (
                    id INTEGER PRIMARY KEY REFERENCES plans(id))""")
                yield db
        except (OSError, sqlite3.Error) as exc:
            raise LibraryFailure(f"Cannot access {self.path}: {exc}") from exc

    def entries(self, *, query="", kind="active", order="name"):
        """List committed metadata matching the chosen collection, display name and sort order."""
        if not self.path.exists():
            return []
        # Imports made before origins existed have a preserved source but no path row.
        imported = "(origins.id IS NULL OR origins.path IS NOT NULL)"
        collections = {"active": "trash.id IS NULL", "trash": "trash.id IS NOT NULL",
                       "imported": f"trash.id IS NULL AND {imported}",
                       "local": f"trash.id IS NULL AND NOT {imported}"}
        ordering = {"name": "name COLLATE NOCASE, plans.id", "newest": "plans.id DESC",
                    "parts": "parts DESC, name COLLATE NOCASE, plans.id"}
        with self._transaction() as db:
            rows = db.execute(f"""SELECT plans.id, name, parts FROM plans
                                  LEFT JOIN origins USING(id) LEFT JOIN trash USING(id)
                                  WHERE {collections[kind]} ORDER BY {ordering[order]}""")
            needle = query.strip().casefold()
            return [Entry(*row) for row in rows if needle in row[1].casefold()]

    def duplicate(self, key):
        """Copy the committed working bytes and count to a new, independently editable local row."""
        with self._transaction() as db:
            row = db.execute("""INSERT INTO plans (name,parts,source)
                                SELECT name || ' (copy)', parts, coalesce(content,source)
                                FROM plans LEFT JOIN revisions USING(id)
                                WHERE id=? AND id NOT IN (SELECT id FROM trash)
                                RETURNING id,name,parts""", (key,)).fetchone()
            if row is None:
                raise LibraryFailure("The selected plan is no longer in the active library.")
            db.execute("INSERT INTO origins VALUES(?,NULL)", (row[0],))
            return Entry(*row)

    def set_trashed(self, key, trashed):
        """Change collection membership without rewriting saved bytes, origin path or project ID."""
        with self._transaction() as db:
            if trashed:
                row = db.execute("""INSERT INTO trash SELECT id FROM plans WHERE id=?
                                    AND id NOT IN (SELECT id FROM trash) RETURNING id""",
                                 (key,)).fetchone()
            else:
                row = db.execute("DELETE FROM trash WHERE id=? RETURNING id", (key,)).fetchone()
            if row is None:
                raise LibraryFailure("This project's library location changed. Refresh the list.")

    def stock(self):
        """Read shared piece counts without creating a file for a new profile."""
        if not self.path.exists():
            return {}
        with self._transaction() as db:
            return dict(db.execute("SELECT definition, pieces FROM stock"))

    def set_stock(self, key, pieces):
        """Change one qualified article count without overwriting other stock or plan revisions."""
        if type(pieces) is not int or not 0 <= pieces <= 2**31 - 1:
            raise LibraryFailure("Enter a whole quantity between 0 and 2147483647.")
        with self._transaction() as db:
            if pieces:
                db.execute("INSERT INTO stock VALUES(?,?) ON CONFLICT(definition) DO UPDATE "
                           "SET pieces=excluded.pieces", (key, pieces))
            else:
                db.execute("DELETE FROM stock WHERE definition=?", (key,))

    def requirements(self, plan):
        """Return required, owned and missing pieces for every definition in this plan."""
        owned = self.stock()
        return {key: (count, owned.get(key, 0), max(0, count - owned.get(key, 0)))
                for key, count in quantities(plan).items()}

    def import_file(self, path: Path):
        """Validate once, then atomically save those same bytes, name and count."""
        return self.import_snapshot(path, read_export(path))

    def import_snapshot(self, path, raw):
        """Keep the exact bytes previously inspected, even if the picker source has changed."""
        plan = parse_plan(raw)
        name = _name(path.stem)
        with self._transaction() as db:
            row = db.execute("INSERT INTO plans(name,parts,source) VALUES(?,?,?)",
                             (name, len(plan.parts), raw))
            entry = Entry(row.lastrowid, name, len(plan.parts))
            db.execute("INSERT INTO origins VALUES(?,?)", (entry.id, str(path.resolve())))
        return entry, plan

    def reopen(self, key):
        """Read one committed snapshot and validate it against the installed catalog."""
        with self._transaction() as db:
            row = db.execute("""SELECT name, parts, coalesce(content,source) FROM plans
                              LEFT JOIN revisions USING(id) WHERE id=? AND id NOT IN (SELECT id FROM trash)""", (key,)).fetchone()
        if row is None:
            raise LibraryFailure("The selected plan is missing from the library.")
        name, count, source = row
        plan = parse_plan(source)
        if len(plan.parts) != count:
            raise LibraryFailure(f"Saved part count does not match the contents of {name}.")
        return Entry(key, name, count), plan

    def rename(self, key, name):
        """Commit the display name by stable ID, preserving the private export bytes."""
        name = _name(name)
        with self._transaction() as db:
            row = db.execute("UPDATE plans SET name=? WHERE id=? AND id NOT IN (SELECT id FROM trash) RETURNING parts",
                             (name, key)).fetchone()
            if row is None:
                raise LibraryFailure("The selected plan is missing from the library.")
        return Entry(key, name, row[0])

    def original(self, key):
        """Recover the immutable import (or first save of a native layout) byte for byte."""
        with self._transaction() as db:
            row = db.execute("SELECT source FROM plans WHERE id=?", (key,)).fetchone()
        if row is None:
            raise LibraryFailure("The selected plan is missing from the library.")
        return row[0]

    def protect_destination(self, path):
        """Guard source paths, library files and byte-identical pre-Phase-3 imports."""
        dest = path.resolve()
        if dest in [self.path.resolve().with_name(self.path.name + suffix)
                    for suffix in ("", "-journal", "-wal", "-shm")]:
            raise LibraryFailure("Choose a destination outside the library database files.")
        if self.path.exists():
            with self._transaction() as db:
                if db.execute("SELECT 1 FROM origins WHERE path=?", (str(dest),)).fetchone():
                    raise LibraryFailure("Choose another destination to preserve the original source.")
                # Phase 2 recorded source bytes but no pathname. Recognize that original
                # before replacing an existing export, even after a process restart.
                if dest.is_file() and dest.stat().st_size <= MAX_BYTES:
                    if db.execute("""SELECT 1 FROM plans LEFT JOIN origins USING(id)
                                     WHERE origins.id IS NULL AND source=? LIMIT 1""",
                                  (read_export(dest),)).fetchone():
                        raise LibraryFailure("Choose another destination to preserve the original bytes.")

    def save(self, key, name, plan, expected, *, limits=JointLimits()):
        """Commit validated working bytes and count together, rejecting concurrent layout changes."""
        raw = serialize(plan, limits=limits)
        parse_plan(raw)
        with self._transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            if key is None:
                name = _name(name)
                key = db.execute("INSERT INTO plans(name,parts,source) VALUES(?,?,?)",
                                 (name, len(plan.parts), raw)).lastrowid
                db.execute("INSERT INTO origins VALUES(?,NULL)", (key,))
            else:
                row = db.execute("""SELECT name,coalesce(content,source) FROM plans
                                    LEFT JOIN revisions USING(id) WHERE id=? AND id NOT IN (SELECT id FROM trash)""", (key,)).fetchone()
                if row is None or parse_plan(row[1]) != expected:
                    raise LibraryFailure("Saved layout changed elsewhere. Export your edits before reopening.")
                name = row[0]
                db.execute("INSERT OR REPLACE INTO revisions VALUES(?,?)", (key, raw))
                db.execute("UPDATE plans SET parts=? WHERE id=?", (len(plan.parts), key))
        return Entry(key, name, len(plan.parts))
