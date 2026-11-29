"""Package an existing QTrack Ubuntu release payload for installation with APT."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

from manage import desktop_entry, stage_release


def dependencies(libraries):
    """Resolve each host ELF dependency to its owning package on the Ubuntu build target."""
    paths = sorted({str(Path(library).resolve(strict=True)) for library in libraries})
    owners = subprocess.check_output(["dpkg-query", "--search", *paths], text=True)
    packages = {}
    for line in owners.splitlines():
        owner, _, path = line.partition(": ")
        if path in paths:
            packages[path] = owner.removesuffix(":amd64")
    missing = set(paths) - packages.keys()
    if missing:
        raise ValueError(f"Missing Debian package owners for {sorted(missing)}")
    return ", ".join(sorted(set(packages.values())))


def build(bundle_path, output):
    """Verify the zipapp payload and assemble a root-owned package without installing it."""
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        root = Path(temporary) / "package"
        app = root / "usr/lib/qtrack"
        app.mkdir(parents=True)
        with ZipFile(bundle_path) as bundle:
            release = stage_release(bundle, app)
        manifest = json.loads((app / "release.json").read_bytes())
        # Debian sorts a tilde before the final release with the same version.
        version = release.replace("-", "~", 1)
        subprocess.run(["dpkg", "--validate-version", version], check=True)
        launcher = root / "usr/bin/qtrack"
        launcher.parent.mkdir()
        launcher.symlink_to("../lib/qtrack/qtrack")
        entry = root / "usr/share/applications/org.trackplanner.TrackPlanner.desktop"
        entry.parent.mkdir(parents=True)
        entry.write_text(desktop_entry(Path("/usr/bin/qtrack")))
        doc = root / "usr/share/doc/qtrack"
        doc.mkdir(parents=True)
        shutil.copyfile(Path(__file__).resolve().parents[2] / "LICENSE", doc / "copyright")
        control = root / "DEBIAN/control"
        control.parent.mkdir()
        control.write_text(
            f"Package: qtrack\nVersion: {version}\nArchitecture: amd64\n"
            "Section: graphics\nPriority: optional\n"
            "Maintainer: Usrnmna <8619638+Usrnmna@users.noreply.github.com>\n"
            "Homepage: https://github.com/Usrnmna/QTrack\n"
            f"Depends: {dependencies(manifest['system_libraries'])}\n"
            "Description: Offline model railway layout planner\n"
            " Design, measure and check sectional track on Ubuntu 26.04 GNOME Wayland.\n"
        )
        name = f"qtrack_{version}_amd64.deb"
        pending = Path(temporary) / name
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zgzip", "--build", root, pending],
                       env={**os.environ, "SOURCE_DATE_EPOCH": "315532800"}, check=True)
        archive = output / name
        pending.replace(archive)
        with archive.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        archive.with_suffix(".deb.sha256").write_text(f"{digest}  {name}\n")
        print(archive, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    # System payload permissions must be independent of the packager's shell umask.
    os.umask(0o022)
    build(args.bundle, args.output or args.bundle.parent)
