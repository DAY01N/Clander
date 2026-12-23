from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import random
import re
from typing import Callable, Iterable, Sequence


@dataclass(frozen=True)
class MathCase:
    args: tuple[float, ...]
    kind: str = "ordinary"


class Corpus:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        if not self.root.is_dir():
            raise ValueError(f"Corpus directory does not exist: {self.root}")
        self.paths = sorted(
            path for path in self.root.rglob("*")
            if path.is_file() and path.suffix.lower() in {".md", ".txt"}
        )

    def read(self, query: str, limit: int = 3) -> list[dict[str, object]]:
        terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if len(term) > 1]
        if not terms or limit < 1:
            return []
        matches: list[tuple[int, str, int, str]] = []
        for path in self.paths:
            lines = path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                lowered = line.lower()
                score = sum(lowered.count(term) for term in terms)
                if score == 0 or len(line.strip()) < 12:
                    continue
                start = max(0, index - 1)
                end = min(len(lines), index + 2)
                excerpt = "\n".join(lines[start:end])[:1200]
                matches.append((score, str(path.relative_to(self.root)), index + 1, excerpt))
        matches.sort(key=lambda item: (-item[0], item[1], item[2]))
        return [
            {"path": path, "line": line, "excerpt": excerpt}
            for _, path, line, excerpt in matches[:limit]
        ]


def numeric_cases(arity: int = 2, count: int = 1000, seed: int = 42) -> list[MathCase]:
    if arity < 1:
        raise ValueError("arity must be at least one")
    if count < 10:
        raise ValueError("at least ten cases are required")
    rng = random.Random(seed)
    edge_values = [
        tuple(0.0 for _ in range(arity)),
        tuple(-1.0 for _ in range(arity)),
        tuple(1.0 for _ in range(arity)),
        tuple(1_000_000.0 for _ in range(arity)),
        tuple(-1_000_000.0 for _ in range(arity)),
        tuple(1e-9 if index % 2 else -1e-9 for index in range(arity)),
    ]
    ordinary_values = [
        tuple((row + column + 1) / 10 for column in range(arity))
        for row in range(1, 5)
    ]
    cases = [MathCase(values, "edge") for values in edge_values]
    cases.extend(MathCase(values, "ordinary") for values in ordinary_values)
    while len(cases) < count:
        values = tuple(rng.uniform(-100, 100) for _ in range(arity))
        cases.append(MathCase(values, "random"))
    return cases[:count]


def _close(actual: object, expected: object) -> bool:
    actual_number = float(actual)
    expected_number = float(expected)
    if not math.isfinite(actual_number) or not math.isfinite(expected_number):
        return False
    return math.isclose(actual_number, expected_number, rel_tol=1e-9, abs_tol=1e-9)


def run_math_tests(
    statement: str,
    candidate: Callable[..., object],
    reference: Callable[..., object],
    cases: Iterable[MathCase | Sequence[float]],
    test_code: str,
    shortcut: str,
) -> dict[str, object]:
    case_list = list(cases)
    if len(case_list) < 1000:
        raise ValueError("Mathematics candidates require at least 1,000 test cases")
    if not test_code.strip():
        raise ValueError("test_code is required")
    failures: list[dict[str, object]] = []
    passed = 0
    for index, case in enumerate(case_list):
        if isinstance(case, MathCase):
            args = case.args
            kind = case.kind
        else:
            args = tuple(case)
            kind = "ordinary"
        expected: object = None
        actual: object = None
        try:
            expected = reference(*args)
            actual = candidate(*args)
            if not _close(actual, expected):
                raise AssertionError("candidate and reference differ")
        except Exception as error:
            failures.append({
                "case": index,
                "kind": kind,
                "inputs": list(args),
                "expected": repr(expected),
                "actual": repr(actual),
                "error": str(error),
            })
        else:
            passed += 1
    return {
        "subject": "mathematics",
        "statement": statement,
        "test_code": test_code,
        "shortcut": shortcut,
        "total_cases": len(case_list),
        "pass_count": passed,
        "fail_count": len(failures),
        "failures": failures,
        "label": "Failed" if failures else None,
    }


def discover(
    statement: str,
    candidate: Callable[..., object],
    reference: Callable[..., object],
    cases: Iterable[MathCase | Sequence[float]],
    test_code: str,
    shortcut: str,
    search: Callable[[str], Iterable[dict[str, object]] | None],
    subject: str = "mathematics",
) -> dict[str, object]:
    if subject.lower() != "mathematics":
        raise ValueError(
            "Physics, chemistry, and biology require domain-specific verifiers "
            "such as simulations or lab datasets"
        )
    report = run_math_tests(statement, candidate, reference, cases, test_code, shortcut)
    if report["fail_count"]:
        report["refinement"] = "Discard this candidate or refine it and run the full test suite again."
        return report
    if search is None:
        raise ValueError("A search adapter is required before labelling a passing candidate")
    matches = list(search(statement) or [])
    for match in matches:
        if not isinstance(match, dict) or not match.get("name") or not match.get("source"):
            raise ValueError("Search matches must include both name and source")
    report["label"] = "Known" if matches else "Candidate"
    report["search"] = {
        "matches": matches,
        "purpose": "Find existing names and sources only; web search does not prove truth.",
    }
    if not matches:
        report["proof_required"] = "Passing tests is not proof; a human or formal proof is still required."
    return report
