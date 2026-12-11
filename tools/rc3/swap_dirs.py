#!/usr/bin/env python3
"""swap_dirs.py A B - exchange two directories in one atomic rename (Linux renameat2, RENAME_EXCHANGE): a frozen
set rebuilt in scratch (A) takes the place of the live one (B), which ends up at A.  Both must be on one file system.
(Pod agent 24, 2026-12-11: the coordinator's note that a tracked frozen tree must never sit half-built.)"""
import ctypes
import os
import sys

AT_FDCWD, RENAME_EXCHANGE = -100, 2


def main():
    a, b = (os.path.abspath(p) for p in sys.argv[1:3])
    for p in (a, b):
        if not os.path.isdir(p):
            sys.exit("not a directory: %s" % p)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(AT_FDCWD, a.encode(), AT_FDCWD, b.encode(), RENAME_EXCHANGE) != 0:
        e = ctypes.get_errno()
        sys.exit("renameat2: %s" % os.strerror(e))
    print("swapped %s <-> %s" % (a, b))


if __name__ == "__main__":
    main()
