# PyLean syntax

This reference describes what changes when you write a `.pyl` file instead of a Python file. For a walkthrough of types and proofs, see [PyLean for Python programmers](GETTING_STARTED.md).

## Functions and calls

PyLean uses Python-style indentation, `#` comments, and calls such as `f(x, y)`. Each function parameter has a type annotation, each function has a return annotation, and the body is a single indented `return` statement.

```python
def square(x: Nat) -> Nat:
    return x * x
```

`Nat` means the natural numbers, starting at zero, and `int` means all integers. Use spaces for indentation. Expressions can span lines inside parentheses, brackets, and braces. Identifiers are ASCII, and integer literals are decimal.

Square brackets supply arguments to a type constructor, as in `Array[int]` or `Vec[int, 3]`. Array indexing has no dedicated syntax. A definition with no parameters can be referred to by its name or written with empty parentheses, as in `zero_exists()`.

## Type aliases and refinements

`type Name = ...` gives a type a name. A **refinement** uses braces to add a condition to a type.

```python
type Even = {n: int | n % 2 == 0}
```

The part before the bar names an integer `n`. The part after the bar requires that the remainder when dividing `n` by two is zero. A value of type `Even` contains the integer and evidence that the condition holds.

## Types that depend on values

Python's `list[int]` describes what kind of elements a list contains. In PyLean you can also make a value, such as a length, part of the type.

```python
type Vec[T: Type, n: Nat] = {v: Array[T] | len(v) == n}

def keep_vector(n: Nat, v: Vec[int, n]) -> Vec[int, n]:
    return v

def vector_identity(n: Nat) -> (v: Vec[int, n]) -> Vec[int, n]:
    return keep_vector(n)
```

`Vec` takes two arguments. `T` is the element type, and `n` is a natural number. `len(v)` is the length of the array `v`. As a result, `Vec[int, 3]` requires length three and `Vec[int, 4]` requires length four. This is what makes `Vec` a **dependent type**. One of its arguments is a value.

In `keep_vector`, the annotation on `v` can use `n` because `n` comes first. For example, `keep_vector(3, v)` requires a vector of length three and returns a vector of length three. The signature states that relationship for every `n`.

The form `(x: T) -> U` describes a function type. The name `x` can appear in `U`. For example, `(n: Nat) -> Vec[int, n]` describes a function whose result has the length supplied as input. In `vector_identity`, the same arrow syntax says the result is itself a function, still waiting for a vector `v`.

## Generic parameters and universes

A function can declare type parameters in brackets before its ordinary parameters.

```python
u: universe

def identity[T: Type[u]](x: T) -> T:
    return x
```

Write `identity(3)` and the checker infers `T` from `3`. Function parameters declared in brackets are implicit. Type aliases such as `Vec` take their bracket arguments explicitly, as in `Vec[int, 3]`.

Write one universe declaration per line, such as `u: universe`, before using that name. `Type[u]` and `Sort[u]` accept a declared name or a nonnegative integer. Bare `Type` means `Type[0]`. `Sort[0]` is `Prop`, `Sort[1]` is `Type[0]`, and so on.

## Claims and proofs

`Prop` is the type of mathematical claims. `Proof[P]` is the type of evidence that the claim `P` holds. Use it in a parameter or return annotation.

```python
def reuse_proof[P: Prop](p: Proof[P]) -> Proof[P]:
    return p

def reflexive(x: Nat) -> Proof[x == x]:
    return by rfl()

def all_reflexive() -> Proof[forall(x: Nat, x == x)]:
    return reflexive
```

`forall(x: T, P)` means `P` holds for every `x` of type `T`. `exists(x: T, P)` means it holds for at least one such `x`. The name `x` is available within `P`. Nest quantifiers to introduce several names.

Comparisons such as `==`, `!=`, and `<=` form propositions. `and`, `or`, and `not` combine or negate them. For example, `x >= 0 and x < 10` expresses two bounds on `x`. Write the two comparisons explicitly, since a chain like `0 <= x < 10` is unsupported.

From tightest to loosest, operators bind in this order:

| Syntax | Meaning |
| --- | --- |
| `f(x)`, `F[X]` | Application |
| `**` | Power, groups from the right |
| Prefix `-` | Negation of a number |
| `*`, `/`, `%` | Multiplication, division, remainder |
| `+`, `-` | Addition, subtraction |
| `==`, `!=`, `<`, `<=`, `>`, `>=` | Comparisons |
| `not` | Negation of a claim |
| `and` | Both claims hold |
| `or` | At least one claim holds |

## Imports and tactic calls

Place imports before declarations. `import lean.Mathlib` loads a library module. `from lean.Nat import add_comm` makes the declaration `Nat.add_comm` available as `add_comm`. A dotted name such as `Nat.add_comm` names a declaration in a namespace.

`return by rfl()` uses a **tactic**, a command that constructs a proof. A return body can contain one tactic call. `rfl()`, `exact(term)`, and `apply(term)` are available by default. Use `from lean.tactics import omega, ring` to enable `omega()` and `ring()`.

Proof and term placeholders such as `...`, `_`, `sorry`, `admit`, and `sorryAx` are rejected.
