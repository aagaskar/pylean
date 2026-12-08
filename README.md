# PyLean

PyLean is a Python-inspired surface language for Lean 4. It translates `.pyl` files into Lean source and uses Lean to elaborate definitions, run tactics, and check proofs. Mathlib declarations are used directly through Lean imports.

```python
import lean.Mathlib
from lean.Nat import add_comm

def addition_commutes(a: Nat, b: Nat) -> Proof[a + b == b + a]:
    return add_comm(a, b)
```

New to Lean? Start with [PyLean for Python programmers](GETTING_STARTED.html) ([Markdown](GETTING_STARTED.md)).

## Install

From the project checkout, with Python 3.10+ and [Elan](https://github.com/leanprover/elan) installed:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
lake exe cache get
```

Elan selects Lean from `lean-toolchain`. Lake uses the locked Mathlib and dependency revisions in `lake-manifest.json`. The cache command downloads compiled dependencies. If the cache is unavailable for your platform, `lake build Mathlib` can build them from source.

## Use

```sh
pylean transpile examples/commutativity.pyl
pylean check examples/commutativity.pyl
pylean check examples/types.pyl
pylean check examples/proofs.pyl
```

You can also run `python -m pylean` from the checkout without installing the Python package. `transpile` writes Lean source to stdout. `check` runs Lean through Lake, reports diagnostics on stderr, and exits nonzero for a failed check. Lean errors are mapped to the relevant declaration, annotation, import, or return expression in the PyLean source.

Run from the checkout to use its pinned Lake workspace. The checker searches for a Lake configuration starting at the working directory, then at the input file's directory and the package checkout. Use `pylean check file.pyl --lake-dir /path/to/workspace` to select one explicitly.

## Mathlib round-trip example

[mathlib_roundtrip.pyl](examples/mathlib_roundtrip.pyl) re-expresses five Mathlib
declarations using PyLean syntax.

| Mathlib declaration | What the PyLean version demonstrates |
| --- | --- |
| `Function.swap` | Reversing the arguments of a function with a dependent result type |
| `Function.Bijective` | Expanding injectivity and surjectivity using nested quantifiers |
| `Function.LeftInverse.surjective` | Constructing a preimage from an inverse and its proof |
| `IsSquare` | Expressing the existence of an integer square root |
| `sub_sq` | Proving the integer subtraction identity with `ring` |

The integration test appends [Lean equality checks](tests/mathlib_roundtrip.lean)
to the transpiled source. Lean checks the definitions by definitional equality.
For theorems, Lean checks that the complete statements agree and uses proof
irrelevance to equate the proofs. The function examples are verified at
arbitrary universe levels, and the algebra examples use `Int`.

```sh
pylean check examples/mathlib_roundtrip.pyl
```

## Test

```sh
python -m unittest discover -s tests -v
```

The integration tests invoke Lean, including for invalid proofs, type and index mismatches, unresolved imports, and a transitive dependency on an unfinished native Lean proof.

See the [language specification](LANGUAGE.md) for the provisional syntax and the [roadmap](ROADMAP.md) for future work.
