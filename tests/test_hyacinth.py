import math
from pathlib import Path
import tempfile
import unittest

from hyacinth import Corpus, discover, numeric_cases, run_math_tests


class HyacinthTests(unittest.TestCase):
    def test_numeric_cases_cover_required_groups(self):
        cases = numeric_cases(arity=2, count=1000, seed=7)
        self.assertEqual(len(cases), 1000)
        self.assertEqual({case.kind for case in cases}, {"ordinary", "edge", "random"})
        self.assertTrue(any(0 in case.args for case in cases if case.kind == "edge"))
        self.assertTrue(any(-1 in case.args for case in cases if case.kind == "edge"))
        self.assertTrue(any(1_000_000 in case.args for case in cases if case.kind == "edge"))

    def test_failed_candidate_reports_every_failure(self):
        report = discover(
            "sqrt(a^2 + b^2) = a + b",
            lambda a, b: a + b,
            lambda a, b: math.hypot(a, b),
            numeric_cases(count=1000),
            "test code",
            "demonstration",
            lambda statement: [],
        )
        self.assertEqual(report["label"], "Failed")
        self.assertEqual(report["total_cases"], 1000)
        self.assertGreater(report["fail_count"], 0)
        self.assertEqual(len(report["failures"]), report["fail_count"])
        self.assertEqual(report["pass_count"] + report["fail_count"], 1000)

    def test_known_candidate_uses_search_source(self):
        source = {
            "name": "Standard algebraic identities",
            "source": "https://flexbooks.ck12.org/cbook/ck-12-cbse-maths-class-8/section/12.5/primary/lesson/standard-algebraic-identities/",
            "url": "https://flexbooks.ck12.org/cbook/ck-12-cbse-maths-class-8/section/12.5/primary/lesson/standard-algebraic-identities/",
        }
        report = discover(
            "(a + b)^2 expansion",
            lambda a, b: a * a + 2 * a * b + b * b,
            lambda a, b: (a + b) ** 2,
            numeric_cases(count=1000),
            "test code",
            "expand a square",
            lambda statement: [source],
        )
        self.assertEqual(report["label"], "Known")
        self.assertEqual(report["pass_count"], 1000)
        self.assertEqual(report["search"]["matches"], [source])

    def test_passing_candidate_without_match_needs_proof(self):
        report = discover(
            "test identity",
            lambda a, b: (a + b) ** 2,
            lambda a, b: (a + b) ** 2,
            numeric_cases(count=1000),
            "test code",
            "test shortcut",
            lambda statement: [],
        )
        self.assertEqual(report["label"], "Candidate")
        self.assertIn("not proof", report["proof_required"])

    def test_known_match_requires_name_and_source(self):
        with self.assertRaises(ValueError):
            discover(
                "test identity",
                lambda a, b: a + b,
                lambda a, b: a + b,
                numeric_cases(count=1000),
                "test code",
                "test shortcut",
                lambda statement: [{"name": "missing source"}],
            )

    def test_passing_candidate_requires_search_adapter(self):
        with self.assertRaises(ValueError):
            discover(
                "test identity",
                lambda a, b: a + b,
                lambda a, b: a + b,
                numeric_cases(count=1000),
                "test code",
                "test shortcut",
                None,
            )

    def test_non_math_subject_is_rejected(self):
        with self.assertRaises(ValueError):
            discover(
                "physics claim",
                lambda a: a,
                lambda a: a,
                numeric_cases(arity=1, count=1000),
                "test code",
                "test shortcut",
                lambda statement: [],
                subject="physics",
            )

    def test_fewer_than_one_thousand_cases_are_rejected(self):
        with self.assertRaises(ValueError):
            run_math_tests(
                "too short",
                lambda a: a,
                lambda a: a,
                numeric_cases(arity=1, count=10),
                "test code",
                "test shortcut",
            )

    def test_corpus_read_returns_local_excerpts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "notes.md"
            path.write_text("A capacitor stores energy in an electric field.\n", encoding="utf-8")
            result = Corpus(directory).read("capacitor energy")
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["path"], "notes.md")
            self.assertIn("capacitor", result[0]["excerpt"])


if __name__ == "__main__":
    unittest.main()
