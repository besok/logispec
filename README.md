# Logispec
Logispec is a framework for modeling a system technically:
the limits and rules it must obey,
the dynamic behavior of its distributed systems,
and the checks between the two. Rules are written once and used everywhere.


### Main components

- Rules DSL: the source of truth for limits and technical requirements (reach, sizes, ranges, ordering, units).
- Meta rules: implicit global invariants applied automatically to every plan and state (no overlap, inside the table, tool path clear). Kept separate from lint rules, which check the rule files themselves.
- Metadata: per rule: ID, message, source reference, owner, version, severity, scope, units.
- Behavior models (Quint or TLA+): the dynamic plane: coordination, failures, retries, deadlocks, version desync. They import limits and invariants from the DSL.
- Generators: Z3, Quint/TLA+, Kotlin, Python, Rust, PLC (simple rules and constants), robot constants.
- Docs module: readable rule text and expert explanations generated from the rules and metadata.



### Features

- Static analysis (Z3): contradictions with minimal conflicting rule sets, redundancy, completeness gaps, change impact between versions.
- Meta-rule checks: finds inputs that pass all domain rules but break a global invariant, which exposes missing rules.
- Behavioral verification: counterexample traces for deadlocks, wrong order, failures, stale versions.
- Generated validators and shared test vectors: all targets are tested against the same cases, so they can't drift apart.
- Versioning: every rule set has a version hash that each system reports at runtime, and outdated systems are blocked.
- Traceability: from source document to rule, test and deployed version.

### Features for dsl

- Dimensional & Physical Unit Safety in the Type System
with the dimensional analysis at compile time—catching
`mm` vs. `m`, `kg` vs. `N`, or `deg` vs. `rad` mismatches as type errors,
and automatically normalizing units

- First-Class Intervals, Tolerances, and Geometry Primitives
- Direct Lowering to Restricted Targets
- Non-Software Authors & Domain Traceability
