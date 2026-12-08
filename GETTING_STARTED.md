# PyLean for Python programmers

A Python annotation like `list[int]` tells a type checker what the elements of a list are. Suppose a function takes an integer `n` and promises to return exactly `n` elements. Can the checker catch a function that accidentally returns `n + 1`? That promise is our starting point for dependent types and formal verification.

PyLean is a Python-shaped language for writing definitions and mathematical claims. It rewrites them in Lean so the Lean compiler can verify that definitions meet their types and proofs establish their claims. In formal verification, you state a property precisely and use a checker to validate the proof. You can follow this guide with basic Python and no Lean experience.

## What can a type checker guarantee?

Consider a Python function that makes room for `n` measurements. It has an off-by-one bug.

```python
def zeros(n: int) -> list[int]:
    return [0] * (n + 1)
```

The annotation helps catch a result like a list of strings. Here the function returns a list of integers, so it satisfies the annotated return type even with the bug. A test such as `assert len(zeros(3)) == 3` catches it for that input. A runtime check could also enforce the condition on each call.

Python's typing system can express some facts about values. A fixed-length tuple type can describe exactly three integers, and `Literal` and overloads can describe cases for particular inputs. Standard Python annotations lack a general way to let the ordinary parameter `n` determine the result's type and have the checker efficiently verify the relationship for every `n`. That is the job of a dependent type. [Python typing specification on literal types](https://typing.python.org/en/latest/spec/literal.html)

## Make the length part of the type

In PyLean, `Vec[int, 3]` means an integer array of length three. Replace the literal `3` with the parameter `n`, and `Vec[int, n]` becomes a family of result types indexed by the input value. A **dependent type** is a type that can refer to a value this way.

Follow the [installation steps](README.md#install), save this as `zeros.pyl` in the project folder, and run `pylean check zeros.pyl`.

```python
from lean.Array import replicate, size_replicate
from lean.Subtype import mk

type Vec[T: Type, n: Nat] = {v: Array[T] | len(v) == n}

def zeros(n: Nat) -> Vec[int, n]:
    return mk(replicate(n, 0), size_replicate())
```

- `Nat` is the type of natural numbers, starting at zero. `int` is the type of all integers.
- `Vec[T: Type, n: Nat]` takes an element type `T` and a length `n`. The braces describe an array `v` paired with evidence that `len(v) == n`.
- `replicate(n, 0)` builds the array. `size_replicate()` supplies a library proof that its length is `n`.
- `mk` is short for the imported constructor `Subtype.mk`. A constructor makes a value of a particular type. Here its first argument is the array and its second argument is the proof that the array meets the length requirement. Together they form a value of type `Vec[int, n]`.

Now change `replicate(n, 0)` to `replicate(n + 1, 0)` and run the checker again. It rejects the definition because the array and its proof describe length `n + 1`, while the signature demands length `n`. The original check covers every natural number `n` without running the function on sample inputs. The type specifies length. An array filled with ones would meet that same length requirement, so zero-filled contents would need an additional claim if you wanted the checker to guarantee them too.

## Read a proof as a return value

A **proposition** is a claim. For example, an array might have length `n`, or addition might give the same result in either order. A **proof** is evidence for a particular proposition. In PyLean, `Proof[P]` is the type of evidence for the claim `P`.

```python
from lean.Nat import add_comm

def addition_commutes(a: Nat, b: Nat) -> Proof[a + b == b + a]:
    return add_comm(a, b)
```

For any inputs `a` and `b`, the function must return evidence for the equality written in its signature. The library theorem `add_comm` supplies that evidence. In Python, the comparison expression `a + b == b + a` would compute a Boolean from concrete inputs. In PyLean, it describes the claim to be proved.

You can pass evidence into a function too. `Prop` is the type of propositions, so `P: Prop` names a claim and `p: Proof[P]` names evidence for that claim.

```python
def reuse_proof[P: Prop](p: Proof[P]) -> Proof[P]:
    return p
```

A **tactic** asks Lean to build a proof. For example, `rfl()` works when both sides of an equality are the same after Lean evaluates reducible expressions. Lean checks the proof the tactic produces.

```python
def same_number(n: Nat) -> Proof[n == n]:
    return by rfl()
```

`forall(x: Nat, P)` says that `P` holds for every natural number `x`. A proof of that claim can be used like a function that supplies evidence for any given `x`. `exists(x: Nat, P)` says that `P` holds for some natural number `x`. To prove existence directly, give a value and evidence that it satisfies the claim. The value is called a **witness**.

```python
from lean.Exists import intro

def all_reflexive() -> Proof[forall(x: Nat, x == x)]:
    return same_number

def zero_exists() -> Proof[exists(x: Nat, x == 0)]:
    return intro(0, same_number(0))
```

To run this last example, save it with the `same_number` definition above it and put the import at the top of the file.

## Why types have levels

The number `3` has type `Nat`. What is the type of `Nat` itself? In Lean, it is `Type[0]`, usually written `Type`. And `Type[0]` has type `Type[1]`. These levels are called **universes**. The hierarchy lets a program take types as inputs while keeping each level distinct from the type that classifies it.

In `Vec[T: Type, n: Nat]`, the two annotations say what you may pass in. `T` is a type at level zero, such as `int`, and `n` is a natural number. For a function that should work at any level, name the level with `u: universe` and write `Type[u]`.

```python
u: universe

def identity[T: Type[u]](x: T) -> T:
    return x
```

Call `identity(3)` and Lean can infer `T` from the argument and `u` from its type. You may also see `Sort[u]`, which uses a numbering scheme that includes propositions. `Sort[0]` is `Prop`, `Sort[1]` is `Type[0]`, and `Sort[2]` is `Type[1]`.

## What PyLean adds to Python syntax

A `.pyl` file borrows Python's indentation, annotated parameters, and calls such as `f(x)`. Each function declares its parameter and result types and has a single `return` statement. These are the extensions used in this guide and the project examples.

| Syntax | How to read it |
| --- | --- |
| `type Whole = Nat` | Give a type another name. |
| `{n: int \| n > 0}` | A refinement type containing an integer and evidence that it is positive. |
| `Vec[int, n]` | Apply a type constructor to an element type and a length. |
| `(n: Nat) -> Vec[int, n]` | A function type whose result may refer to its input. |
| `def identity[T: Type](x: T) -> T` | Declare a type parameter that the checker can infer from the argument. |
| `Proof[P]` | Evidence for proposition `P`, in a parameter or return annotation. |
| `forall(x: T, P)` and `exists(x: T, P)` | Bind `x` in a claim about every value or some value of type `T`. |
| `return by rfl()` | Ask a tactic to construct evidence for the return type. |
| `u: universe`, `Type[u]`, `Sort[u]` | Name and use a level in the type hierarchy. |
| `import lean.Mathlib` and `from lean.Nat import add_comm` | Load a library module and bring a named declaration into scope, respectively. |

Comparisons form propositions, and `and`, `or`, and `not` combine claims. For example, `n >= 0 and n < 10` says both bounds hold. In type expressions, brackets such as `Vec[int, n]` supply arguments to a type constructor.

## Run the examples

```sh
pylean check examples/types.pyl
pylean check examples/proofs.pyl
```

A successful check exits with status zero. A failure points to the source and reports the type mismatch or unproved claim. To see what PyLean sends to Lean, run `pylean transpile examples/types.pyl`.

Try the [Mathlib translation examples](examples/mathlib_roundtrip.pyl) for more involved definitions and proofs, or look up syntax in the [language reference](LANGUAGE.md).
