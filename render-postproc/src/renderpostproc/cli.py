import sys
from pathlib import Path


def _lib():
    p = str(Path(__file__).resolve().parent / "lib")
    if p not in sys.path:
        sys.path.insert(0, p)


def main():
    _lib()
    from _q import a16

    a16.r0()


def front():
    _lib()
    from _e import b15

    b15.s0()
