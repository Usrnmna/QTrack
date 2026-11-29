#!/usr/bin/env bash
# Exercise disposable release artifacts in the logged-in user's real GNOME session.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
first=0.4.0-rc.1
latest=0.4.0
if [[ ${1:-} == catalog ]]; then first=0.4.0; latest=0.5.0; fi
if [[ ${1:-} == piko ]]; then first=0.5.0; latest=0.6.0; fi
if [[ ${1:-} == geometry ]]; then first=0.6.0; latest=0.7.0; fi
if [[ ${1:-} == elevation ]]; then first=0.7.0; latest=0.8.0; fi
if [[ ${1:-} == qtrack ]]; then first=0.8.0; latest=0.8.1; fi
if [[ ${1:-} == milestone-1 ]]; then first=0.8.1; latest=${2:-0.9.0-rc.1}; fi
if [[ ${1:-} == rc2 ]]; then
    first=0.9.0-rc.1
    latest=0.9.0-rc.2
    baseline=${2:?Supply the published RC1 zipapp path}
fi
out=$(mktemp -d /var/tmp/trackplanner-install-XXXXXXXX)
echo "Lifecycle evidence: $out"
mkdir -p "$out"/{data,cache,config,media,sources,driver/tools/gnome,driver/tests}
archive_name() {
    local prefix=trackplanner
    if [[ -f "$root/dist/qtrack-$1-ubuntu-amd64.pyz" ]]; then prefix=qtrack; fi
    echo "$prefix-$1-ubuntu-amd64.pyz"
}
for version in "$first" "$latest"; do
    name=$(archive_name "$version")
    source_archive="$root/dist/$name"
    if [[ ${1:-} == rc2 && $version == "$first" ]]; then
        name="qtrack-$version-ubuntu-amd64.pyz"
        source_archive=$baseline
    fi
    cp "$source_archive" "$out/media/$name"
done
cp "$root"/tools/gnome/*.py "$out/driver/tools/gnome/"
if [[ ${1:-} == milestone-1 ]]; then cp "$root/tests/test_track_inspection.py" "$out/driver/tests/"; fi
cp -r "$root/tests/fixtures" "$out/driver/tests/"
cp "$root"/tests/fixtures/*.trackapp "$out/sources/"
cd "$out"
unit=(systemd-run --user --wait --pipe --collect --working-directory=/
      -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes
      -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup'
      -p RuntimeMaxSec=110
      "--setenv=XDG_CACHE_HOME=$out/cache" "--setenv=XDG_CONFIG_HOME=$out/config")
for key in WAYLAND_DISPLAY DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS; do
    if [[ -v $key ]]; then unit+=("--setenv=$key=${!key}"); fi
done
id=org.trackplanner.TrackPlanner
install_data="$out/data"
prefix="$install_data/$id"
unit+=("--setenv=XDG_DATA_HOME=$out/data")
"${unit[@]}" /usr/bin/python3 "$out/driver/tools/gnome/check_filter.py" | tee filter.log
cp /etc/os-release os-release
gnome-shell --version > gnome-version
artifact() {
    if [[ -f "$out/media/qtrack-$1-ubuntu-amd64.pyz" ]]; then
        echo "$out/media/qtrack-$1-ubuntu-amd64.pyz"
    else
        echo "$out/media/trackplanner-$1-ubuntu-amd64.pyz"
    fi
}
installer() {
    local label=$1 archive=$2 command=$3
    mkdir "$label"
    "${unit[@]}" "--setenv=XDG_DATA_HOME=$install_data" strace -f -yy -s 160 -o "$out/$label/trace.log" \
        /usr/bin/python3 -I "$archive" "$command" > "$out/$label/output.log" 2>&1
}
launch() {
    local label=$1 version=$2 backend=$3 data=${4:-$out/data}
    local opts=() action=(gtk-launch "$id")
    if [[ $label == command ]]; then action=("$prefix/current/trackplanner"); fi
    mkdir "$label"
    # "missing" runs must exercise automatic fallback with SQLite enabled.
    if [[ $backend == file && $label != *missing* ]]; then opts+=(--setenv=TRACKPLANNER_CATALOG=file); fi
    "${unit[@]}" "${opts[@]}" "--setenv=XDG_DATA_HOME=$data" "--setenv=XDG_DATA_DIRS=$install_data:/usr/local/share:/usr/share" \
        "--setenv=TP_VERIFY_OUT=$out/$label" "--setenv=TP_VERIFY_DRIVERS=$out/driver" \
        "--setenv=TP_MASKED_CHECKOUT=$root" "--setenv=TP_EXPECT_VERSION=$version" \
        "--setenv=TP_EXPECT_CATALOG=$backend" \
        bwrap --chdir / --unsetenv GIO_LAUNCHED_DESKTOP_FILE --bind / / --dev-bind /dev /dev --tmpfs "$root" \
        --ro-bind "$out/driver/tools/gnome/installed_probe.py" "$prefix/$version/lib/python3.14/sitecustomize.py" \
        -- strace -f -yy -s 250 -o "$out/$label/trace.log" "${action[@]}"
    test -s "$label/result.json"
    python3 "$out/driver/tools/gnome/audit_trace.py" "$label/trace.log" > "$label/summary.log"
}
if [[ ${1:-} == rc2 ]]; then
    (cd media && sha256sum -c "$root/dist/$(archive_name "$latest").sha256")
    echo "e7514480a45cac2136c7ac95642361d2b2a40b25780f43cb0f741543fb26f84d  $(artifact "$first")" | sha256sum -c
fi
installer clean "$(artifact "$first")" install
desktop-file-validate "$out/data/applications/$id.desktop"
if [[ ${1:-} == rc2 ]]; then
    launch rc1-save "$first" sqlite
else
    launch first "$first" sqlite
fi
mv sources unavailable-source-copies
if [[ ${1:-} == catalog || ${1:-} == piko || ${1:-} == geometry || ${1:-} == elevation || ${1:-} == qtrack || ${1:-} == milestone-1 || ${1:-} == rc2 ]]; then
    installer update "$(artifact "$latest")" install
    desktop-file-validate "$out/data/applications/$id.desktop"
    if [[ ${1:-} == qtrack || ${1:-} == milestone-1 || ${1:-} == rc2 ]]; then
        grep -Fxq 'Name=QTrack' "$out/data/applications/$id.desktop"
        test -x "$prefix/current/qtrack"
    fi
    launch "$1-sqlite" "$latest" sqlite
    launch "$1-file" "$latest" file
    if [[ $1 == rc2 ]]; then
        sha256sum "$out/data/TrackPlanner/plans.sqlite3" > "$out/library-before-removal.sha256"
    fi
    installer removal "$(artifact "$latest")" remove
    if [[ $1 == rc2 ]]; then
        sha256sum -c "$out/library-before-removal.sha256"
        test ! -e "$prefix"
        test ! -e "$out/data/applications/$id.desktop"
    fi
    for label in clean update removal; do
        python3 "$out/driver/tools/gnome/audit_trace.py" "$label/trace.log" > "$label/summary.log"
    done
    echo "Verified installed catalog: $out"
    exit 0
fi
# Corrupt a single member in a copy of the archive. The zip directory remains readable.
python3 - "$(artifact "$latest")" "$out/media/damaged.pyz" <<'PY'
import shutil, sys, zipfile
src, dst = sys.argv[1:]
shutil.copyfile(src, dst)
with zipfile.ZipFile(dst) as archive:
    offset = archive.getinfo("payload/packages/trackplanner/catalog.sqlite3").header_offset
with open(dst, "r+b") as f:
    f.seek(offset+26)
    name = int.from_bytes(f.read(2),"little")
    extra = int.from_bytes(f.read(2),"little")
    f.seek(offset+30+name+extra+20)
    byte = f.read(1)
    f.seek(-1,1)
    f.write(bytes([byte[0]^0xff]))
PY
if installer damaged "$out/media/damaged.pyz" install; then echo "Corrupt upgrade succeeded"; exit 1; fi
python3 "$out/driver/tools/gnome/audit_trace.py" damaged/trace.log 1 > damaged/summary.log
test "$(readlink "$prefix/current")" = "$first"
test ! -e "$prefix/$latest"
launch failed "$first" sqlite
cp "$out/config/QtProject.conf" "$out/settings-before.conf"
installer update "$(artifact "$latest")" install
cmp "$out/settings-before.conf" "$out/config/QtProject.conf"
cp "$out/config/QtProject.conf" "$out/settings-after.conf"
launch upgrade "$latest" sqlite
launch disabled "$latest" file
db="$prefix/$latest/packages/trackplanner/catalog.sqlite3"
mv "$db" "$out/held.sqlite3"
launch missing "$latest" file
mv "$out/held.sqlite3" "$db"
launch restored "$latest" sqlite
launch command "$latest" sqlite
# All processes have exited and closed their rollback-journal SQLite connections.
library="$out/data/TrackPlanner/plans.sqlite3"
mkdir -p backup-copy fresh/TrackPlanner
cp "$library" backup-copy/plans.sqlite3
cp backup-copy/plans.sqlite3 fresh/TrackPlanner/plans.sqlite3
launch backup "$latest" sqlite "$out/fresh"
installer removal "$(artifact "$latest")" remove
cmp backup-copy/plans.sqlite3 "$library"
test ! -e "$prefix" && test ! -e "$out/data/applications/$id.desktop"
# First use of each fallback in an independently empty profile on a clean final install.
install_data="$out/final-install"
prefix="$install_data/$id"
installer clean-final "$(artifact "$latest")" install
for variant in file missing; do
    work="$out/profile-$variant"
    mkdir -p "$work" "$out/fresh-$variant-inputs"
    cp "$out/driver/tests/fixtures/"*.trackapp "$out/fresh-$variant-inputs/"
    final_db="$prefix/$latest/packages/trackplanner/catalog.sqlite3"
    if [[ $variant == missing ]]; then mv "$final_db" "$out/final-held.sqlite3"; fi
    launch "fresh-$variant" "$latest" file "$work"
    mv "$out/fresh-$variant-inputs" "$out/consumed-$variant-inputs"
    launch "again-$variant" "$latest" file "$work"
    if [[ $variant == missing ]]; then mv "$out/final-held.sqlite3" "$final_db"; fi
done
installer remove-final "$(artifact "$latest")" remove
for label in clean update removal clean-final remove-final; do
    python3 "$out/driver/tools/gnome/audit_trace.py" "$label/trace.log" > "$label/summary.log"
done
python3 "$root/tools/gnome/install_report.py" "$out" > "$out/evidence.json"
echo "Verified lifecycle: $out"
