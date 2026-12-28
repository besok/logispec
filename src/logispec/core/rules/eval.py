import logging
from dataclasses import dataclass, field

from logispec.core.rules.logic import (
    Abs,
    Add,
    BiOp,
    Case,
    CondRule,
    Div,
    Eq,
    Expr,
    Ge,
    GroupRule,
    Gt,
    Le,
    Lt,
    Mul,
    Ne,
    Neg,
    OneRule,
    Range,
    Rule,
    Section,
    Sub,
    Value,
)

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class Passed:
    executed: bool

    def __str__(self) -> str:
        return "Passed" if self.executed else "Skipped"


@dataclass(frozen=True)
class Failed:
    explanation: str = ""

    def __str__(self) -> str:
        return f"Failed: `{self.explanation}`"


@dataclass(frozen=True)
class Errored:
    reason: str = ""

    def __str__(self) -> str:
        return f"Errored: `{self.reason}`"


Outcome = Passed | Failed | Errored


@dataclass(frozen=True)
class ReadableOutcome:
    outcome: Outcome
    item: Rule | Case | Value
    dsc: str

    def __str__(self) -> str:
        lines = []
        lines.append(f" Item:{self.item!s}")
        lines.append(f" {self.outcome}")
        if self.dsc != "":
            lines.append(f" Comments: {self.dsc}")

        return "\n".join(lines)


@dataclass
class Env:
    _values: dict[str, float | int] = field(default_factory=dict)

    def add_val(self, key: str, val: float) -> None:
        if (v := self._values.get(key)) is not None and v != val:
            logger.info(f"`{key}` is already present with `{self._values[key]}` and given `{val}`")

        self._values[key] = val

    def __str__(self) -> str:
        lines = ["Env:"]
        for k, v in self._values.items():
            lines.append(f" - '{k}': '{v}'")
        return "\n".join(lines)


def _max_eps(a: Value | float, b: Value | float) -> float:
    lhs = a._eps if isinstance(a, Value) else None
    rhs = b._eps if isinstance(b, Value) else None

    match (lhs, rhs):
        case None, None:
            return 1e-9
        case (x, None) | (None, x):
            return abs(x)
        case x1, x2:
            return abs(max(x1, x2))


def _eval_value(value: Value | float, ctx: Env) -> float:

    match value:
        case float() | int() as v:
            return v

        case Value(labels=labels, value=float() | int() as v):
            for label in labels:
                ctx.add_val(label, v)
            return v

        case Value(value=Expr() as e):
            return _eval_expr(e, ctx)

        case _:
            raise Exception(f"got unexpected type {type(value)}")


def _eval_expr(expr: Expr, ctx: Env) -> float:
    match expr:
        case Neg(a):
            return _eval_value(a, ctx) * -1
        case Abs(a):
            return abs(_eval_value(a, ctx))
        case Range(v, lo, hi, min_incl, max_incl):
            x = _eval_value(v, ctx)
            low = _eval_value(lo, ctx) - _max_eps(v, lo)
            high = _eval_value(hi, ctx) + _max_eps(v, hi)

            low_ok = low <= x if min_incl else low < x
            high_ok = x <= high if max_incl else x < high
            return int(low_ok and high_ok)
        case BiOp(a, b):
            lhs = _eval_value(a, ctx)
            rhs = _eval_value(b, ctx)
            eps = _max_eps(a, b)
            match expr:
                case Gt():
                    return int(lhs > rhs - eps)
                case Ge():
                    return int(lhs >= rhs - eps)
                case Lt():
                    return int(lhs < rhs + eps)
                case Le():
                    return int(lhs <= rhs + eps)
                case Eq():
                    return int(abs(lhs - rhs) <= eps)
                case Ne():
                    return int(abs(lhs - rhs) > eps)
                case Add():
                    return lhs + rhs
                case Sub():
                    return lhs - rhs
                case Mul():
                    return lhs * rhs
                case Div():
                    return lhs / rhs
                case x:
                    raise TypeError(f"unsupported expression: {x!r}")

        case x:
            raise TypeError(f"unsupported expression: {x!r}")


def _eval_case(case: Case, ctx: Env) -> Outcome:
    try:
        return (
            Passed(executed=False)
            if not bool(_eval_value(case.cond, ctx))
            else (
                Passed(executed=True)
                if bool(_eval_value(case.test, ctx))
                else Failed(f"Case('{case.test.str_eval(ctx)})') failed")
            )
        )

    except Exception as e:
        return Errored(str(e))


def eval_rule(rule: Rule, ctx: Env) -> Outcome:
    try:
        match rule:
            case GroupRule(rules=rules):
                executed = False
                for r in rules:
                    match eval_rule(r, ctx):
                        case Passed(case_executed):
                            if case_executed:
                                executed = True
                        case Errored(reason):
                            return Errored(f"Rule({r.name}) errored: `{reason}`")
                        case Failed(reason):
                            return Failed(f"Rule({r.name}) failed: `{reason}`")
                return Passed(executed)

            case OneRule(test=test):
                return (
                    Passed(executed=True)
                    if bool(_eval_value(test, ctx))
                    else Failed(f"{test.str_eval(ctx)}")
                )

            case CondRule(cases=cases):
                executed = False
                for c in cases:
                    match _eval_case(c, ctx):
                        case Passed(case_executed):
                            if case_executed:
                                executed = True
                        case Errored(r):
                            return Errored(f"A given case {c!s} is errored with {r}")
                        case Failed(r):
                            return Failed(
                                f"A case {c.cond!s} failed the body {c.test.str_eval(ctx)}"
                            )
                return Passed(executed)
            case _:
                raise RuntimeError(f"the type {type(rule)} is undefined")
    except Exception as e:
        return Errored(str(e))


def eval_section(section: Section, ctx: Env) -> list[ReadableOutcome]:
    return [ReadableOutcome(eval_rule(r, ctx), r, "") for r in section.rules]
