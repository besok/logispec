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
    OneRule,
    Range,
    Ref,
    Rule,
    Section,
    Sub,
)

_logger = logging.getLogger(__name__)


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
    def __init__(self, eps: float = 1e-3) -> None:
        self._solver = z3.Solver()
        self._symbols: dict[str, z3.ExprRef] = {}
        self._eps = eps

    def _lower_expr(self, expr: Expr) -> z3.ExprRef:
        match expr:
            case Num(v):
                return z3.IntVal(v) if isinstance(v, int) else z3.RealVal(v)
            case Ref(label, kind):
                v = z3.Int(label) if kind == int else z3.Real(label)
                self._symbols[label] = z3.Int(label) if kind == int else z3.Real(label)
                return v
            case Def(label, value):
                val = self._lower_expr(value)
                if z3.is_int(val):
                    ref = z3.Int(label)
                elif z3.is_real(val):
                    ref = z3.Real(label)
                else:
                    ref = z3.Bool(label)
                self._symbols[label] = ref
                self._solver.add(ref == val)
                return ref
            case Neg(a):
                return -self._lower_expr_arith(a)
            case Abs(a):
                arg = self._lower_expr(a)
                return z3.If(arg >= 0, arg, -arg)  # pyright: ignore
            case Range(_arg=arg, min=lo, max=hi, min_incl=lo_incl, max_incl=hi_incl):
                arg = self._lower_expr_arith(arg)
                lo_r = self._lower_expr_arith(lo)
                hi_r = self._lower_expr_arith(hi)
                eps = z3.RealVal(self._eps)
                low: z3.ArithRef = lo_r - eps  # pyright: ignore
                high: z3.ArithRef = hi_r + eps  # pyright: ignore

                low_ok = low <= arg if lo_incl else low < arg
                high_ok = arg <= high if hi_incl else arg < high

                return z3.And(low_ok, high_ok)  # pyright: ignore
            case BiOp(lhs_v, rhs_v):
                lhs = self._lower_expr_arith(lhs_v)
                rhs = self._lower_expr_arith(rhs_v)
                eps = z3.RealVal(self._eps)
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

            case _:
                raise VerifierException(f"the expr {expr!s} has unexpected parameters")

    def _lower_expr_arith(self, expr: Expr) -> z3.ArithRef:
        r = self._lower_expr(expr)
        if not isinstance(r, z3.ArithRef):
            raise VerifierException(
                f"The lowering here can not be applied to not arith values {expr}"
            )
        return r

    def _lower_expr_bool(self, expr: Expr) -> z3.BoolRef:
        r = self._lower_expr(expr)
        if not isinstance(r, z3.BoolRef):
            raise VerifierException(
                f"The lowering here can not be applied to not bool values {expr}"
            )
        return r

    def _lower_case(self, case: Case) -> z3.ExprRef:

        clause: z3.ExprRef = z3.If(
            self._lower_expr_bool(case.cond),
            self._lower_expr_bool(case.test),
            z3.BoolVal(True),
        )  # pyright: ignore
        self._solver.add(clause)

        return clause

    def _lower_rule(self, rule: Rule) -> z3.ExprRef:
        match rule:
            case OneRule(name=name, test=test):
                clause = self._lower_expr_bool(test)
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

    def add(self, elem: Section | Rule | Case | Expr) -> None:
        if isinstance(elem, Section):
            self._lower_section(elem)
        elif isinstance(elem, Rule):
            self._lower_rule(elem)
        elif isinstance(elem, Case):
            self._lower_case(elem)
        elif isinstance(elem, Expr):
            self._lower_expr(elem)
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
