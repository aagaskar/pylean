from contextlib import redirect_stderr
import io
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest

from pylean.cli import main
from pylean.codegen import transpile


ROOT = Path(__file__).resolve().parents[1]


class LeanIntegrationTests(unittest.TestCase):
    def check(self, path, project=ROOT):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            status = main(["check", str(path), "--lake-dir", str(project)])
        return status, stderr.getvalue()

    def test_examples(self):
        for path in sorted((ROOT / "examples").glob("*.pyl")):
            with self.subTest(path=path.name):
                status, stderr = self.check(path)
                self.assertEqual(status, 0, stderr)

    def test_mathlib_roundtrip(self):
        example = ROOT / "examples" / "mathlib_roundtrip.pyl"
        comparisons = ROOT / "tests" / "mathlib_roundtrip.lean"
        generated = transpile(example.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            lean_file = Path(directory) / "RoundTrip.lean"
            lean_file.write_text(
                generated.source + "\n" + comparisons.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            result = subprocess.run(
                ["lake", "env", "lean", str(lean_file)],
                cwd=ROOT, text=True, capture_output=True,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_semantic_rejections(self):
        source = """\
            from lean.Nat import unknown_declaration_for_pylean_test
            type Sized[n: Nat] = {v: Array[Nat] | len(v) == n}
            def invalid_proof() -> Proof[1 == 2]:
                return by rfl()
            def wrong_type() -> Nat:
                return True
            def wrong_index(v: Sized[1]) -> Sized[2]:
                return v
            def unproven() -> Proof[False]:
                return by apply(False.elim)
            def invalid_proof_type(p: Proof[Nat]) -> Nat:
                return 0
            type NotAType = 4
            type BadLevel = Sort[missing_level]
            """
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.pyl"
            path.write_text(textwrap.dedent(source), encoding="utf-8")
            status, stderr = self.check(path)
            self.assertEqual(status, 1, stderr)
            for line, reason in [
                (1, "unknown Lean declaration"),
                (4, "rfl"),
                (6, "Type mismatch"),
                (8, "Type mismatch"),
                (10, "unsolved goals"),
                (11, "Type mismatch"),
                (13, "failed to synthesize"),
                (14, "unknown universe level"),
            ]:
                with self.subTest(line=line):
                    self.assertRegex(stderr, rf"{path}:{line}:\d+: error: [^\n]*{reason}")

    def test_missing_module(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.pyl"
            path.write_text("import lean.Init\nimport lean.NoSuchPyLeanModule\n", encoding="utf-8")
            status, stderr = self.check(path)
            self.assertEqual(status, 1, stderr)
            self.assertIn(f"{path}:2:13: error:", stderr)
            self.assertIn("NoSuchPyLeanModule", stderr)

    def test_transitive_sorry_dependency(self):
        # Deliberately build an incomplete native module to exercise the audit.
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "lakefile.toml").write_text('name = "audit_fixture"\n', encoding="utf-8")
            (project / "lean-toolchain").write_bytes((ROOT / "lean-toolchain").read_bytes())
            library = project / ".lake/build/lib/lean"
            library.mkdir(parents=True)
            (project / "Fixture.lean").write_text(
                "namespace Fixture\ntheorem incomplete : False := by sorry\n"
                "theorem indirect : False := incomplete\nend Fixture\n",
                encoding="utf-8",
            )
            build = subprocess.run(
                ["lake", "env", "lean", "-o", str(library / "Fixture.olean"), "Fixture.lean"],
                cwd=project, text=True, capture_output=True,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            path = project / "dirty.pyl"
            path.write_text(
                "import lean.Fixture\ndef bad() -> Proof[False]:\n    return Fixture.indirect\n",
                encoding="utf-8",
            )
            status, stderr = self.check(path, project)
            self.assertEqual(status, 1, stderr)
            self.assertIn(f"{path}:2:1: error: declaration 'bad' depends on sorryAx", stderr)
