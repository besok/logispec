# Logispec
 
Logispec is a framework for modeling systems from the tehcnical boundaries: 
the limits and rules it must obey, 
the dynamic behavior of its distributed systems, and the checks between the two.
The goal is to write rules once and use them everywhere.
 
> **Status:** work in progress. This is a research prototype (0.1.0), so expect breaking changes.
> The rule AST, the evaluator and a first Z3 backend exist.
> Everything under [Roadmap](#roadmap) is not implemented yet.
 
## Direction
 
- The project will most probably be moved to Rust.
- The DSL will become a standalone language instead of a Python framework.
 
The Python code here is used to explore the ideas and semantics.
 
## What works today
 
- **Rules DSL (embedded in Python):** arithmetic, comparisons, ranges, named values (`let`),
  references (`ref`), conditional rules, rule groups and sections.
- **Evaluator:** checks rules against concrete values and reports passed, skipped, failed or errored.
  Comparisons use a tolerance of 0.001.
- **Z3 backend:** translates rules into solver constraints, so you can check whether they are satisfiable.
- **Geometry:** oriented boxes, transforms and a PyVista viewer.
- **Example:** rules for cutting a beam, with a real and a symbolic beam model.
 
## Getting started
 
Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).
 
```bash
uv sync
```
 
```python
from logispec.core.rules.eval import EvalCtx, eval_section
from logispec.core.rules.logic import OneRule, Section, let, ref
from logispec.core.rules.solver import Verifier
 
section = Section("beam", [
    OneRule("length", let("beam.length", 600).in_range(170, 720)),
    OneRule("half", ref("beam.length") / 2 <= 360),
])
 
for result in eval_section(section, EvalCtx()):
    print(result.item.name, result.outcome)
 
verifier = Verifier()
verifier.add(section)
print(verifier.describe())
```
 
Use `.eq()` and `.ne()` for equality, and don't chain comparisons (`a < x < b`); use `in_range`.
Values have no units yet, so keep them consistent (the beam example uses millimeters).
 
## Roadmap
 
### Components
 
- **Meta rules:** global invariants applied to every plan and state (no overlap, inside the table,
  tool path clear). Separate from lint rules, which check the rule files themselves.
- **Metadata:** per rule ID, message, source reference, owner, version, severity, scope and units.
- **Behavior models (Quint or TLA+):** coordination, failures, retries, deadlocks and version desync,
  using limits and invariants from the DSL.
- **Generators:** Quint/TLA+, Kotlin, Python, Rust, PLC (simple rules and constants), robot constants.
- **Docs module:** readable rule text and explanations generated from rules and metadata.
 
### Features
 
- **Static analysis:** minimal conflicting rule sets, redundancy, completeness gaps,
  change impact between versions.
- **Meta-rule checks:** find inputs that pass all domain rules but break a global invariant.
- **Behavioral verification:** counterexample traces for deadlocks, wrong order and stale versions.
- **Shared test vectors:** all targets are tested against the same cases, so they can't drift apart.
- **Versioning:** each system reports its rule set hash at runtime, and outdated systems are blocked.
- **Traceability:** from source document to rule, test and deployed version.
 
### DSL
 
- Unit safety: reject mismatched dimensions (`kg` vs. `N`) and normalize compatible units
  (`mm` vs. `m`, `deg` vs. `rad`).
- First-class intervals, tolerances and geometry primitives.
- Direct translation to restricted targets.
- Authoring and traceability for non-software experts.
 