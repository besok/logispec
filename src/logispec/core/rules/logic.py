import logging
from collections.abc import Sequence
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Expr:
    lhs: "Value | float"

    def ids(self) -> set[str]:
        if isinstance(self.lhs, Value):
            return self.lhs.labels
        return set()


@dataclass
class Neg(Expr):
    def __str__(self) -> str:
        return f"-{self.lhs}"


@dataclass
class Abs(Expr):
    def __str__(self) -> str:
        return f"abs({self.lhs})"


@dataclass
class BiOp(Expr):
    rhs: "Value | float"
    op = "#"

    def ids(self) -> set[str]:
        ids = set()
        if isinstance(self.lhs, Value):
            ids.update(self.lhs.labels)
        if isinstance(self.rhs, Value):
            ids.update(self.rhs.labels)

        return ids

    def __str__(self) -> str:
        return f"({self.lhs} {self.op} {self.rhs})"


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
    min: "Value | float"
    max: "Value | float"
    min_incl: bool
    max_incl: bool

    def ids(self) -> set[str]:
        ids = set()
        if isinstance(self.lhs, Value):
            ids.update(self.lhs.labels)
        if isinstance(self.min, Value):
            ids.update(self.min.labels)
        if isinstance(self.max, Value):
            ids.update(self.max.labels)

        return ids

    def __str__(self) -> str:
        left = "<=" if self.min_incl else "<"
        right = "<=" if self.max_incl else "<"
        return f"({self.min} {left} {self.lhs} {right} {self.max})"


def _labels(lhs: "Value|float", rhs: "Value|float") -> set[str]:
    ids = set()
    if isinstance(lhs, Value):
        ids.update(lhs.labels)
    if isinstance(rhs, Value):
        ids.update(rhs.labels)

    return ids


@dataclass
class Value:
    labels: set[str]
    value: Expr | float
    _eps: float = 1e-9

    def str_eval(self, env: "Env") -> str:
        test = str(self)
        for label in self.labels:
            if (v := env._values.get(label)) is not None:
                test = test.replace(label, str(v))

        return f"{test}"

    def __str__(self) -> str:
        if isinstance(self.value, Expr):
            return str(self.value)
        return next(iter(self.labels))

    @classmethod
    def new(cls, label: str, value: float | Expr, eps: float = 1e-9):
        labels = {label}
        if isinstance(value, Expr):
            labels.update(value.ids())

        return cls(labels=labels, value=value, _eps=eps)

    def in_range(
        self,
        min: "Value | float",
        max: "Value | float",
        min_incl: bool = True,
        max_incl: bool = True,
    ):
        ids = _labels(self, min)
        if isinstance(max, Value):
            ids.update(max.labels)
        return Value(ids, Range(lhs=self, min=min, max=max, min_incl=min_incl, max_incl=max_incl))

    def __add__(self, o: "Value|float"):
        return Value(_labels(self, o), Add(self, o))

    def __radd__(self, o):
        return Value(_labels(self, o), Add(o, self))

    def __sub__(self, o):
        return Value(_labels(self, o), Sub(self, o))

    def __rsub__(self, o):
        return Value(_labels(self, o), Sub(o, self))

    def __mul__(self, o):
        return Value(_labels(self, o), Mul(self, o))

    def __rmul__(self, o):
        return Value(_labels(self, o), Mul(o, self))

    def __truediv__(self, o):
        return Value(_labels(self, o), Div(self, o))

    def __rtruediv__(self, o):
        return Value(_labels(self, o), Div(o, self))

    def __neg__(self):
        return Value(self.labels, Neg(self))

    def __abs__(self):
        return Value(self.labels, Abs(self))

    def __gt__(self, o):
        return Value(_labels(self, o), Gt(self, o))

    def __ge__(self, o):
        return Value(_labels(self, o), Ge(self, o))

    def __lt__(self, o):
        return Value(_labels(self, o), Lt(self, o))

    def __le__(self, o):
        return Value(_labels(self, o), Le(self, o))

    def eq(self, o):
        return Value(_labels(self, o), Eq(self, o))

    def ne(self, o):
        return Value(_labels(self, o), Ne(self, o))

    def __bool__(self):
        raise TypeError("no truth value; don't chain comparisons")


@dataclass(frozen=True)
class Case:
    cond: Value
    test: Value

    def __str__(self) -> str:
        return f"when {self.cond} then {self.test}"


@dataclass(frozen=True)
class Rule:
    name: str


@dataclass(frozen=True)
class OneRule(Rule):
    test: Value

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
 
