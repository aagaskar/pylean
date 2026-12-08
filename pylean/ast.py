"""Untyped surface syntax. All nodes retain their starting source location."""

from dataclasses import dataclass

from .diagnostics import Location


@dataclass(frozen=True)
class Node:
    at: Location


class Expr(Node):
    pass


@dataclass(frozen=True)
class Name(Expr):
    parts: tuple[str, ...]


@dataclass(frozen=True)
class Number(Expr):
    value: str


@dataclass(frozen=True)
class UniverseSort(Expr):
    kind: str
    level: str


@dataclass(frozen=True)
class Application(Expr):
    function: Expr
    arguments: tuple[Expr, ...]
    brackets: bool = False


@dataclass(frozen=True)
class Unary(Expr):
    operator: str
    operand: Expr


@dataclass(frozen=True)
class Binary(Expr):
    operator: str
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Binder(Node):
    name: str
    annotation: Expr


@dataclass(frozen=True)
class BindingExpr(Expr):
    kind: str
    binder: Binder
    body: Expr


@dataclass(frozen=True)
class Proof(Expr):
    proposition: Expr


@dataclass(frozen=True)
class Tactic(Expr):
    name: str
    arguments: tuple[Expr, ...]


@dataclass(frozen=True)
class ModuleImport(Node):
    module: Name


@dataclass(frozen=True)
class DeclarationImport(Node):
    namespace: Name
    names: tuple[Name, ...]


@dataclass(frozen=True)
class Alias(Node):
    name: str
    parameters: tuple[Binder, ...]
    value: Expr


@dataclass(frozen=True)
class Function(Node):
    name: str
    generics: tuple[Binder, ...]
    parameters: tuple[Binder, ...]
    result: Expr
    body: Expr


@dataclass(frozen=True)
class Universe(Node):
    name: str


Statement = ModuleImport | DeclarationImport | Universe | Alias | Function
