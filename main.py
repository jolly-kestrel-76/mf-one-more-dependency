#!/usr/bin/env python3
"""Write one excuse for needing just one more dependency.

The joke: an AI agent confidently wrote code against a package API it
hallucinated, and now has to install the thing (transitive baggage and
all) before anyone checks whether it exists.
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

ENTRY = (
    "I already wrote 200 lines against an API I hallucinated, so I need to "
    "install it — and its 86 transitive dependencies — before anyone checks "
    "if it exists."
)
OUTPUT = Path("/output/entry.txt")
MIN_CHARS = 1
MAX_CHARS = 200


def validate(text: str) -> str:
    """Return *text* if it satisfies the one-line entry gate, else raise."""
    if not isinstance(text, str):
        raise ValueError("entry must be text")
    if text != text.strip():
        raise ValueError("entry must not have leading or trailing whitespace")
    if not text.strip():
        raise ValueError("entry must be non-blank")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(
            f"entry must be {MIN_CHARS}-{MAX_CHARS} characters, got {len(text)}"
        )
    text.encode("utf-8")  # raises if not encodable as UTF-8
    return text


def write_entry(path: Path = OUTPUT) -> bytes:
    """Validate, atomically write the entry (mode 0644), and verify it."""
    payload = (validate(ENTRY) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    stored = path.read_bytes()
    if stored != payload:
        raise RuntimeError("read-back verification failed: bytes differ")
    if (path.stat().st_mode & 0o777) != 0o644:
        raise RuntimeError("read-back verification failed: mode is not 0644")
    validate(stored.decode("utf-8").rstrip("\n"))
    return stored


def self_test() -> None:
    """Boundary, negative, and byte-identical re-run checks."""
    assert validate("x") == "x"
    assert validate("x" * MAX_CHARS) == "x" * MAX_CHARS
    for bad in ("", "   ", "x" * (MAX_CHARS + 1), "two\nlines", "two\rlines",
                " padded ", "trailing ", "\t", None, 42):
        try:
            validate(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"validate() accepted invalid entry: {bad!r}")
    validate(ENTRY)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "entry.txt"
        first = write_entry(target)
        second = write_entry(target)
        assert first == second, "re-run was not byte-identical"
        assert target.read_bytes() == (ENTRY + "\n").encode("utf-8")
    print(f"self-test OK ({len(ENTRY)} characters)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--print", action="store_true", dest="print_only",
        help="print the entry without writing it",
    )
    parser.add_argument(
        "--self-test", action="store_true",
        help="run boundary, negative, and re-run checks without writing /output",
    )
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if args.print_only:
        print(validate(ENTRY))
        return 0
    write_entry()
    return 0


if __name__ == "__main__":
    sys.exit(main())
