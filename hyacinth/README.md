# Hyacinth

Hyacinth is a small, local formula-discovery workbench. It automates the **Read → Propose → Test → Judge → Refine or discard → Search → Report** loop for mathematics candidates.

It is not a trained neural network, and it does not certify that a formula is new or proven. A candidate generator or the caller supplies a precise statement and Python functions; hyacinth runs the checks and applies the required labels.

## Workflow

1. **Read:** `Corpus.read` returns relevant excerpts from local `.md` or `.txt` files.
2. **Propose:** supply a statement, a candidate function, a reference function, and the test code.
3. **Test:** mathematics candidates require at least 1,000 cases. `numeric_cases` includes ordinary, edge, and seeded random cases, including zero, negatives, and large values.
4. **Judge:** every failure is retained with its inputs, expected value, actual value, and error.
5. **Refine or discard:** a failing candidate is labelled **Failed** and must be refined and retested or discarded.
6. **Search:** inject a search adapter to find existing names and sources. Search is never used as proof of truth.
7. **Report:** a passing candidate is labelled **Known** when the adapter returns a match, otherwise **Candidate**. A Candidate still needs human or formal proof.

The exact result labels are:

- **Failed:** one or more test cases broke; all failing cases are shown.
- **Known:** all tests passed and the search adapter found an existing name/source.
- **Candidate:** all tests passed and the search adapter found no match; this is not a claim of novelty or proof.

Physics, chemistry, and biology are rejected by the mathematics workflow. They need domain-specific verifiers such as simulations or lab datasets.

## Run locally

From the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 -m hyacinth read --corpus /path/to/text --query "capacitor energy"
python3 -m hyacinth demo --kind failed
```

The failed demo intentionally uses a false shortcut so the failure report can be inspected. It does not present that shortcut as science.

For a known demo, provide a source actually returned by a web search:

```bash
python3 -m hyacinth demo --kind known --known-source "Formula name|https://actual-source-url"
```

## Python API

```python
from hyacinth import discover, numeric_cases

report = discover(
    statement="For real a and b, (a + b)^2 = a^2 + 2ab + b^2.",
    candidate=lambda a, b: a * a + 2 * a * b + b * b,
    reference=lambda a, b: (a + b) ** 2,
    cases=numeric_cases(arity=2, count=1000, seed=42),
    test_code="the complete test code as a string",
    shortcut="Expand a square without evaluating the sum first.",
    search=lambda statement: [{
        "name": "Standard algebraic identities",
        "source": "https://flexbooks.ck12.org/cbook/ck-12-cbse-maths-class-8/section/12.5/primary/lesson/standard-algebraic-identities/",
        "url": "https://flexbooks.ck12.org/cbook/ck-12-cbse-maths-class-8/section/12.5/primary/lesson/standard-algebraic-identities/",
    }],
)
```

The search callback must return an iterable of match dictionaries or an empty iterable. Each match must include `name` and `source`. It must represent a real search; passing tests alone never produces a `Candidate` label. The `test_code` string is included for reproducibility; the checks themselves execute the supplied candidate and reference Python functions.

## Corpus and copyright

NCERT PDFs and OCR transcripts are not stored in this repository. Keep copyrighted source material in a separate local directory and pass that directory with `--corpus`. OCR formulas and structures should be checked against the original PDFs before being used as evidence.
