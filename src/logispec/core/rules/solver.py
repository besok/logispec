import logging
from dataclasses import dataclass, field
from typing import Literal

import z3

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

_logger = logging.getLogger(__name__)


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


class VerifierException(Exception):
    pass


Status = Literal["unchecked", "sat", "unsat", "unknown"]


@dataclass(frozen=True)
class Constraints:
    scopes: int = 0
    symbols: dict[str, str] = field(default_factory=dict)
    assertions: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        lines = [f"Constraints(scopes={self.scopes})"]

        if self.symbols:
            lines.append("Symbols:")
            for name, sort in self.symbols.items():
                lines.append(f"  {name}: {sort}")
        else:
            lines.append("Symbols: <none>")

        if self.assertions:
            lines.append("Assertions:")
            for i, expr in enumerate(self.assertions):
                lines.append(f"  [{i}] {expr}")
        else:
            lines.append("Assertions: <none>")

        return "\n".join(lines)


class Verifier:
    def __init__(self) -> None:
        self._solver = z3.Solver()
        self._symbols: dict[str, z3.ExprRef] = {}
        self._symbols_from: dict[str, float] = {}

    def _lower_value(self, value: Value | float) -> z3.ExprRef:
        match value:
            case int() | float() as v:
                return z3.IntVal(v) if isinstance(v, int) else z3.RealVal(v)
            case Value(value=Expr() as expr):
                return self._lower_expr(expr)
            case Value(value=int() | float() as num, label=str() as label):
                v = z3.Int(label) if isinstance(num, int) else z3.Real(label)
                if self._symbols.get(label) is not None and self._symbols_from[label] != num:
                    _logger.warning(f"The label {label} is already present")

                self._symbols[label] = v
                self._symbols_from[label] = num
                self._solver.add(v == num)
                return v
            case Value(value=int() | float(), label=None):
                raise VerifierException(f"the value {value!s} does not have a label")
            case _:
                raise VerifierException(f"the value {value!s} has unexpected parameters")

    def _lower_value_arith(self, value: Value | float) -> z3.ArithRef:
        r = self._lower_value(value)
        if not isinstance(r, z3.ArithRef):
            raise VerifierException(
                f"The lowering here can not be applied to not arith values {value}"
            )
        return r

    def _lower_value_bool(self, value: Value | float) -> z3.BoolRef:
        r = self._lower_value(value)
        if not isinstance(r, z3.BoolRef):
            raise VerifierException(
                f"The lowering here can not be applied to not bool values {value}"
            )
        return r

    def _lower_expr(self, expr: Expr) -> z3.ExprRef:
        lhs = self._lower_value_arith(expr.lhs)
        match expr:
            case Neg():
                return -lhs
            case Abs():
                return z3.If(lhs >= 0, lhs, -lhs)  # pyright: ignore
            case Range(min=lo, max=hi, min_incl=lo_incl, max_incl=hi_incl):
                lo_r = self._lower_value_arith(lo)
                hi_r = self._lower_value_arith(hi)

                low: z3.ArithRef = lo_r - z3.RealVal(_max_eps(expr.lhs, lo))  # pyright: ignore
                high: z3.ArithRef = hi_r + z3.RealVal(_max_eps(expr.lhs, hi))  # pyright: ignore

                low_ok = low <= lhs if lo_incl else low < lhs
                high_ok = lhs <= high if hi_incl else lhs < high

                return z3.And(low_ok, high_ok)  # pyright: ignore

            case BiOp(lhs_v, rhs_v):
                rhs = self._lower_value_arith(rhs_v)
                eps = z3.RealVal(_max_eps(lhs_v, rhs_v))
                match expr:
                    case Gt():
                        return lhs > rhs - eps

                    case Ge():
                        return lhs >= rhs - eps

                    case Lt():
                        return lhs < rhs + eps

                    case Le():
                        return lhs <= rhs + eps

                    case Eq():
                        return z3.Abs(lhs - rhs) <= eps  # pyright: ignore

                    case Ne():
                        return z3.Abs(lhs - rhs) > eps  # pyright: ignore

                    case Add():
                        return lhs + rhs

                    case Sub():
                        return lhs - rhs

                    case Mul():
                        return lhs * rhs  # pyright: ignore

                    case Div():
                        self._solver.add(rhs != 0)
                        return lhs / rhs

                    case op:
                        raise VerifierException(f" the Operation {op} is not recognized")

            case op:
                raise VerifierException(f" the Operation {op} is not recognized")

    def _lower_case(self, case: Case) -> z3.ExprRef:

        clause: z3.ExprRef = z3.If(
            self._lower_value_bool(case.cond),
            self._lower_value_bool(case.test),
            z3.BoolVal(True),
        )  # pyright: ignore
        self._solver.add(clause)

        return clause

    def _lower_rule(self, rule: Rule) -> z3.ExprRef:
        match rule:
            case OneRule(name=name, test=test):
                clause = self._lower_value_bool(test)
                self._solver.add(clause)
                self._symbols[name] = clause
                return clause
            case CondRule(name=name, cases=cases):
                clauses = [self._lower_case(c) for c in cases]
                clause: z3.ExprRef = z3.And(*clauses) if clauses else z3.BoolVal(True)  # pyright: ignore
                self._symbols[name] = clause
                return clause

            case GroupRule(name=name, rules=rules):
                rules = [self._lower_rule(r) for r in rules]
                clause: z3.ExprRef = z3.And(*rules) if rules else z3.BoolVal(True)  # pyright: ignore
                self._symbols[name] = clause
                return clause
            case r:
                raise VerifierException(f"{r} is not supported")

    def _lower_section(self, section: Section) -> z3.ExprRef:
        clauses = [self._lower_rule(rule) for rule in section.rules]
        combined: z3.ExprRef = z3.And(*clauses) if clauses else z3.BoolVal(True)  # pyright: ignore
        self._symbols[section.name] = combined
        return combined  # pyright: ignore

    def add(self, elem: Section | Rule | Case | Value) -> None:
        if isinstance(elem, Section):
            self._lower_section(elem)
        elif isinstance(elem, Rule):
            self._lower_rule(elem)
        elif isinstance(elem, Case):
            self._lower_case(elem)
        elif isinstance(elem, Value):
            self._lower_value(elem)
        else:
            raise VerifierException(f"{type(elem)} is unsupported")

    def describe(self) -> Constraints:

        return Constraints(
            scopes=self._solver.num_scopes(),
            symbols={
                name: f"{ref.sort()}"
                for name, ref in self._symbols.items()
                if isinstance(ref, z3.ExprRef)
            },
            assertions=[str(expr) for expr in self._solver.assertions()],
        )
