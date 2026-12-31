import logging

import z3

from logispec.core.rules.logic import (
    Abs,
    Add,
    Div,
    Eq,
    Expr,
    Ge,
    Gt,
    Le,
    Lt,
    Mul,
    Ne,
    Neg,
    Sub,
    Value,
)

_logger = logging.getLogger(__name__)


class SolverException(Exception):
    pass


class Z3Evaluator:
    def __init__(self) -> None:
        self._solver = z3.Solver()
        self._env: dict[str, z3.ArithRef] = {}

    def _lower_value(self, value: Value | float) -> z3.ExprRef:
        match value:
            case int() | float() as v:
                return z3.IntVal(v) if isinstance(v, int) else z3.RealVal(v)
            case Value(value=Expr() as expr):
                return self._lower_expr(expr)
            case Value(value=int() | float() as num, label=str() as label):
                v = z3.Int(label) if isinstance(num, int) else z3.Real(label)
                if (pv := self._env.get(label)) is not None:
                    _logger.warning(f"The label {label} is already present as {pv} and got {v}")
                self._env[label] = v
                self._solver.add(v == num)
                return v
            case Value(value=int() | float(), label=None):
                raise SolverException(f"the value {value!s} does not have a label")
            case _:
                raise SolverException(f"the value {value!s} has unexpected parameters")

    def _lower_value_arith(self, value: Value | float) -> z3.ArithRef:
        r = self._lower_value(value)
        if not isinstance(r, z3.ArithRef):
            raise SolverException(f"The lowering can not be applied to not arith values {value}")
        return r

    def _lower_expr(self, expr: Expr) -> z3.ExprRef:
        match expr:
            case Neg(v):
                return -self._lower_value_arith(v)
            case Abs(v):
                r = self._lower_value_arith(v)
                return z3.If(r >= 0, r, -r)  # pyright: ignore

            case Gt(lhs, rhs):
                return self._lower_value_arith(lhs) > self._lower_value_arith(rhs)

            case Ge(lhs, rhs):
                return self._lower_value_arith(lhs) >= self._lower_value_arith(rhs)

            case Lt(lhs, rhs):
                return self._lower_value_arith(lhs) < self._lower_value_arith(rhs)

            case Le(lhs, rhs):
                return self._lower_value_arith(lhs) <= self._lower_value_arith(rhs)

            case Eq(lhs, rhs):
                return self._lower_value_arith(lhs) == self._lower_value_arith(rhs)  # pyright: ignore

            case Ne(lhs, rhs):
                return self._lower_value_arith(lhs) == self._lower_value_arith(rhs)  # pyright: ignore

            case Add(lhs, rhs):
                return self._lower_value_arith(lhs) + self._lower_value_arith(rhs)

            case Sub(lhs, rhs):
                return self._lower_value_arith(lhs) - self._lower_value_arith(rhs)

            case Mul(lhs, rhs):
                return self._lower_value_arith(lhs) * self._lower_value_arith(rhs)  # pyright: ignore

            case Div(lhs, rhs):
                r = self._lower_value_arith(rhs)
                self._solver.add(r != 0)
                return self._lower_value_arith(lhs) / r  
