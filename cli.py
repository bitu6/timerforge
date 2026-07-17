"""Command line entry point for timerforge."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from render import unit_files, write_units
from spec import SpecError, parse_spec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="timerforge",
        description="Render a systemd service and timer pair from an ini spec.",
    )
    parser.add_argument("spec", type=Path, help="path to the job ini file")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("units"),
        help="output directory (default: units)",
    )
    parser.add_argument("--force", action="store_true", help="overwrite existing unit files")
    parser.add_argument("--dry-run", action="store_true", help="print units without touching disk")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        spec = parse_spec(args.spec)
    except SpecError as exc:
        print(f"timerforge: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        for name, text in unit_files(spec).items():
            print(f"# {name}")
            print(text, end="" if text.endswith("\n") else "\n")
        return 0
    try:
        written = write_units(spec, args.out, force=args.force)
    except FileExistsError as exc:
        print(f"timerforge: {exc} (use --force)", file=sys.stderr)
        return 3
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
