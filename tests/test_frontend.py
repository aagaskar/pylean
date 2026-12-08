from pathlib import Path
import textwrap
import unittest

from pylean.codegen import transpile
from pylean.diagnostics import FrontendError, Location
from pylean.lean import format_message


class FrontendTests(unittest.TestCase):
    def test_deterministic_lowering(self):
        source = textwrap.dedent("""\
            import lean.Mathlib
            import lean.Mathlib
            from lean.Nat import add_comm
            type Vec[T: Type, n: Nat] = {v: Array[T] | len(v) == n}
            def commutes(a: Nat, b: Nat) -> Proof[a + b == b + a]:
                return add_comm(a, b)
            def identity[T: Type](x: T) -> T:
                return x
            """)
        generated = transpile(source)
        self.assertEqual(generated, transpile(source))
        self.assertEqual(generated.source.count("import Mathlib"), 1)
        self.assertNotIn("import Nat", generated.source)
        self.assertIn("def Vec (T : Type) (n : Nat)", generated.source)
        self.assertIn("{v : (Array T) // ((_root_.Array.size v) = n)}", generated.source)
        self.assertIn("(_root_.Nat.add_comm a b)", generated.source)
        self.assertIn("def identity {T : Type} (x : T)", generated.source)
        line = generated.source.splitlines().index("  (_root_.Nat.add_comm a b)") + 1
        self.assertEqual(generated.location(line), Location(6, 12))

    def test_precedence_and_shadowing(self):
        source = textwrap.dedent("""\
            from lean.Nat import add_comm
            def precedence(a: Nat, b: Nat, c: Nat) -> Nat:
                return a + b * c**2**3
            def local_name(add_comm: Nat) -> Nat:
                return add_comm
            """)
        lean = transpile(source).source
        self.assertIn("(a + (b * (c ^ (2 ^ 3))))", lean)
        self.assertIn("  add_comm\n", lean)

    def test_universe_syntax(self):
        lean = transpile(textwrap.dedent("""\
            u: universe
            v: universe
            type Higher = Type[1]
            def polymorphic[A: Sort[u], B: Type[v]](x: A, y: B) -> A:
                return x
            """)).source
        self.assertIn("universe u\n", lean)
        self.assertIn("universe v\n", lean)
        self.assertIn("(Type 1)", lean)
        self.assertIn("{A : (Sort u)} {B : (Type v)}", lean)

    def test_malformed_surface(self):
        cases = [
            ("universe(u)\n", "expected"),
            ("u: Nat\n", "expected 'universe'"),
            ("u: universe = 0\n", "end of the statement"),
            ("type T = Type[]\n", "identifier"),
            ("type T = Sort[u, v]\n", "expected"),
            ("def bad x: Nat -> Nat:\n    return x\n", "expected"),
            ("def bad(x: Nat -> Nat:\n    return x\n", "EOF"),
            ("def bad(x: Nat) -> Nat:\nreturn x\n", "indented"),
            ("type T = 1 < 2 < 3\n", "chained comparisons"),
            ("def bad(x: Nat, x: Nat) -> Nat:\n    return x\n", "duplicate parameter"),
            ("from lean.A import a\nfrom lean.B import a\n", "ambiguous"),
            ("def bad() -> Proof[True]:\n    return by ring()\n", "unavailable"),
            ("def bad() -> Proof[True]:\n    return by rfl(0)\n", "expects 0"),
        ]
        for source, message in cases:
            with self.subTest(source=source), self.assertRaisesRegex(FrontendError, message):
                transpile(source)

    def test_unfinished_syntax(self):
        for body in ("sorry", "admit", "sorryAx", "by sorry()", "...", "_"):
            with self.subTest(body=body), self.assertRaisesRegex(FrontendError, "unfinished"):
                transpile(f"def missing() -> Proof[True]:\n    return {body}\n")

    def test_import_header_diagnostic(self):
        generated = transpile("# modules\nimport lean.Init\nimport lean.NoSuchModule\n", checking=True)
        message = format_message(
            '{"severity":"error","data":"unknown module prefix \'NoSuchModule\'","pos":{"line":1}}',
            generated, Path("example.pyl"), Path("Generated.lean"),
        )
        self.assertEqual(message, "example.pyl:3:13: error: unknown module prefix 'NoSuchModule'")
