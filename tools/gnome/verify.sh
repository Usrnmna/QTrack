#!/usr/bin/env bash
# Run on the logged-in Ubuntu GNOME desktop, from any working directory.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
mkdir -p .verification
out=$(mktemp -d "$root/.verification/run-XXXXXXXX")
mkdir -m 700 "$out"/{data,cache,config}
echo "Evidence directory: $out"
python="$root/.venv/bin/python"
export PYTHONPATH="$root"
unit=(systemd-run --user --wait --pipe --collect --working-directory="$root"
      -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes
      -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup')
# Keep compositor, desktop bus, scale and accessibility settings from this session.
for var in WAYLAND_DISPLAY DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS QT_QPA_PLATFORM QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS; do
    if [[ -v $var ]]; then unit+=("--setenv=$var=${!var}"); fi
done
unit+=("--setenv=PYTHONPATH=$root" "--setenv=XDG_DATA_HOME=$out/data"
      "--setenv=XDG_CACHE_HOME=$out/cache" "--setenv=XDG_CONFIG_HOME=$out/config")
# A separate control under the same unit properties proves enforcement, even on
# systems that silently ignore unsupported per-user systemd sandbox settings.
"${unit[@]}" "$python" tools/gnome/check_filter.py | tee "$out/filter.log"
cp /etc/os-release "$out/os-release"
gnome-shell --version | tee "$out/gnome-version"
if [[ ${1:-phase1} == phase3 ]]; then
    for mode in edit restart; do
        mkdir "$out/$mode"
        "${unit[@]}" strace -f -yy -s 160 -o "$out/$mode/trace.log" "$python" \
            tools/gnome/exercise_editor.py "$out/$mode" "$mode"
        "$python" tools/gnome/audit_trace.py "$out/$mode/trace.log"
    done
elif [[ ${1:-phase1} == phase2 ]]; then
    for mode in import reopen; do
        mkdir "$out/$mode"
        "${unit[@]}" strace -f -yy -s 160 -o "$out/$mode/trace.log" "$python" \
            tools/gnome/exercise_library.py "$out/$mode" "$mode"
        "$python" tools/gnome/audit_trace.py "$out/$mode/trace.log"
        if [[ $mode == import ]]; then
            # Only the two disposable picker inputs in this fresh run directory.
            mv "$out/import/atlas-pair.trackapp" "$out/original-pair.bytes"
            mv "$out/import/mixed-junction.trackapp" "$out/original-mixed.bytes"
        fi
    done
else
    "${unit[@]}" strace -f -yy -s 160 -o "$out/trace.log" "$python" tools/gnome/exercise.py "$out"
    "$python" tools/gnome/audit_trace.py "$out/trace.log"
fi
