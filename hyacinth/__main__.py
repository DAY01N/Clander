from __future__ import annotations

import argparse
import json
import math
from typing import Sequence

from .core import Corpus, discover, numeric_cases


EXPANSION_TEST_CODE = """import math
from hyacinth import numeric_cases

cases = numeric_cases(arity=2, count=1000, seed=42)
for case in cases:
    a, b = case.args
    assert math.isclose(a * a + 2 * a * b + b * b, (a + b) ** 2)
"""

SHORTCUT_TEST_CODE = """import math
from hyacinth import numeric_cases

cases = numeric_cases(arity=2, count=1000, seed=42)
for case in cases:
    a, b = case.args
    assert math.isclose(a + b, math.hypot(a, b))
"""


def _known_search(items: Sequence[str]):
    matches = []
    for item in items:
        if "|" not in item:
            raise ValueError("Known sources must use Name|Source URL format")
        name, url = item.split("|", 1)
        name = name.strip()
        url = url.strip()
        if not name or not url:
            raise ValueError("Known sources must include a name and source URL")
        matches.append({"name": name, "source": url, "url": url})
    return lambda statement: matches


def _demo(kind: str, known_sources: Sequence[str]) -> dict[str, object]:
    if kind == "known":
        if not known_sources:
            raise ValueError("The known demo requires --known-source Name|Source URL")
        statement = "For real a and b, (a + b)^2 = a^2 + 2ab + b^2."
        report = discover(
            statement,
            lambda a, b: a * a + 2 * a * b + b * b,
            lambda a, b: (a + b) ** 2,
            numeric_cases(arity=2, count=1000, seed=42),
            EXPANSION_TEST_CODE,
            "Expand a square without first evaluating the sum.",
            _known_search(known_sources),
        )
        return report
    statement = "For real a and b, sqrt(a^2 + b^2) = a + b."
    return discover(
        statement,
        lambda a, b: a + b,
        lambda a, b: math.hypot(a, b),
        numeric_cases(arity=2, count=1000, seed=42),
        SHORTCUT_TEST_CODE,
        "This is a deliberately false shortcut included to demonstrate failure reporting.",
        lambda statement: [],
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hyacinth")
    commands = parser.add_subparsers(dest="command", required=True)
    read_parser = commands.add_parser("read", help="Read relevant excerpts from a local text corpus")
    read_parser.add_argument("--corpus", required=True)
    read_parser.add_argument("--query", required=True)
    read_parser.add_argument("--limit", type=int, default=3)
    demo_parser = commands.add_parser("demo", help="Run a known or deliberately false math candidate")
    demo_parser.add_argument("--kind", choices=("known", "failed"), default="failed")
    demo_parser.add_argument("--known-source", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == "read":
            result = Corpus(args.corpus).read(args.query, args.limit)
        else:
            result = _demo(args.kind, args.known_source)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
