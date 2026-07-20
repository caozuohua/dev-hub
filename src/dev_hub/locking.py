from __future__ import annotations

import contextlib
import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path


class AlreadyRunningError(RuntimeError):
    pass


@contextlib.contextmanager
def writer_lock(target: Path, wait_seconds: float = 5) -> Iterator[None]:
    path = Path(f"{target}.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        import msvcrt

        with path.open("a+", encoding="utf-8") as handle:
            handle.seek(0)
            if handle.read(1) == "":
                handle.write("0")
                handle.flush()
            started = time.monotonic()
            while True:
                try:
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() - started >= wait_seconds:
                        raise AlreadyRunningError("another Dev Hub writer is active") from None
                    time.sleep(0.1)
            try:
                handle.seek(0)
                handle.write(str(os.getpid()))
                handle.flush()
                yield
            finally:
                with contextlib.suppress(OSError):
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        with path.open("a+", encoding="utf-8") as handle:
            started = time.monotonic()
            while True:
                try:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() - started >= wait_seconds:
                        raise AlreadyRunningError("another Dev Hub writer is active") from None
                    time.sleep(0.1)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
