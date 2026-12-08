"""Separate module loading, declaration bindings, and tactic syntax."""

from dataclasses import dataclass, field

from . import ast
from .diagnostics import FrontendError


TACTIC_ARITY = {"rfl": 0, "omega": 0, "ring": 0, "exact": 1, "apply": 1}
TACTIC_MODULES = {"omega": "Lean.Elab.Tactic.Omega", "ring": "Mathlib.Tactic.Ring"}
BUILTIN_TACTICS = {"rfl", "exact", "apply"}


@dataclass
class Imports:
    modules: dict[str, ast.Name] = field(default_factory=dict)
    declarations: dict[str, ast.Name] = field(default_factory=dict)
    tactics: set[str] = field(default_factory=lambda: set(BUILTIN_TACTICS))

    def add(self, statement: ast.ModuleImport | ast.DeclarationImport) -> None:
        if isinstance(statement, ast.ModuleImport):
            self.modules.setdefault(".".join(statement.module.parts), statement.module)
            return
        for name in statement.names:
            short = name.parts[0]
            if statement.namespace.parts == ("tactics",):
                if short not in TACTIC_ARITY:
                    raise FrontendError(name.at, f"unsupported Lean tactic {short!r}")
                self.tactics.add(short)
                if short in TACTIC_MODULES:
                    module = TACTIC_MODULES[short]
                    self.modules.setdefault(module, ast.Name(name.at, tuple(module.split("."))))
            else:
                qualified = ast.Name(name.at, statement.namespace.parts + name.parts)
                previous = self.declarations.get(short)
                if previous and previous.parts != qualified.parts:
                    raise FrontendError(name.at, f"ambiguous declaration import {short!r}")
                self.declarations.setdefault(short, qualified)


def resolve(statements: tuple[ast.Statement, ...]) -> Imports:
    imports = Imports()
    definitions = set()
    saw_declaration = False
    for statement in statements:
        if isinstance(statement, (ast.ModuleImport, ast.DeclarationImport)):
            if saw_declaration:
                raise FrontendError(statement.at, "imports must precede declarations")
            imports.add(statement)
            continue
        saw_declaration = True
        if isinstance(statement, (ast.Function, ast.Alias)):
            if statement.name in definitions or statement.name in imports.declarations:
                raise FrontendError(statement.at, f"duplicate name {statement.name!r}")
            definitions.add(statement.name)
    return imports
