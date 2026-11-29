"""Build a deterministic Ubuntu amd64 zipapp from the pinned, locally prepared runtime."""
import argparse
from hashlib import sha256
from importlib.metadata import version as package_version
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import sysconfig
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from trackplanner.catalog_db import validate


def inputs():
    """Select the Python distribution, Widgets bindings and desktop plugins used on Ubuntu."""
    std = Path(sysconfig.get_path("stdlib"))
    site = Path(sysconfig.get_path("purelib"))
    files = {"bin/python3.14": Path(sys._base_executable).resolve(),
             "qtrack": HERE / "trackplanner", "trackplanner": HERE / "trackplanner",
             "packages/qtrack.py": ROOT / "qtrack.py", "start.py": HERE / "start.py"}
    for path in std.rglob("*"):
        rel = path.relative_to(std)
        if not rel.parts[0].startswith("config-") and path.is_file() and not ({"__pycache__", "test", "tests", "dist-packages", "ensurepip",
                                    "site-packages", "idlelib", "tkinter"} & set(rel.parts)):
            files[f"lib/python3.14/{rel}"] = path
    for path in (ROOT / "trackplanner").iterdir():
        if path.suffix in {".py", ".json", ".sqlite3"}:
            files[f"packages/trackplanner/{path.name}"] = path
    patterns = ["shiboken6/*.py", "shiboken6/*.so*", "PySide6/*.py",
                "PySide6/libpyside6.abi3.so.*", "*6*dist-info/METADATA",
                "PySide6/Qt/lib/libicu*.so.73"]
    patterns += [f"PySide6/Qt{module}.abi3.so" for module in ("Core", "Gui", "Widgets", "Test", "DBus")]
    patterns += [f"PySide6/Qt/lib/libQt6{module}.so.6" for module in
                 ("Core", "Gui", "Widgets", "Test", "DBus", "Svg", "WaylandClient", "OpenGL")]
    plugins = ["platforms/libqwayland", "platformthemes/libqgtk3", "iconengines/libqsvgicon",
               "wayland-shell-integration/libxdg-shell", "wayland-decoration-client/libadwaita",
               "wayland-graphics-integration-client/libqt-plugin-wayland-egl",
               "imageformats/libqjpeg", "imageformats/libqsvg", "imageformats/libqico",
               "imageformats/libqgif"]
    patterns += ["PySide6/Qt/plugins/" + name + ".so" for name in plugins]
    for pattern in patterns:
        matches = sorted(site.glob(pattern))
        if not matches:
            raise ValueError(f"Missing runtime input {pattern}")
        for path in matches:
            files[f"packages/{path.relative_to(site)}"] = path
    for name in ("GPL-3", "LGPL-3"):
        files["notices/" + name] = Path("/usr/share/common-licenses") / name
    for pkg in ("python3.14", "libqt6core6t64", "libqt6svg6", "libqt6waylandclient6", "libicu78"):
        files[f"notices/{pkg}.copyright"] = Path("/usr/share/doc") / pkg / "copyright"
    files["notices/COMPONENTS.txt"] = HERE / "COMPONENTS.txt"
    files["notices/ICU-73.txt"] = HERE / "notices/ICU-73.txt"
    return files


def system_libraries(files):
    """Resolve ELF dependency closure on the build target; exclude private libraries by path."""
    site = Path(sysconfig.get_path("purelib"))
    library_dirs = [site / "PySide6/Qt/lib", site / "PySide6", site / "shiboken6"]
    env = dict(os.environ, LD_LIBRARY_PATH=os.pathsep.join(map(str, library_dirs)))
    bundled = {v.resolve() for v in files.values()}
    host = set()
    for name, path in files.items():
        if not (name == "bin/python3.14" or ".so" in path.name):
            continue
        listing = subprocess.check_output(["ldd", str(path)], env=env, text=True)
        if "not found" in listing:
            raise ValueError(f"Unresolved library for {name}: {listing}")
        for match in re.findall(r"(?:=> |^\s*)(/\S+) \(0x", listing, re.M):
            real = Path(match).resolve()
            if real.is_relative_to(site) and real not in bundled:
                raise ValueError(f"Missing private dependency {real} for {name}")
            if real not in bundled:
                host.add(match)
    return sorted(host)


def build(release, output):
    """Write a fixed-order archive and external checksum. Manifest identifies every input byte."""
    if (platform.python_version(), package_version("PySide6-Essentials"), package_version("shiboken6"),
            platform.machine(), platform.freedesktop_os_release()["VERSION_ID"]) != (
            "3.14.4", "6.12.0", "6.12.0", "x86_64", "26.04"):
        raise ValueError("Use the pinned Ubuntu amd64 build environment")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}(?:-[a-z0-9.-]+)?", release):
        raise ValueError("Invalid version")
    # YAML is a build-host dependency only. The private viewer runtime reads SQLite or JSON.
    subprocess.run([sys._base_executable, str(ROOT / "tools/catalog_records.py"), "check"], check=True)
    catalog = validate()
    paths = inputs()
    manifest = dict(version=release, ubuntu="26.04", architecture="x86_64",
                    python="3.14.4", pyside6_essentials="6.12.0", shiboken6="6.12.0",
                    catalog=catalog, system_libraries=system_libraries(paths), files={},
                    build_inputs={p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                                  for p in [Path(__file__).resolve(), HERE / "manage.py",
                                            ROOT / "requirements.txt", ROOT / ".python-version",
                                            ROOT / "tools/catalog_records.py", ROOT / "catalog/systems.yaml",
                                            *sorted((ROOT / "catalog/parts").glob("*.toml"))]})
    output.mkdir(exist_ok=True, parents=True)
    archive = output / f"qtrack-{release}-ubuntu-amd64.pyz"
    def put(bundle, name, data):
        info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        info.external_attr = 0o100644 << 16
        bundle.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    temporary = archive.with_suffix(".tmp")
    with ZipFile(temporary, "w") as bundle:
        put(bundle, "__main__.py", (HERE / "manage.py").read_bytes())
        for key, path in sorted(paths.items()):
            data = path.read_bytes()
            manifest["files"][key] = dict(sha256=sha256(data).hexdigest(),
                                          executable=key in {"bin/python3.14", "qtrack", "trackplanner"})
            put(bundle, "payload/" + key, data)
        put(bundle, "release.json", (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    temporary.replace(archive)
    checksum = sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".pyz.sha256").write_text(f"{checksum}  {archive.name}\n")
    print(archive, checksum)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("version")
    cli.add_argument("--output", type=Path, default=ROOT / "dist")
    args = cli.parse_args()
    build(args.version, args.output)
