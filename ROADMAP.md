# Roadmap

The first milestone covers a single file with imports, typed functions, aliases, refinement and dependent function types, and proof terms or one native tactic per body. Lake provides the Lean environment. The Python frontend owns syntax and deterministic lowering, while Lean owns semantic checks.

## Surface syntax

- Add lambdas, local bindings, dependent pairs, inductive declarations, and pattern matching.
- Design syntax for structures, typeclass instances and constraints, and noncomputable definitions.
- Extend named and numeric universe levels with compound level expressions and explicit universe arguments on Lean declaration references.
- Extend native tactic support to sequences and structured proof blocks. Consider syntax for named Lean arguments and explicit control of implicit arguments.
- Revisit collection syntax, qualified references, and import aliases as the term grammar expands. The current syntax also omits Python runtime features such as loops, mutable variables, and exceptions.

## Projects and editor integration

- Support multi-file PyLean projects and document integration with user-defined Lean libraries. The current checker can use a selected Lake workspace with already built modules.
- Extend source anchors to expression spans and build editor diagnostics, go-to-definition, and interactive proof states on top of Lean's tooling.
- Keep module loading, declaration resolution, and tactic registration distinct as import support expands.

## Reverse translation

Explore LLM-assisted candidate presentations of existing Lean declarations. Compile each candidate through PyLean and re-elaborate it in the original Lean environment. A Lean-side verifier should check type and term agreement using definitional equality where applicable, with appropriate treatment of universes, implicit parameters, and opaque theorems. Only publish candidates that pass the mechanical check. Reverse translation is outside this milestone.
