import unittest

from patchesentinel.engine import analyze


class AnalyzeTests(unittest.TestCase):
    def test_rust_compile_preserves_evidence_line(self):
        report = analyze("build\nerror[E0432]: unresolved import crate::missing\nerror: could not compile demo due to previous error")
        self.assertEqual(report.category, "rust.compile")
        self.assertEqual(report.evidence[0].line, 2)
        self.assertEqual(report.confidence, "high")

    def test_npm_invalid_version(self):
        report = analyze("npm install\nnpm error Invalid Version:\n")
        self.assertEqual(report.category, "node.install")

    def test_rust_test_failure(self):
        report = analyze("running 1 test\ntest parser::bad ... FAILED\n")
        self.assertEqual(report.category, "rust.test")

    def test_unknown_failure_is_not_overclaimed(self):
        report = analyze("pipeline started\nstep failed for an unknown reason")
        self.assertEqual(report.category, "unknown")
        self.assertEqual(report.confidence, "low")

    def test_empty_log(self):
        report = analyze("")
        self.assertEqual(report.category, "unknown")
        self.assertEqual(report.evidence, [])

    def test_evidence_is_bounded(self):
        report = analyze("\n".join(["error[E0308]: mismatch"] * 20))
        self.assertLessEqual(len(report.evidence), 4)


if __name__ == "__main__":
    unittest.main()


class InvestigatorTests(unittest.TestCase):
    def test_collects_source_context_without_writing_files(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from patchesentinel.investigator import investigate

        with TemporaryDirectory() as directory:
            source = Path(directory) / "src" / "main.rs"
            source.parent.mkdir()
            source.write_text("fn main() {\\n    missing();\\n}\\n", encoding="utf-8")
            log = "error[E0425]: cannot find value `missing` in this scope\\n --> src/main.rs:2:5"
            result = investigate(log, directory)
            self.assertEqual(result["diagnosis"]["category"], "rust.compile")
            self.assertEqual(result["source_context"][0]["target_line"], 2)
            self.assertFalse(result["repair_plan"]["automatic_changes"])
            self.assertIn("src/main.rs", source.read_text(encoding="utf-8"))

    def test_unresolved_module_candidates(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from patchesentinel.investigator import investigate

        with TemporaryDirectory() as directory:
            result = investigate("error[E0432]: unresolved import `crate::store`", directory)
            self.assertEqual(result["module_check"]["module"], "store")
            self.assertEqual(result["module_check"]["existing_paths"], [])
