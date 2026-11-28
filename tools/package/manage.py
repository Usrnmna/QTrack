"""Offline per-user installation and removal. Run as the main module of the release zipapp."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile
from zipfile import ZipFile, BadZipFile
import zlib

APP_ID = "org.trackplanner.TrackPlanner"
MARK = "TrackPlanner offline installation v1\n"


def desktop_entry(target, name="QTrack"):
    """Quote the absolute Exec path using the desktop-entry and Exec escape layers."""
    value = str(target)
    if any(ord(c) < 32 for c in value):
        raise ValueError("Install path contains control characters")
    value = "".join("\\" + c if c in '\\"$`' else c for c in value)
    value = value.replace("\\", "\\\\").replace("%", "%%")
    return (f"[Desktop Entry]\nType=Application\nName={name}\n"
            f'Exec="{value}"\nIcon=applications-engineering\nTerminal=false\n'
            "Categories=Graphics;Engineering;\nStartupNotify=false\nDBusActivatable=false\n")


@contextmanager
def install_lock(parent):
    """Serialize installation, upgrade and removal using the stable parent directory inode."""
    fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def stage_release(bundle, stage):
    """Verify each extracted regular file before publishing anything in the live install."""
    release = json.loads(bundle.read("release.json"))
    version = release["version"]
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}(?:-[a-z0-9.-]+)?", version):
        raise ValueError("Invalid release version")
    if platform.machine() != release["architecture"] or platform.freedesktop_os_release().get(
            "VERSION_ID") != release["ubuntu"] or platform.freedesktop_os_release()["ID"] != "ubuntu":
        raise ValueError("This bundle requires Ubuntu 26.04 on x86-64")
    missing = [name for name in release["system_libraries"] if not Path(name).is_file()]
    if missing:
        raise ValueError("Missing Ubuntu runtime libraries: " + ", ".join(missing))
    for name, record in release["files"].items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Invalid payload path {name}")
        path = stage / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with bundle.open("payload/" + name) as src, path.open("xb") as dest:
            shutil.copyfileobj(src, dest)
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != record["sha256"]:
                raise ValueError(f"Checksum mismatch for {name}")
        path.chmod(0o755 if record["executable"] else 0o644)
    (stage / "release.json").write_bytes(bundle.read("release.json"))
    return version


def manage(command, bundle_path):
    """Stage below the install root on one filesystem. One symlink replace commits an upgrade."""
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share").resolve()
    data.mkdir(parents=True, exist_ok=True)
    root = data / APP_ID
    marker = root / ".managed"
    entry = data / "applications" / (APP_ID + ".desktop")
    current = root / "current"
    # Keep the desktop Exec valid on both sides of the atomic release switch.
    target = current / "trackplanner"
    content = desktop_entry(target).encode()
    legacy = desktop_entry(target, "Native Offline TrackPlanner").encode()
    with install_lock(data):
        if root.is_symlink() or (root.exists() and
                (not marker.is_file() or marker.read_text() != MARK)):
            raise ValueError(f"Unmanaged installation directory: {root}")
        if entry.is_symlink():
            raise ValueError(f"Unmanaged desktop entry: {entry}")
        previous = entry.read_bytes() if entry.exists() else None
        if previous not in (None, content, legacy):
            raise ValueError(f"Unmanaged desktop entry: {entry}")
        if command == "remove":
            if root.exists():
                entry.unlink(missing_ok=True)
                shutil.rmtree(root)
            print(f"Removed managed installation. Plan library: {data / 'TrackPlanner'}")
            return
        created = not root.exists()
        if created:
            root.mkdir()
            marker.write_text(MARK)
        published = None
        try:
            with tempfile.TemporaryDirectory(dir=root, prefix=".stage-") as tmp:
                pending = Path(tmp)
                stage = pending / "payload"
                stage.mkdir()
                with ZipFile(bundle_path) as bundle:
                    version = stage_release(bundle, stage)
                destination = root / version
                if destination.exists():
                    if (destination / "release.json").read_bytes() != (stage / "release.json").read_bytes():
                        raise ValueError(f"Different payload already uses version {version}")
                    for name, record in json.loads((stage / "release.json").read_bytes())["files"].items():
                        with (destination / name).open("rb") as stream:
                            if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
                                raise ValueError(f"Installed file differs: {name}")
                else:
                    stage.rename(destination)
                    published = destination
                entry.parent.mkdir(parents=True, exist_ok=True)
                (pending / "next").symlink_to(version, target_is_directory=True)
                if previous != content:
                    (pending / "desktop").write_bytes(content)
                    os.replace(pending / "desktop", entry)
                try:
                    os.replace(pending / "next", current)
                except OSError:
                    if previous is None:
                        entry.unlink(missing_ok=True)
                    elif previous != content:
                        (pending / "desktop").write_bytes(previous)
                        os.replace(pending / "desktop", entry)
                    raise
        except BaseException:
            if created:
                shutil.rmtree(root)
            elif published and current.resolve() != published:
                shutil.rmtree(published)
            raise
    print(f"Installed {version} at {destination}\nLauncher: {current / 'qtrack'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "remove"))
    try:
        manage(parser.parse_args().command, sys.argv[0])
    except (OSError, ValueError, BadZipFile, KeyError, zlib.error) as error:
        sys.exit(f"QTrack installation failed: {error}")
