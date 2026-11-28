"""Audit a full strace -f -yy log from the GNOME acceptance run."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ENGINE = re.compile(r"webengine|webview|webkit|javascriptcore|chrom(e|ium)|firefox|libxul|libcef|geckodriver", re.I)
IP = re.compile(r"\bAF_INET6?\b|<(TCP|UDP)(v6)?:|<(RAW|PING)(v6)?:")
PEER = re.compile(r"/run/user/\d+/(wayland-\d+|bus|at-spi/bus|gvfsd/socket-[\w-]+)"
                  r"|/run/dbus/system_bus_socket|/run/systemd/userdb/[\w.]+"
                  r"|/var/run/nscd/socket|/var/lib/sss/pipes/nss")
QUOTED = re.compile(r'"(?:\\.|[^"\\])*"')


def audit(lines, expected_exit=0):
    """Classify all traced tasks, rejoining interrupted syscall lines by task ID.

    Inspect decoded sockaddr and descriptor types even on failed calls. Record
    file-backed executable mappings and successful execs for independent review.
    Unknown local peers and incomplete traces require investigation. The installer
    rejection test supplies its expected nonzero status; runtime traces require zero.
    """
    tasks, exited, images, programs = set(), {}, set(), set()
    peers, families = Counter(), Counter()
    pending = {}
    problems = []
    ip_calls = listeners = 0
    root = None
    for raw in lines:
        match = re.match(r"^(\d+)\s+(.*)", raw)
        if not match:
            problems.append("Unrecognized trace line: " + raw[:180])
            continue
        pid, call = match.groups()
        tasks.add(pid)
        if root is None:
            root = pid
            if not call.startswith("execve("):
                problems.append("Trace missing initial executable")
        if call.startswith("+++ "):
            exited[pid] = call
            continue
        if call.startswith("<... "):
            call = pending.pop(pid, "") + call.partition(" resumed>")[2]
        if call.endswith("<unfinished ...>"):
            pending[pid] = call.removesuffix("<unfinished ...>")
            # Even a syscall which never resumes counts as an attempted operation.
            if not IP.search(call) and not call.startswith(("listen(", "io_uring_setup(")):
                continue
        # Strings read from Python source or printed in messages are not syscall arguments.
        if ("AF_INET" in call or "<TCP" in call or "<UDP" in call or
                "<RAW" in call or "<PING" in call) and IP.search(QUOTED.sub('""', call)):
            ip_calls += 1
            problems.append("IP socket use: " + call[:220])
        if call.startswith(("socket(", "socketpair(")):
            family = call.partition("(")[2].split(",")[0]
            families[family] += 1
            if family not in ("AF_UNIX", "AF_NETLINK"):
                problems.append("Unclassified socket: " + call[:160])
        if call.startswith("connect(") or (call.startswith(("sendto(", "sendmsg(", "sendmmsg("))
                                           and "sa_family=AF_UNIX" in call):
            # A Unix datagram may address a named peer without connecting first.
            destinations = re.findall(r'sa_family=AF_UNIX, sun_path=(@?"[^"]*")', call)
            if not destinations:
                problems.append("Unclassified peer: " + call[:220])
            for dest in destinations:
                peer = dest.strip('"')
                peers[peer] += 1
                if not PEER.fullmatch(peer):
                    problems.append("Unclassified peer: " + call[:220])
        if call.startswith(("listen(", "accept(", "accept4(")) or (
                call.startswith("bind(") and "sa_family=AF_NETLINK" not in call):
            listeners += 1
            problems.append("Listener or bound endpoint: " + call[:220])
        if call.startswith("io_uring_setup("):
            problems.append("Unexpected asynchronous I/O ring: " + call[:220])
        if call.startswith(("execve(", "execveat(")) and re.search(r"= 0$", call):
            program = QUOTED.search(call).group().strip('"')
            programs.add(program)
            if ENGINE.search(program):
                problems.append("Browser process: " + program)
        if call.startswith(("mmap(", "mmap2(")) and "PROT_EXEC" in call:
            mapped = re.search(r"\d+<(/[^>]+)>", call)
            if mapped and "= -1 " not in call:
                images.add(mapped[1])
                if ENGINE.search(mapped[1]):
                    problems.append("Browser mapping: " + mapped[1])
    if not root or exited.get(root) != f"+++ exited with {expected_exit} +++" or tasks != set(exited):
        problems.append("Missing tasks or incomplete launch-to-clean-exit trace")
    return dict(traced_tasks=len(tasks), socket_operations=dict(families),
                ip_calls=ip_calls, listeners_or_local_binds=listeners, unix_peer_attempts=dict(peers),
                executions=sorted(programs), executable_files=sorted(images), violations=problems)


if __name__ == "__main__":
    trace = Path(sys.argv[1])
    with trace.open(errors="replace") as stream:
        result = audit(stream, int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    trace.with_name("audit.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "executable_files"}, indent=2))
    sys.exit(bool(result["violations"]))
