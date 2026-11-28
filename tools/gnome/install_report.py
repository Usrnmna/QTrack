"""Summarize a completed installed lifecycle run; retain hashes of its full local traces."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def summarize(out):
    """Require complete task audits and link each launch to its active binary and committed layout."""
    packages = {}
    for archive in sorted((out / "media").glob("trackplanner-*.pyz")):
        with ZipFile(archive) as z:
            manifest = json.loads(z.read("release.json"))
            source = {k: v["sha256"] for k, v in manifest["files"].items()
                      if k.startswith("packages/trackplanner/")}
            packages[manifest["version"]] = dict(filename=archive.name, sha256=digest(archive),
                bytes=archive.stat().st_size, manifest_sha256=sha256(z.read("release.json")).hexdigest(),
                app_sources=source, build_inputs=manifest.get("build_inputs", {}),
                host_libraries=manifest["system_libraries"], catalog=manifest["catalog"])
    settings = digest(out / "settings-before.conf")
    assert digest(out / "settings-after.conf") == settings
    backup = digest(out / "backup-copy/plans.sqlite3")
    assert digest(out / "data/TrackPlanner/plans.sqlite3") == backup
    assert not (out / "data/org.trackplanner.TrackPlanner").exists()
    assert not (out / "data/applications/org.trackplanner.TrackPlanner.desktop").exists()
    report = dict(raw_directory=str(out), environment=(out / "os-release").read_text().splitlines()[0],
                  gnome=(out / "gnome-version").read_text().strip(), packages=packages,
                  filter_control=(out / "filter.log").read_text().splitlines(),
                  qt_dialog_settings_before_and_after_upgrade=settings,
                  library_backup_and_surviving_library_sha256=backup,
                  working_snapshots={}, installer_runs={}, app_launches={})
    for mode in ("clean","damaged","update","removal","first","failed","upgrade",
                 "disabled","missing","restored","command","backup","clean-final","remove-final",
                 "fresh-file","again-file","fresh-missing","again-missing"):
        directory = out / mode
        audit = json.loads((directory / "audit.json").read_bytes())
        assert not audit["violations"] and not audit["listeners_or_local_binds"] and not audit["ip_calls"]
        trace = directory / "trace.log"
        result = dict(traced_tasks=audit["traced_tasks"], socket_operations=audit["socket_operations"],
                      ip_attempts=audit["ip_calls"], listeners=audit["listeners_or_local_binds"],
                      unix_peers=audit["unix_peer_attempts"], violations=audit["violations"],
                      executions=audit["executions"], executable_mappings=audit["executable_files"],
                      audit_sha256=digest(directory / "audit.json"), trace_sha256=digest(trace))
        if mode in ("clean", "damaged", "update", "removal", "clean-final", "remove-final"):
            result["expected_exit"] = 1 if mode == "damaged" else 0
            result["output"] = (directory / "output.log").read_text().splitlines()
            report["installer_runs"][mode] = result
        else:
            measured = json.loads((directory / "result.json").read_bytes())
            # Match the process that owned the QWidget to its successful exec in the trace.
            prefix = f'{measured["pid"]} execve("{measured["python"]}",'
            with trace.open(errors="replace") as lines:
                assert any(line.startswith(prefix) for line in lines), measured["pid"]
            assert measured["python"] in audit["executions"]
            assert any(p.startswith(measured["plugins"] + "/platforms/libqwayland.so")
                       for p in audit["executable_files"])
            saved = measured.pop("saved")
            key = sha256(json.dumps(saved, sort_keys=True).encode()).hexdigest()
            report["working_snapshots"][key] = saved
            report["app_launches"][mode] = dict(**measured, snapshot_sha256=key, trace=result)
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1]).resolve()), indent=2))
