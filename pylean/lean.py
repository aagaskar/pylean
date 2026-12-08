"""Verify generated Lean in the selected Lake project."""

import json
from pathlib import Path
import re
import subprocess
import tempfile

from .diagnostics import Generated


def find_project(source: Path) -> Path:
    checkout = Path(__file__).resolve().parent.parent
    for start in (Path.cwd(), source.resolve().parent, checkout):
        for directory in (start, *start.parents):
            if has_lakefile(directory):
                return directory
    raise ValueError("no Lake project found; pass --lake-dir or run from the PyLean checkout")


def has_lakefile(directory: Path) -> bool:
    return any((directory / name).is_file() for name in ("lakefile.toml", "lakefile.lean"))


def format_message(line: str, generated: Generated, source: Path, lean_file: Path) -> str:
    try:
        message = json.loads(line)
    except ValueError:
        return line.replace(str(lean_file), str(source))
    if not isinstance(message, dict) or not {"severity", "data", "pos"} <= message.keys():
        return line.replace(str(lean_file), str(source))
    position = message["pos"] or {}
    at = generated.location(position.get("line", 0))
    data = message["data"]
    # Lean can report a missing module at the first line of the import header.
    missing = re.match(r"unknown module prefix '([^']+)'|object file '([^']+)' of module (\S+)", data)
    if missing:
        prefix = missing.group(1) or missing.group(3)
        for number, generated_line in enumerate(generated.source.splitlines(), 1):
            if generated_line == f"import {prefix}" or generated_line.startswith(f"import {prefix}."):
                at = generated.location(number)
                break
    location = f"{source}:{at.line}:{at.column}" if at else str(source)
    return f"{location}: {message['severity']}: {data}"


def check(generated: Generated, source: Path, project: Path) -> tuple[int, str]:
    with tempfile.TemporaryDirectory(prefix="pylean-") as directory:
        lean_file = Path(directory) / "Generated.lean"
        lean_file.write_text(generated.source, encoding="utf-8")
        result = subprocess.run(
            ["lake", "env", "lean", "--json", str(lean_file)],
            cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", check=False,
        )
        messages = [
            format_message(line, generated, source, lean_file)
            for line in result.stdout.splitlines()
        ]
        if result.returncode and not messages:
            messages.append(f"Lean exited with status {result.returncode}")
        return int(result.returncode != 0), "\n".join(messages)
