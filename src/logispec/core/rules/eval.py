import logging
from dataclasses import dataclass, field

from logispec.core.rules.logic import (
    Abs,
    Add,
    BiOp,
    Case,
    CondRule,
    Def,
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
    OneOp,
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


@dataclass
class EvalCtx:
    _values: dict[str, float | int] = field(default_factory=dict)
    _defs: dict[str, Expr] = field(default_factory=dict)
    _eps: float = 1e-3

    def eps(self) -> float:
        return self._eps

    def add_def(self, label: str, expr: Expr) -> None:
        if (cv := self._defs.get(label)) is not None and cv != expr:
            raise EvalException(f"{label} is already defined with {cv!s} but got {expr!s}")

        def refs(expr: Expr) -> set[str]:
            match expr:
                case Ref(label):
                    return {label}
                case Def(label, value):
                    return {label} | refs(value)
                case Range(arg, lo, hi):
                    return refs(arg) | refs(lo) | refs(hi)
                case OneOp(arg):
                    return refs(arg)
                case BiOp(lhs, rhs):
                    return refs(lhs) | refs(rhs)
                case Num():
                    return set()
                case _:
                    raise EvalException(f"Unexpected expr type: {type(expr)}")

        pending, visited = refs(expr), set()

        while pending:
            name = pending.pop()
            if name == label:
                raise EvalException(f"({name} := {expr!s}) has a cycle def!")
            if name not in visited and (d := self._defs.get(name)) is not None:
                visited.add(name)
                pending |= refs(d)

        self._defs[label] = expr

    def get(self, key: str) -> float | None:
        if (v := self._values.get(key)) is not None:
            return v

        if key not in self._defs:
            return None

        val = _eval_expr(self._defs[key], self)
        self._values[key] = val
        return val

    def _show(self, expr: Expr) -> str:
        match expr:
            case Ref(l):
                return str(v) if (v := self.get(l)) is not None else l
            case Num(n):
                return str(n)
            case Def(lhs, rhs):
                return f"({lhs}:={self._show(rhs)})"
            case Range(arg, lo, hi, lo_in, hi_in):
                op1 = "<=" if lo_in else "<"
                op2 = "<=" if hi_in else "<"
                a = self._show(arg)
                l = self._show(lo)
                h = self._show(hi)
                return f"({l} {op1} {a} {op2} {h} )"
            case Neg(a):
                return f"-{self._show(a)}"
            case Abs(a):
                return f"abs({self._show(a)})"
            case BiOp(lhs=lhs, rhs=rhs, op=op):
                return f"({self._show(lhs)} {op} {self._show(rhs)})"

            case _:
                return str(expr)

    def __str__(self) -> str:
        lines = ["Env:"]
        lines.append(" Definitions:")
        for k, v in self._defs.items():
            lines.append(f"     - '{k}': '{v}'")
        lines.append(" Values:")
        for k, v in self._values.items():
            lines.append(f"     - '{k}': '{v}'")
        lines.append(f" Epsilon = {self._eps}")

        return "\n".join(lines)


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


def _collect_defs(item: Section | Rule | Case | Expr, ctx: EvalCtx) -> None:
    match item:
        case Case(cond, test):
            _collect_defs(cond, ctx)
            _collect_defs(test, ctx)
        case OneRule(test=test):
            _collect_defs(test, ctx)
        case CondRule(cases=cases):
            for c in cases:
                _collect_defs(c, ctx)

        case GroupRule(rules=rules) | Section(rules=rules):
            for r in rules:
                _collect_defs(r, ctx)
        case OneOp(_arg):
            _collect_defs(_arg, ctx)
        case BiOp(lhs, rhs):
            _collect_defs(lhs, ctx)
            _collect_defs(rhs, ctx)
        case Range(_arg=arg, min=min, max=max):
            _collect_defs(arg, ctx)
            _collect_defs(min, ctx)
            _collect_defs(max, ctx)
        case Num() | Ref():
            pass
        case Def(label, expr):
            ctx.add_def(label, expr)


def _eval_expr(expr: Expr, ctx: EvalCtx) -> float:
    _collect_defs(expr, ctx)
    match expr:
        case Ref(l) | Def(l):
            if (r := ctx.get(l)) is None:
                raise EvalException(f"The reference {l} has no definition.")
            return r
        case Num(v):
            return v

        case Range(v, lo, hi, min_incl, max_incl):
            eps = ctx.eps()
            x = _eval_expr(v, ctx)
            low = _eval_expr(lo, ctx) - eps
            high = _eval_expr(hi, ctx) + eps

            low_ok = low <= x if min_incl else low < x
            high_ok = x <= high if max_incl else x < high
            return int(low_ok and high_ok)
        case Neg(a):
            return _eval_expr(a, ctx) * -1
        case Abs(a):
            return abs(_eval_expr(a, ctx))
        case BiOp(a, b):
            lhs = _eval_expr(a, ctx)
            rhs = _eval_expr(b, ctx)
            eps = ctx.eps()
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
        case _:
            raise EvalException(f"got unexpected type {type(expr)} for expression")


def _eval_case(case: Case, ctx: EvalCtx) -> Outcome:
    _collect_defs(case, ctx)
    c = case.cond
    t = case.test
    try:
        return (
            Passed(executed=False)
            if not bool(_eval_expr(c, ctx))
            else (
                Passed(executed=True)
                if bool(_eval_expr(t, ctx))
                else Failed(f"Case('{t!s})') failed as {ctx._show(t)}")
            )
        )

    except EvalException as e:
        return Errored(str(e))


def eval_rule(rule: Rule, ctx: EvalCtx) -> Outcome:
    _collect_defs(rule, ctx)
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
                    if bool(_eval_expr(test, ctx))
                    else Failed(f"{ctx._show(test)}")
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
                            return Failed(f"A case {c.cond!s} failed the body {ctx._show(c.test)}")
                return Passed(executed)
            case _:
                raise RuntimeError(f"the type {type(rule)} is undefined")
    except EvalException as e:
        return Errored(str(e))


def eval_section(section: Section, ctx: EvalCtx) -> list[ReadableOutcome]:
    _collect_defs(section, ctx)
    return [ReadableOutcome(eval_rule(r, ctx), r, "") for r in section.rules]
