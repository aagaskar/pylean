"""Command-line entry point."""

import argparse
from pathlib import Path
import sys

from .codegen import transpile
from .diagnostics import FrontendError
from .lean import check, find_project, has_lakefile


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pylean")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("transpile", help="emit Lean source").add_argument("source", type=Path)
    checker = commands.add_parser("check", help="verify with Lean")
    checker.add_argument("source", type=Path)
    checker.add_argument("--lake-dir", type=Path, help="path to the Lake workspace")
    args = parser.parse_args(argv)
    try:
        checking = args.command == "check"
        generated = transpile(args.source.read_text(encoding="utf-8"), checking=checking)
        if not checking:
            sys.stdout.write(generated.source)
            return 0
        project = args.lake_dir or find_project(args.source)
        if not has_lakefile(project):
            raise ValueError(f"{project} does not contain a Lake configuration")
        status, messages = check(generated, args.source, project)
        if messages:
            print(messages, file=sys.stderr)
        return status
    except FrontendError as error:
        print(f"{args.source}:{error.location.line}:{error.location.column}: error: {error}", file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"pylean: {error}", file=sys.stderr)
    return 1
