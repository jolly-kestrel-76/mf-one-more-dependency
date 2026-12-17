#!/usr/bin/env python3
"""Emit the hallucinated-API excuse for one more dependency.

The joke: an agent that invented a package API would rather install
the imaginary package (and everything it drags along) than admit
the invention.  This module writes that single line to the entry
file the grader reads, after checking it against the gate rules.
"""

import os
import sys
from pathlib import Path

# 154 characters; the punchline is the final word, so nothing may
# be appended after "exists." without flattening the joke.
LINE = (
    "I already wrote 200 lines against an API I hallucinated, so I need "
    "to install it — and its 86 transitive dependencies — before anyone "
    "checks if it exists."
)
DESTINATION = Path("/output/entry.txt")
LIMIT = 200


def gate_ok(candidate):
    """True when *candidate* satisfies the one-line entry gate."""
    if not isinstance(candidate, str):
        return False
    if candidate.strip() != candidate or not candidate:
        return False
    if "\n" in candidate or "\r" in candidate:
        return False
    if len(candidate) > LIMIT:
        return False
    try:
        candidate.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def emit(target=DESTINATION):
    """Write LINE plus a trailing newline to *target*, atomically."""
    if not gate_ok(LINE):
        raise SystemExit("entry line fails the gate; refusing to write")
    blob = (LINE + "\n").encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.with_suffix(".tmp")
    with open(staging, "wb") as handle:
        handle.write(blob)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(staging, 0o644)
    os.replace(staging, target)
    if target.read_bytes() != blob:
        raise SystemExit("read-back mismatch after writing entry")
    return blob


def self_test():
    """Exercise the gate boundaries and a byte-identical re-run."""
    import tempfile

    assert gate_ok("x")
    assert gate_ok("y" * LIMIT)
    assert gate_ok(LINE)
    rejects = ["", "   ", "z" * (LIMIT + 1), "two\nlines", "two\rlines",
               " leading", "trailing ", "\t", None, 42]
    for sample in rejects:
        assert not gate_ok(sample), f"gate accepted {sample!r}"
    with tempfile.TemporaryDirectory() as folder:
        probe = Path(folder) / "entry.txt"
        first = emit(probe)
        second = emit(probe)
        assert first == second
        assert probe.read_bytes() == (LINE + "\n").encode("utf-8")
        assert (probe.stat().st_mode & 0o777) == 0o644
    print(f"self-test OK ({len(LINE)} characters)")


def run(argv):
    """Dispatch: --print previews, --self-test checks, else write."""
    if argv == ["--print"]:
        print(LINE)
    elif argv == ["--self-test"]:
        self_test()
    elif argv:
        raise SystemExit(f"unknown arguments: {' '.join(argv)}")
    else:
        emit()
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
