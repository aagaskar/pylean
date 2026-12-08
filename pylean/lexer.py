"""Use Python's indentation and bracket handling with PyLean's own grammar."""

import io
import re
import tokenize
from dataclasses import dataclass

from .diagnostics import FrontendError, Location


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    at: Location


NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
NUMBER = re.compile(r"(?:0|[1-9][0-9]*)\Z")
FORBIDDEN = {"sorry", "admit", "sorryAx"}


def lex(source: str) -> list[Token]:
    result = []
    try:
        for item in tokenize.generate_tokens(io.StringIO(source).readline):
            kind = tokenize.tok_name[item.type]
            at = Location(item.start[0], item.start[1] + 1)
            if kind in {"NL", "COMMENT", "ENCODING"}:
                continue
            if kind == "INDENT" and "\t" in item.string:
                raise FrontendError(at, "use spaces for indentation")
            if kind == "NAME" and not NAME.fullmatch(item.string):
                raise FrontendError(at, "expected an ASCII identifier")
            if kind == "NAME" and item.string in FORBIDDEN | {"_"}:
                raise FrontendError(at, f"unfinished terms and proofs are forbidden ({item.string})")
            if kind == "NUMBER" and not NUMBER.fullmatch(item.string):
                raise FrontendError(at, "expected a decimal integer literal")
            if kind not in {"INDENT", "DEDENT", "NEWLINE", "ENDMARKER", "OP", "NAME", "NUMBER"}:
                raise FrontendError(at, f"unsupported token {item.string!r}")
            result.append(Token(kind, item.string, at))
    except tokenize.TokenError as error:
        message, (line, column) = error.args
        raise FrontendError(Location(line, column + 1), message) from error
    except SyntaxError as error:
        raise FrontendError(Location(error.lineno or 1, error.offset or 1), error.msg) from error
    return result
