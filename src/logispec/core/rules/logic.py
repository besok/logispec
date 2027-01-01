import logging
from collections.abc import Sequence
from dataclasses import dataclass, field

from logispec.core.rules import Env

logger = logging.getLogger(__name__)


@dataclass
class Expr:
    pass


@dataclass
class OneOp(Expr):
    _arg: Expr


@dataclass
class Neg(OneOp):
    def __str__(self) -> str:
        return f"-{self._arg}"


@dataclass
class Abs(OneOp):
    def __str__(self) -> str:
        return f"abs({self._arg})"


@dataclass
class BiOp(Expr):
    lhs: Expr
    rhs: Expr
    op = "#"

    def __str__(self) -> str:
        return f"({self.lhs} {self.op} {self.rhs})"

class Assign(BiOp):
    op = ":="

class Gt(BiOp):
    op = ">"


class Ge(BiOp):
    op = ">="


class Lt(BiOp):
    op = "<"


class Le(BiOp):
    op = "<="


class Eq(BiOp):
    op = "=="


class Ne(BiOp):
    op = "!="


class Add(BiOp):
    op = "+"


class Sub(BiOp):
    op = "-"


class Mul(BiOp):
    op = "*"


class Div(BiOp):
    op = "/"


@dataclass
class Range(Expr):
    min: "Variable | float"
    max: "Variable | float"
    min_incl: bool
    max_incl: bool

    def __str__(self) -> str:
        left = "<=" if self.min_incl else "<"
        right = "<=" if self.max_incl else "<"
        return f"({self.min} {left} {self.lhs} {right} {self.max})"


def _labels(lhs: "Variable|float", rhs: "Variable|float") -> set[str]:
    ids = set()
    if isinstance(lhs, Variable):
        ids.add(lhs.label)
    if isinstance(rhs, Variable):
        ids.add(rhs.label)

    return ids


@dataclass
class Variable(Expr):
    def str_eval(self, env: Env) -> str:
        test = str(self)
        if self.label is not None and (v := env._values.get(self.label)) is not None:
            test = test.replace(self.label, str(v))

        return f"{test}"

    def __str__(self) -> str:
        return self.label or f"{self.value!s}"

    @classmethod
    def new(cls, value: float | Expr, label: str | None = None, eps: float = 1e-9):
        return cls(label=label, value=value, _eps=eps)

    def in_range(
        self,
        min: "Variable | float",
        max: "Variable | float",
        min_incl: bool = True,
        max_incl: bool = True,
    ):

        return Variable.new(Range(lhs=self, min=min, max=max, min_incl=min_incl, max_incl=max_incl))

    def __add__(self, o: "Variable|float"):
        return Variable.new(Add(self, o))

    def __radd__(self, o):
        return Variable.new(Add(o, self))

    def __sub__(self, o):
        return Variable.new(Sub(self, o))

    def __rsub__(self, o):
        return Variable.new(Sub(o, self))

    def __mul__(self, o):
        return Variable.new(Mul(self, o))

    def __rmul__(self, o):
        return Variable.new(Mul(o, self))

    def __truediv__(self, o):
        return Variable.new(Div(self, o))

    def __rtruediv__(self, o):
        return Variable.new(Div(o, self))

    def __neg__(self):
        return Variable.new(Neg(self))

    def __abs__(self):
        return Variable.new(Abs(self))

    def __gt__(self, o):
        return Variable.new(Gt(self, o))

    def __ge__(self, o):
        return Variable.new(Ge(self, o))

    def __lt__(self, o):
        return Variable.new(Lt(self, o))

    def __le__(self, o):
        return Variable.new(Le(self, o))

    def eq(self, o):
        return Variable.new(Eq(self, o))

    def ne(self, o):
        return Variable.new(Ne(self, o))

    def __bool__(self):
        raise TypeError("no truth value; don't chain comparisons")


class Ref(Variable):
    label: str


class Num(Variable):
    value: float


@dataclass(frozen=True)
class Case:
    cond: Variable
    test: Variable

    def __str__(self) -> str:
        return f"when {self.cond} then {self.test}"


@dataclass(frozen=True)
class Rule:
    name: str


@dataclass(frozen=True)
class OneRule(Rule):
    test: Variable

    def __str__(self) -> str:
        lines = []
        if self.name:
            lines.append(f"{self.name}")
            lines.append(f"   {self.test}")
        return "\n".join(lines)


@dataclass(frozen=True)
class CondRule(Rule):
    cases: list[Case]

    def __str__(self) -> str:
        lines = []
        lines.append(f"{self.name}")
        for c in self.cases:
            lines.append(f"   {c}")
        return "\n".join(lines)


@dataclass(frozen=True)
class GroupRule(Rule):
    rules: Sequence[Rule]

    def __str__(self) -> str:
        lines = []
        lines.append(f"{self.name}")
        for r in self.rules:
            lines.append(f"  {r!s}")
        return "\n".join(lines)


@dataclass(frozen=True)
class Section:
    name: str
    dsc: str | None = None
    rules: list[Rule] = field(default_factory=list)

    def __str__(self) -> str:
        lines = []
        lines.append(f"{self.name}:")
        if self.dsc:
            lines.append(self.dsc)

        for r in self.rules:
            lines.append(f"- {r!s}")
        return "\n".join(lines)
