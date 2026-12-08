"""Recursive descent for declarations and a precedence parser for terms."""

from . import ast
from .diagnostics import FrontendError
from .lexer import Token, lex


PRECEDENCE = {
    "or": 10, "and": 20,
    "==": 40, "!=": 40, "<": 40, "<=": 40, ">": 40, ">=": 40,
    "+": 50, "-": 50,
    "*": 60, "/": 60, "%": 60,
    "**": 80,
}
KEYWORDS = {
    "def", "type", "return", "import", "from", "by", "Proof",
    "forall", "exists", "and", "or", "not", "universe",
}


class Parser:
    def __init__(self, source: str):
        self.tokens = lex(source)
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def take(self) -> Token:
        token = self.current
        self.index += 1
        return token

    def accept(self, text: str) -> bool:
        if self.current.text != text:
            return False
        self.take()
        return True

    def expect(self, text: str) -> Token:
        if self.current.text != text:
            raise FrontendError(self.current.at, f"expected {text!r}")
        return self.take()

    def expect_kind(self, kind: str, description: str) -> Token:
        if self.current.kind != kind:
            raise FrontendError(self.current.at, f"expected {description}")
        return self.take()

    def identifier(self) -> Token:
        token = self.expect_kind("NAME", "an identifier")
        if token.text in KEYWORDS:
            raise FrontendError(token.at, f"reserved word {token.text!r}")
        return token

    def path(self) -> ast.Name:
        first = self.identifier()
        parts = [first.text]
        while self.accept("."):
            parts.append(self.identifier().text)
        return ast.Name(first.at, tuple(parts))

    def list_until(self, end, item):
        items = []
        while self.current.text != end:
            items.append(item())
            if not self.accept(","):
                break
        self.expect(end)
        return tuple(items)

    def binder(self) -> ast.Binder:
        name = self.identifier()
        self.expect(":")
        return ast.Binder(name.at, name.text, self.expression())

    def statement(self) -> ast.Statement:
        start = self.current.at
        if self.accept("import"):
            self.expect("lean")
            self.expect(".")
            statement = ast.ModuleImport(start, self.path())
        elif self.accept("from"):
            self.expect("lean")
            self.expect(".")
            namespace = self.path()
            self.expect("import")
            names = []
            while True:
                token = self.identifier()
                names.append(ast.Name(token.at, (token.text,)))
                if not self.accept(","):
                    break
            statement = ast.DeclarationImport(start, namespace, tuple(names))
        elif self.current.kind == "NAME" and self.tokens[self.index + 1].text == ":":
            level = self.identifier()
            self.expect(":")
            self.expect("universe")
            statement = ast.Universe(start, level.text)
        elif self.current.text in {"def", "type"}:
            kind = self.take().text
            name = self.identifier().text
            generics = self.list_until("]", self.binder) if self.accept("[") else ()
            if kind == "type":
                self.expect("=")
                statement = ast.Alias(start, name, generics, self.expression())
            else:
                self.expect("(")
                parameters = self.list_until(")", self.binder)
                self.expect("->")
                result = self.expression()
                self.expect(":")
                self.expect_kind("NEWLINE", "a newline")
                self.expect_kind("INDENT", "an indented function body")
                self.expect("return")
                if self.accept("by"):
                    tactic = self.identifier()
                    self.expect("(")
                    arguments = self.list_until(")", self.expression)
                    body = ast.Tactic(tactic.at, tactic.text, arguments)
                else:
                    body = self.expression()
                self.expect_kind("NEWLINE", "the end of the return statement")
                self.expect_kind("DEDENT", "the end of the function body")
                return ast.Function(start, name, generics, parameters, result, body)
        else:
            raise FrontendError(start, "expected an import, universe declaration, type alias, or function definition")
        self.expect_kind("NEWLINE", "the end of the statement")
        return statement

    def atom(self) -> ast.Expr:
        start = self.current
        if self.accept("("):
            if self.current.kind == "NAME" and self.tokens[self.index + 1].text == ":":
                binder = self.binder()
                self.expect(")")
                self.expect("->")
                return ast.BindingExpr(start.at, "pi", binder, self.expression())
            value = self.expression()
            self.expect(")")
            return value
        if self.accept("{"):
            binder = self.binder()
            self.expect("|")
            body = self.expression()
            self.expect("}")
            return ast.BindingExpr(start.at, "subtype", binder, body)
        if start.text in {"forall", "exists"}:
            self.take()
            self.expect("(")
            binder = self.binder()
            self.expect(",")
            body = self.expression()
            self.expect(")")
            return ast.BindingExpr(start.at, start.text, binder, body)
        if self.accept("Proof"):
            self.expect("[")
            proposition = self.expression()
            self.expect("]")
            return ast.Proof(start.at, proposition)
        if start.text in {"Type", "Sort"} and self.tokens[self.index + 1].text == "[":
            self.take()
            self.expect("[")
            level = self.take() if self.current.kind == "NUMBER" else self.identifier()
            self.expect("]")
            return ast.UniverseSort(start.at, start.text, level.text)
        if start.kind == "NUMBER":
            return ast.Number(self.take().at, start.text)
        if start.kind == "NAME":
            return self.path()
        if start.text == "...":
            raise FrontendError(start.at, "unfinished terms and proofs are forbidden (...)")
        raise FrontendError(start.at, "expected an expression")

    def expression(self, minimum: int = 0) -> ast.Expr:
        start = self.current
        if start.text in {"not", "-"}:
            if start.text == "not" and minimum > PRECEDENCE["and"]:
                raise FrontendError(start.at, "parenthesize negation here")
            self.take()
            value = ast.Unary(start.at, start.text, self.expression(30 if start.text == "not" else 70))
        else:
            value = self.atom()
            while self.current.text in {"(", "["}:
                brackets = self.take().text == "["
                arguments = self.list_until("]" if brackets else ")", self.expression)
                if brackets and not arguments:
                    raise FrontendError(start.at, "bracket application requires at least one argument")
                value = ast.Application(start.at, value, arguments, brackets)
        compared = False
        while (power := PRECEDENCE.get(self.current.text, -1)) >= minimum:
            operator = self.take()
            if power == 40:
                if compared:
                    raise FrontendError(operator.at, "chained comparisons are unsupported")
                compared = True
            right = self.expression(power if operator.text == "**" else power + 1)
            value = ast.Binary(value.at, operator.text, value, right)
        return value

    def parse(self) -> tuple[ast.Statement, ...]:
        statements = []
        while self.current.kind != "ENDMARKER":
            statements.append(self.statement())
        return tuple(statements)
