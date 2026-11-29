"""Build and verify the installed sectional catalog with the Python standard library."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import tempfile

SCHEMA = 6
SOURCE = Path(__file__).with_name("catalog.json")
DATABASE = SOURCE.with_suffix(".sqlite3")
MANIFEST = SOURCE.with_name("catalog-manifest.json")


def digest(path):
    """Return the SHA-256 of a catalog resource."""
    return sha256(path.read_bytes()).hexdigest()


def read_database(path, manifest):
    """Read a complete immutable catalog. Reject inconsistent metadata, rows or file bytes."""
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA or manifest["schema"] != SCHEMA:
            raise ValueError("unsupported catalog database schema")
        revision, source_hash = db.execute("SELECT * FROM metadata").fetchone() or (None,)*2
        if (revision, source_hash) != (manifest["revision"], manifest["source_sha256"]):
            raise ValueError("stale catalog revision or source digest")
        libraries = {}
        for lib, width, scale, series, gauge, rails, power, profile, brand_id, brand in db.execute(
                "SELECT id,width_m,scale,series,gauge_m,rail_count,power_system,connector_profile,brand_id,brand FROM libraries"):
            spec = dict(width_m=width, scale=scale, series=series, gauge_m=gauge, rail_count=rails, power_system=power, brand_id=brand_id, brand=brand, parts={})
            if profile is not None:
                spec["connector_profile"] = profile
            libraries[lib] = spec
        rows = db.execute("SELECT library,id,dimensions FROM definitions ORDER BY library,id")
        for lib, full_id, dimensions in rows:
            if lib not in libraries or not full_id.startswith(lib + "."):
                raise ValueError(f"invalid catalog key {full_id!r}")
            libraries[lib]["parts"][full_id[len(lib)+1:]] = json.loads(dimensions)
    keys = sorted(f"{lib}.{key}" for lib, spec in libraries.items() for key in spec["parts"])
    if keys != manifest["definitions"]:
        raise ValueError("incomplete catalog definition index")
    if digest(path) != manifest["database_sha256"]:
        raise ValueError("catalog database checksum mismatch")
    return {"revision": revision, "libraries": libraries}


def generate(source, database, manifest):
    """Create a deterministic fresh SQLite image and publish its manifest after validation."""
    data = json.loads(source.read_bytes())
    with tempfile.TemporaryDirectory(dir=database.parent) as tmp:
        image = Path(tmp) / "catalog.sqlite3"
        index = []
        with closing(sqlite3.connect(image)) as db, db:
            db.executescript(f"""
                PRAGMA page_size=4096;
                PRAGMA user_version={SCHEMA};
                CREATE TABLE metadata(revision TEXT, source_sha256 TEXT);
                CREATE TABLE libraries(id TEXT PRIMARY KEY, width_m REAL NOT NULL, scale TEXT NOT NULL,
                                      series TEXT NOT NULL, gauge_m REAL NOT NULL, rail_count INTEGER NOT NULL,
                                      power_system TEXT NOT NULL CHECK(power_system IN ('AC','DC','Unpowered')), connector_profile TEXT,
                                      brand_id TEXT NOT NULL, brand TEXT NOT NULL);
                CREATE TABLE definitions(library TEXT REFERENCES libraries(id), id TEXT PRIMARY KEY,
                                         dimensions TEXT NOT NULL);
                CREATE INDEX by_library ON definitions(library,id);
            """)
            db.execute("INSERT INTO metadata VALUES(?,?)",
                       (data["revision"], digest(source)))
            for lib, spec in sorted(data["libraries"].items()):
                db.execute("INSERT INTO libraries VALUES(?,?,?,?,?,?,?,?,?,?)",
                           (lib, spec["width_m"], spec["scale"], spec["series"], spec["gauge_m"],
                            spec["rail_count"], spec["power_system"], spec.get("connector_profile"),
                            spec["brand_id"], spec["brand"]))
                for key, item in sorted(spec["parts"].items()):
                    full_id = f"{lib}.{key}"
                    index.append(full_id)
                    db.execute("INSERT INTO definitions VALUES(?,?,?)",
                               (lib, full_id, json.dumps(item, sort_keys=True)))
        metadata = dict(schema=SCHEMA, revision=data["revision"], definitions=sorted(index),
                        source_sha256=digest(source), database_sha256=digest(image))
        if read_database(image, metadata) != data:
            raise ValueError("generated geometry differs from packaged definitions")
        record = Path(tmp) / "manifest.json"
        record.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        os.replace(image, database)
        os.replace(record, manifest)


def validate(source=SOURCE, database=DATABASE, manifest=MANIFEST):
    """Require exact source and database identities and equal decoded definitions for packaging."""
    metadata = json.loads(manifest.read_bytes())
    if digest(source) != metadata["source_sha256"]:
        raise ValueError("stale catalog source checksum")
    if read_database(database, metadata) != json.loads(source.read_bytes()):
        raise ValueError("database differs from packaged catalog")
    return metadata


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("generate", "validate"))
    if cli.parse_args().command == "generate":
        generate(SOURCE, DATABASE, MANIFEST)
    print(json.dumps(validate(), indent=2))
