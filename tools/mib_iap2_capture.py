#!/usr/bin/env python3
"""Copy a decoded iAP2 log from a user-controlled MIB to a private local file."""

from __future__ import annotations

import argparse
import ftplib
import getpass
import os
from pathlib import Path
from typing import Callable


REMOTE_LOG = "/dev/shmem/iap2_carplay.log"


def capture(
    host: str,
    username: str,
    password: str,
    output: Path,
    *,
    port: int = 21,
    ftp_factory: Callable[[], ftplib.FTP] = ftplib.FTP,
) -> int:
    """Retrieve one log through FTP; remove the private file after a failed transfer."""
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    ftp = None
    try:
        with os.fdopen(fd, "wb") as destination:
            ftp = ftp_factory()
            ftp.connect(host, port, timeout=30)
            ftp.login(username, password)
            ftp.set_pasv(True)
            ftp.retrbinary("RETR " + REMOTE_LOG, destination.write, blocksize=65536)
        return output.stat().st_size
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    finally:
        if ftp is not None:
            ftp.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="IP address of your head unit")
    parser.add_argument("--user", default="root", help="FTP username")
    parser.add_argument("--port", type=int, default=21, help="FTP port (default: 21)")
    parser.add_argument("--output", type=Path, required=True, help="new private local log file")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    args.output = args.output.expanduser().resolve()
    repository = Path(__file__).resolve().parents[1]
    if args.output == repository or repository in args.output.parents:
        parser.error("--output must be outside this repository")
    password = getpass.getpass("FTP password: ")
    try:
        size = capture(args.host, args.user, password, args.output, port=args.port)
    except ftplib.all_errors:
        parser.exit(1, "Capture failed; check the connection, credentials, and output path.\n")
    print(f"Saved {size} bytes to the private local file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
