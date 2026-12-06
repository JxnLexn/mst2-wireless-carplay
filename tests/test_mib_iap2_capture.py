"""Check read-only FTP retrieval and local privacy properties."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from mib_iap2_capture import REMOTE_LOG, capture  # noqa: E402


class FakeFTP:
    def __init__(self, fail=False):
        self.fail = fail
        self.commands = []

    def connect(self, host, port, timeout):
        self.commands.append(("connect", host, port, timeout))

    def login(self, username, password):
        self.commands.append(("login", username, password))

    def set_pasv(self, value):
        self.commands.append(("passive", value))

    def retrbinary(self, command, callback, blocksize):
        self.commands.append(("retrieve", command, blocksize))
        callback(b"PRIVATE-SESSION-PAYLOAD")
        if self.fail:
            raise OSError("simulated transfer interruption")

    def close(self):
        self.commands.append(("close",))


class CaptureTests(unittest.TestCase):
    def test_retrieves_only_the_log_and_sets_private_permissions(self):
        ftp = FakeFTP()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "capture" / "iap2.log"
            size = capture("192.0.2.1", "user", "secret", output, ftp_factory=lambda: ftp)
            self.assertEqual(size, len(b"PRIVATE-SESSION-PAYLOAD"))
            self.assertEqual(output.read_bytes(), b"PRIVATE-SESSION-PAYLOAD")
            self.assertEqual(os.stat(output).st_mode & 0o777, 0o600)
            self.assertEqual([x for x in ftp.commands if x[0] == "retrieve"],
                             [("retrieve", "RETR " + REMOTE_LOG, 65536)])
            self.assertEqual(ftp.commands[-1], ("close",))

    def test_removes_partial_file_on_transfer_failure(self):
        ftp = FakeFTP(fail=True)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "iap2.log"
            with self.assertRaises(OSError):
                capture("192.0.2.1", "user", "secret", output, ftp_factory=lambda: ftp)
            self.assertFalse(output.exists())
            self.assertEqual(ftp.commands[-1], ("close",))

    def test_refuses_to_replace_an_existing_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "iap2.log"
            output.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                capture("192.0.2.1", "user", "secret", output, ftp_factory=FakeFTP)
            self.assertEqual(output.read_bytes(), b"existing")

    def test_removes_file_if_ftp_setup_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "iap2.log"

            def unavailable_ftp():
                raise OSError("simulated setup failure")

            with self.assertRaises(OSError):
                capture("192.0.2.1", "user", "secret", output, ftp_factory=unavailable_ftp)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
