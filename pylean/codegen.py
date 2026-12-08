"""Lower PyLean syntax into Lean source without inferring types."""

from . import ast
from .diagnostics import FrontendError, Generated, Location
from .imports import TACTIC_ARITY, resolve
from .parser import Parser


INFIX = {"==": "=", "!=": "≠", "<=": "≤", ">=": "≥", "**": "^", "and": "∧", "or": "∨"}
LEAN_KEYWORDS = {
    "abbrev", "attribute", "axiom", "class", "do", "else", "end", "export",
    "fun", "have", "if", "in", "inductive", "instance", "let", "match",
    "namespace", "noncomputable", "opaque", "open", "private", "section",
    "structure", "syntax", "termination_by", "then", "theorem", "universe", "where", "with",
}

AUDIT = """open Lean Elab Command in
elab "#pylean_audit " id:ident : command => do
  let name := id.getId
  unless (← getEnv).contains name do
    throwErrorAt id "unknown Lean declaration '{name}'"
  if (← Lean.collectAxioms name).contains `sorryAx then
    throwErrorAt id "declaration '{name}' depends on sorryAx"
"""


def identifier(name: str) -> str:
    return f"«{name}»" if name in LEAN_KEYWORDS else name


def qualified(name: ast.Name) -> str:
    return ".".join(map(identifier, name.parts))


class Generator:
    def __init__(self, statements: tuple[ast.Statement, ...]):
        self.statements = statements
        self.imports = resolve(statements)
        self.defined: set[str] = set()
        self.lines: list[str] = []
        self.locations: list[Location | None] = []

    def line(self, text: str = "", at: Location | None = None) -> None:
        self.lines.append(text)
        self.locations.append(at)

    def binders(
        self, binders: tuple[ast.Binder, ...], scope: set[str], *, implicit: bool = False,
    ) -> str:
        rendered = []
        for binder in binders:
            if binder.name in scope:
                raise FrontendError(binder.at, f"duplicate parameter {binder.name!r}")
            annotation = self.expr(binder.annotation, scope)
            argument = f"{identifier(binder.name)} : {annotation}"
            rendered.append(" {" + argument + "}" if implicit else " (" + argument + ")")
            scope.add(binder.name)
        return "".join(rendered)

    def expr(self, expr: ast.Expr, scope: set[str]) -> str:
        match expr:
            case ast.Name(parts=(name,)) if name in self.imports.declarations and name not in scope:
                return "_root_." + qualified(self.imports.declarations[name])
            case ast.Name(parts=("int",)) if "int" not in scope and "int" not in self.defined:
                return "Int"
            case ast.Name():
                return qualified(expr)
            case ast.UniverseSort(kind=kind, level=level):
                return f"({kind} {identifier(level)})"
            case ast.Number(value=value):
                return value
            case ast.Proof(proposition=proposition):
                return f"(show Prop from {self.expr(proposition, scope)})"
            case ast.Application(function=function, arguments=arguments, brackets=brackets):
                if (
                    isinstance(function, ast.Name) and function.parts == ("len",)
                    and "len" not in scope and "len" not in self.imports.declarations
                    and "len" not in self.defined
                ):
                    if brackets or len(arguments) != 1:
                        raise FrontendError(expr.at, "len expects one array argument")
                    return f"(_root_.Array.size {self.expr(arguments[0], scope)})"
                target = self.expr(function, scope)
                if not arguments:
                    return target
                args = " ".join(self.expr(argument, scope) for argument in arguments)
                return f"({target} {args})"
            case ast.Unary(operator=op, operand=operand):
                symbol = "¬" if op == "not" else "-"
                return f"({symbol}{self.expr(operand, scope)})"
            case ast.Binary(operator=op, left=left, right=right):
                return f"({self.expr(left, scope)} {INFIX.get(op, op)} {self.expr(right, scope)})"
            case ast.BindingExpr(kind=kind, binder=binder, body=body):
                binding = f"{identifier(binder.name)} : {self.expr(binder.annotation, scope)}"
                result = self.expr(body, scope | {binder.name})
                if kind == "subtype":
                    return f"{{{binding} // {result}}}"
                if kind == "pi":
                    return f"(({binding}) → {result})"
                symbol = {"forall": "∀", "exists": "∃"}[kind]
                return f"({symbol} ({binding}), {result})"
        raise AssertionError(f"unexpected expression {expr!r}")

    def tactic(self, tactic: ast.Tactic, scope: set[str]) -> str:
        if tactic.name not in self.imports.tactics:
            raise FrontendError(tactic.at, f"tactic {tactic.name!r} is unavailable; check its import")
        arity = TACTIC_ARITY[tactic.name]
        if len(tactic.arguments) != arity:
            raise FrontendError(tactic.at, f"tactic {tactic.name!r} expects {arity} arguments")
        return " ".join([tactic.name, *(self.expr(arg, scope) for arg in tactic.arguments)])

    def declaration(self, statement: ast.Alias | ast.Function) -> None:
        scope: set[str] = set()
        name = identifier(statement.name)
        if isinstance(statement, ast.Alias):
            header = f"def {name}" + self.binders(statement.parameters, scope)
            self.line(header + " : Sort _ :=", statement.at)
            self.line("  " + self.expr(statement.value, scope), statement.value.at)
            return
        is_proof = isinstance(statement.result, ast.Proof)
        keyword = "theorem" if is_proof else "def"
        header = f"{keyword} {name}" + self.binders(statement.generics, scope, implicit=True)
        header += self.binders(statement.parameters, scope)
        self.line(header, statement.at)
        result = statement.result.proposition if is_proof else statement.result
        self.line(f"    : {self.expr(result, scope)} :=", result.at)
        body = statement.body
        if isinstance(body, ast.Tactic):
            self.line("  by", body.at)
            self.line("    " + self.tactic(body, scope), body.at)
        else:
            self.line("  " + self.expr(body, scope), body.at)

    def generate(self, *, checking: bool) -> Generated:
        for module in self.imports.modules.values():
            self.line(f"import {qualified(module)}", module.at)
        if "Lean" not in self.imports.modules:
            self.line("import Lean")
        self.line()
        self.line("set_option autoImplicit false")
        if checking:
            self.line()
            for line in AUDIT.splitlines():
                self.line(line)
            for declaration in self.imports.declarations.values():
                self.line(f"#pylean_audit {qualified(declaration)}", declaration.at)
        for statement in self.statements:
            if isinstance(statement, ast.Universe):
                self.line()
                self.line(f"universe {identifier(statement.name)}", statement.at)
            elif isinstance(statement, (ast.Function, ast.Alias)):
                self.line()
                self.defined.add(statement.name)
                self.declaration(statement)
                if checking:
                    self.line(f"#pylean_audit {identifier(statement.name)}", statement.at)
        return Generated("\n".join(self.lines) + "\n", tuple(self.locations))


def transpile(source: str, *, checking: bool = False) -> Generated:
    return Generator(Parser(source).parse()).generate(checking=checking)
