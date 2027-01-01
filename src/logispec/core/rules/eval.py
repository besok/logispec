import logging
from dataclasses import dataclass

from logispec.core.rules import EvalCtx
from logispec.core.rules.logic import (
    Abs,
    Add,
    Bind,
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
    Num,
    OneRule,
    Range,
    Ref,
    Rule,
    Section,
    Sub,
)

logger = logging.getLogger(__name__)


class EvalException(Exception):
    pass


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
    item: Rule | Case | Expr
    dsc: str

    def __str__(self) -> str:
        lines = []
        lines.append(f" Item:{self.item!s}")
        lines.append(f" {self.outcome}")
        if self.dsc != "":
            lines.append(f" Comments: {self.dsc}")

        return "\n".join(lines)


def _bind_refs(item: Section | Rule | Case | Expr, ctx: EvalCtx) -> None:
    match item:
        case Case(cond, test):
            _bind_refs(cond, ctx)
            _bind_refs(test, ctx)
        case OneRule(test=test):
            _bind_refs(test, ctx)
        case CondRule(cases=cases):
            for c in cases:
                _bind_refs(c, ctx)

        case GroupRule(rules=rules):
            for r in rules:
                _bind_refs(r, ctx)
        case Bind(lhs,rhs):
            if (lt:=type(lhs)) is not Ref:
                raise EvalException(f"the type for lhs is not Ref: {lt}")

            
            


def _eval_expr(expr: Expr, ctx: EvalCtx) -> float | None:

    match expr:
        case Ref(l):
            ctx.get

            return l
        case Num(v):
            return v
        case Bind(label, value):
            lhs = _eval_expr(label, ctx)
            rhs = _eval_expr(value, ctx)

            if not isinstance(lhs, str) or not isinstance(rhs, float):
                raise EvalException(f"unexpected lhs {type(lhs)} or rhs {type(rhs)}")

            ctx.add(lhs, rhs)
            return rhs

        case Neg(a):
            return _eval_value(a, ctx) * -1

        case _:
            raise EvalException(f"got unexpected type {type(expr)} for expression")


def _eval_expr(expr: Expr, ctx: EvalCtx) -> float:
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


def _eval_case(case: Case, ctx: EvalCtx) -> Outcome:
    try:
        return (
            Passed(executed=False)
            if not bool(_eval_expr(case.cond, ctx))
            else (
                Passed(executed=True)
                if bool(_eval_expr(case.test, ctx))
                else Failed(f"Case('{case.test.str_eval(ctx)})') failed")
            )
        )

    except EvalException as e:
        return Errored(str(e))


def eval_rule(rule: Rule, ctx: EvalCtx) -> Outcome:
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
    except EvalException as e:
        return Errored(str(e))


def eval_section(section: Section, ctx: EvalCtx) -> list[ReadableOutcome]:
    return [ReadableOutcome(eval_rule(r, ctx), r, "") for r in section.rules]
