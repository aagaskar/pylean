# PyLean language specification

PyLean files use UTF-8, ASCII identifiers, and Python-style indentation with spaces. A `#` starts a comment. Matching parentheses, brackets, and braces allow expressions to span lines. Decimal integers are supported, including negation as a prefix operator. Imports precede definitions and definitions are elaborated in file order.

## Definitions and types

```python
type Even = {n: int | n % 2 == 0}
type Vec[T: Type, n: Nat] = {v: Array[T] | len(v) == n}

def square(x: Nat) -> Nat:
    return x * x

def identity[T: Type](x: T) -> T:
    return x

def keep[T: Type](n: Nat) -> (v: Vec[T, n]) -> Vec[T, n]:
    return identity
```

- A function has annotated parameters, an explicit result annotation, and one indented `return` statement. A type alias lowers to a Lean `def` with a sort annotation, so Lean checks that its right-hand side is a type.
- Alias declaration brackets introduce explicit binders. Function declaration brackets introduce implicit binders. A later annotation can use earlier binders.
- `f(x, y)` and `F[X, y]` both lower to Lean application. Brackets are conventional for type constructors and explicit indices. They do not force application of Lean implicit arguments. `f()` denotes the term `f`, and a declaration with no parameters lowers to a Lean constant.
- `{v: T | P}` lowers to a Lean subtype. `(v: T) -> U` is a dependent function type whose binder is in scope in `U`. Quantifiers and refinements also bind one variable at a time and can be nested.
- The convenience name `int` denotes Lean `Int`, and `len(v)` denotes `Array.size v`. Local binders, imported declarations, and preceding top-level definitions can shadow these names.
- Qualified names such as `Subtype.mk` refer to Lean declarations. A dot in a qualified name is a namespace separator. Field access and indexing have no separate syntax in this milestone.

## Universes

Declare named levels with annotations such as `u: universe` and `v: universe`
before using them. Each declaration applies to the rest of the file. Lean
generalizes each definition over the levels it uses.

```python
u: universe

def identity[T: Type[u]](x: T) -> T:
    return x

def sort_identity[T: Sort[u]](x: T) -> T:
    return x
```

`Type[u]` and `Sort[u]` lower to Lean's `Type u` and `Sort u`. A level can
also be a nonnegative integer such as `0`. Bare `Type` is `Type[0]`.
`Sort[0]` is `Prop`, and `Type[u]` is the successor sort of `Sort[u]`.
Lean checks level names and universe constraints.

## Propositions and proofs

```python
def reflexive(x: Nat) -> Proof[x == x]:
    return by rfl()

def proof_identity[P: Prop](p: Proof[P]) -> Proof[P]:
    return p

def universal() -> Proof[forall(x: Nat, x == x)]:
    return reflexive
```

`Prop` is Lean's sort of propositions. The surface annotation `Proof[P]` expresses that the value is evidence of `P`. Its inner expression must elaborate as a proposition. An outer `Proof[...]` result lowers to a Lean `theorem`. Other result annotations lower to `def` and are interpreted by Lean. This frontend does not infer whether an arbitrary annotation denotes a proposition.

`forall(x: T, P)` and `exists(x: T, P)` lower to Lean's universal and existential quantifiers. The operator precedence below is ordered from tightest to loosest.

| Surface syntax | Lean meaning |
| --- | --- |
| Calls and bracket applications | Application |
| `**` | Power, right associative |
| Prefix `-` | Negation of a number |
| `*`, `/`, `%` | Multiplication, division, remainder |
| `+`, `-` | Addition, subtraction |
| `==`, `!=`, `<`, `<=`, `>`, `>=` | Propositional equality, inequality, and ordering |
| `not` | Propositional negation |
| `and` | Conjunction |
| `or` | Disjunction |

Binary operators at the same precedence associate to the left, except for exponentiation. Chained comparisons are rejected. Use parentheses to place a dependent function type inside an operator expression. Lean determines the meaning of overloaded arithmetic through elaboration and typeclass inference. The logical operators form propositions.

## Imports and tactics

`import lean.Mathlib` emits `import Mathlib`. Dotted module names are supported. `from lean.Nat import add_comm` binds the local spelling `add_comm` to `Nat.add_comm`, regardless of which loaded module provides the declaration. These imports are validated during `check`, including unused bindings. Local parameters can shadow imported names. Repeated identical imports are allowed, and conflicting bindings are rejected.

A return body may be a single tactic invocation, such as `return by ring()`. Built-in tactic names are `rfl()`, `exact(term)`, and `apply(term)`. `from lean.tactics import omega, ring` enables those zero-argument tactics and loads their Lean modules. The native tactics operate on Lean goals and have Lean semantics.

## Checking

`check` disables Lean's automatic binding of undeclared identifiers and submits the generated source to Lean. Proof placeholders `...`, `_`, `sorry`, `admit`, and `sorryAx` are rejected in PyLean. A Lean-side audit traverses the dependencies of generated definitions and explicitly bound declarations and rejects any that use `sorryAx`. Both commands load the core `Lean` module so they use the same imports. Only `check` inserts the audit.

Lean diagnostics are mapped to source anchors. Precision is at the declaration header, result annotation, body, or import rather than the individual token within a generated term. Frontend syntax errors retain token locations.
