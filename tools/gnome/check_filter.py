"""Positive control in a separate transient unit, excluded from the viewer trace."""
import errno
import socket

for family in (socket.AF_INET, socket.AF_INET6):
    for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
        try:
            sock = socket.socket(family, kind)
        except OSError as exc:
            if exc.errno not in (errno.EAFNOSUPPORT, errno.EPERM, errno.EACCES):
                raise
            print(f"{family.name}/{kind.name}: {exc.strerror}")
        else:
            sock.close()
            raise SystemExit(f"Network restriction ineffective: {family.name}/{kind.name}")
with socket.socket(socket.AF_UNIX):
    print("AF_UNIX allowed")
