"""Compile the editable YAML system index and TOML part tables into the offline catalog."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from trackplanner import catalog_db
from trackplanner.catalog import resolve_catalog


class IndexLoader(yaml.SafeLoader):
    """Read ordinary YAML records and reject repeated fields instead of silently overriding one."""

    def construct_mapping(self, node, deep=False):
        """Return a unique-key mapping or raise an error with the duplicate field's line."""
        mapping = super().construct_mapping(node, deep)
        if len(mapping) != len(node.value):
            raise ValueError(f"Repeated YAML field in record starting at line {node.start_mark.line+1}")
        return mapping


def read_records(directory):
    """Read the system metadata and dimensional tables, resolving shared passive parts by ID."""
    index = yaml.load((directory / "systems.yaml").read_text(encoding="utf-8"), Loader=IndexLoader)
    libraries, selections, files = {}, {}, set()
    for row in index["systems"]:
        system = dict(row)
        key = system.pop("id")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) or key in libraries:
            raise ValueError(f"Invalid or duplicate system ID {key!r}")
        libraries[key] = system
        if "parts_from" in system:
            selections[key] = system.pop("parts_from"), system.pop("include")
            continue
        path = directory / "parts" / f"{key}.toml"
        files.add(path)
        with path.open("rb") as stream:
            parts = tomllib.load(stream)["parts"]
        if not parts:
            raise ValueError(f"{path} contains no part tables")
        for part_id, part in parts.items():
            if not re.fullmatch(r"[A-Za-z0-9_-]+", part_id):
                raise ValueError(f"{path}: invalid part ID {part_id!r}")
            for field in ("length", "radius", "outer_radius", "inner_radius", "second_radius", "sweep", "deck_width",
                          "other_length", "inner_sweep", "outer_sweep", "entry_lead", "exit_lead", "outer_lead"):
                if field in part and not (math.isfinite(part[field]) and part[field] > 0):
                    raise ValueError(f"{key}.{part_id}: expected a positive {field}")
        system["parts"] = parts
    if files != set((directory / "parts").glob("*.toml")):
        raise ValueError("A part table has no corresponding system in systems.yaml")
    for key, (source, ids) in selections.items():
        if not ids or len(ids) != len(set(ids)) or source in selections:
            raise ValueError(f"Invalid shared part selection for {key}")
        libraries[key]["parts"] = {i: libraries[source]["parts"][i] for i in ids}
    return {"revision": index["revision"], "libraries": libraries}


def compile_catalog(command, records, destination):
    """Check source parity or publish validated resources with the integrity manifest last."""
    data = read_records(records)
    if command == "check":
        if data != json.loads((destination / "catalog.json").read_bytes()):
            raise ValueError("Stale catalog. Run tools/catalog_records.py generate")
        catalog_db.validate(*(destination / p.name for p in
                              (catalog_db.SOURCE, catalog_db.DATABASE, catalog_db.MANIFEST)))
        return
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)
        source, image, manifest = [stage / p.name for p in
                                   (catalog_db.SOURCE, catalog_db.DATABASE, catalog_db.MANIFEST)]
        source.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                          encoding="utf-8")
        catalog_db.generate(source, image, manifest)
        # Exercise the same full geometry construction used by the installed application.
        catalog = resolve_catalog(stage)
        if catalog.backend != "sqlite":
            raise ValueError(catalog.diagnostic)
        for resource in (source, image, manifest):
            os.replace(resource, destination / resource.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("check", "generate"))
    try:
        compile_catalog(cli.parse_args().command, ROOT / "catalog", catalog_db.SOURCE.parent)
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError) as exc:
        cli.exit(1, f"Catalog error: {exc}\n")
