"""Regression checks for the Linux trace reader using portable text samples."""
import unittest

from tools.gnome.audit_trace import audit


class TraceTests(unittest.TestCase):
    def test_blocked_and_inherited_ip(self):
        """Blocked creation, split syscalls and inherited descriptors all fail."""
        for call in ("socket(AF_INET6, SOCK_STREAM, 0) = -1 EAFNOSUPPORT",
                     "socket(AF_INET, SOCK_DGRAM, 0 <unfinished ...>",
                     "write(4<TCP:[127.0.0.1:444->127.0.0.1:1]>, \"x\", 1) = 1",
                     "connect(4, {sa_family=AF_INET6}, 28) = -1 EPERM"):
            with self.subTest(call=call):
                self.assertTrue(audit(["1 execve(\"/bin/python\", [], []) = 0",
                                       "2 " + call, "2 +++ exited with 0 +++",
                                       "1 +++ exited with 0 +++"])["violations"])

    def test_incomplete_and_browser(self):
        for calls in ([], ['1 execve("/bin/python", [], []) = 0']):
            self.assertIn("Missing tasks or incomplete launch-to-clean-exit trace",
                          audit(calls)["violations"])
        for call, expected in (
            ('execve("/usr/bin/chromium", [], []) = 0', "Browser process: /usr/bin/chromium"),
            ("mmap(NULL, 4096, PROT_EXEC, MAP_PRIVATE, 3</lib/libQt6WebEngineCore.so>, 0) = 0x1000",
             "Browser mapping: /lib/libQt6WebEngineCore.so"),
        ):
            lines = ['1 execve("/bin/python", [], []) = 0', "1 " + call, "1 +++ exited with 0 +++"]
            self.assertEqual(audit(lines)["violations"], [expected])

    def test_named_datagram_destinations(self):
        """Classify every named Unix destination, including an unconnected batched send."""
        for syscall in ("sendto", "sendmsg", "sendmmsg"):
            for peer in ('"/tmp/custom-peer"', '@"abstract-peer"'):
                call = f'1 {syscall}(4, {{sa_family=AF_UNIX, sun_path={peer}}}, 30) = 1'
                lines = ['1 execve("/bin/python", [], []) = 0', call, "1 +++ exited with 0 +++"]
                self.assertTrue(audit(lines)["violations"], call)
