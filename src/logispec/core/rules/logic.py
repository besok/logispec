import logging
from collections.abc import Sequence
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Expr:
    def in_range(
        self,
        min: "ExprLike",
        max: "ExprLike",
        min_incl: bool = True,
        max_incl: bool = True,
    ):
        return Range(
            _arg=self,
            min=_into_expr(min),
            max=_into_expr(max),
            min_incl=min_incl,
            max_incl=max_incl,
        )

    def __add__(self, o: "ExprLike"):
        return Add(self, _into_expr(o))

    def __radd__(self, o: "ExprLike"):
        return Add(_into_expr(o), self)

    def __sub__(self, o: "ExprLike"):
        return Sub(self, _into_expr(o))

    def __rsub__(self, o: "ExprLike"):
        return Sub(_into_expr(o), self)

    def __mul__(self, o: "ExprLike"):
        return Mul(self, _into_expr(o))

    def __rmul__(self, o: "ExprLike"):
        return Mul(_into_expr(o), self)

    def __truediv__(self, o: "ExprLike"):
        return Div(self, _into_expr(o))

    def __rtruediv__(self, o: "ExprLike"):
        return Div(_into_expr(o), self)

    def __neg__(self):
        return Neg(self)

    def __abs__(self):
        return Abs(self)

    def __gt__(self, o: "ExprLike"):
        return Gt(self, _into_expr(o))

    def __ge__(self, o: "ExprLike"):
        return Ge(self, rhs=_into_expr(o))

    def __lt__(self, o: "ExprLike"):
        return Lt(self, _into_expr(o))

    def __le__(self, o: "ExprLike"):
        return Le(self, rhs=_into_expr(o))

    def eq(self, o: "ExprLike"):
        return Eq(self, _into_expr(o))

    def ne(self, o: "ExprLike"):
        return Ne(self, _into_expr(o))

    def __bool__(self):
        raise TypeError("no truth value; don't chain comparisons")


@dataclass(frozen=True)
class OneOp(Expr):
    _arg: Expr


@dataclass(frozen=True)
class Neg(OneOp):
    def __str__(self) -> str:
        return f"-{self._arg}"


@dataclass(frozen=True)
class Abs(OneOp):
    def __str__(self) -> str:
        return f"abs({self._arg})"


@dataclass(frozen=True)
class BiOp(Expr):
    lhs: Expr
    rhs: Expr
    op = "#"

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


@dataclass(frozen=True)
class Range(Expr):
    _arg: Expr
    min: Expr
    max: Expr
    min_incl: bool
    max_incl: bool

    def __str__(self) -> str:
        left = "<=" if self.min_incl else "<"
        right = "<=" if self.max_incl else "<"
        return f"({self.min} {left} {self._arg} {right} {self.max})"


RefKind = type[float] | type[int]


@dataclass(frozen=True)
class Ref(Expr):
    label: str
    kind: RefKind = float

    def __str__(self) -> str:
        return self.label if self.kind is float else f"{self.label}:{self.kind.__name__}"


@dataclass(frozen=True)
class Num(Expr):
    value: float

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class Def(Expr):
    label: str
    value: Expr

    def __str__(self) -> str:
        return f"({self.label} := {self.value})"


ExprLike = Expr | float | str | tuple[str, "ExprLike"]


def _into_expr(x: ExprLike) -> Expr:
    match x:
        case Expr():
            return x
        case int() | float() as n:
            return Num(n)
        case str() as s:
            return Ref(s)
        case (str() as label, value):
            return Def(label, _into_expr(value))
        case _:
            raise TypeError(f"cannot convert {x!r} to Expr")


def let(label: str, value: ExprLike) -> Def:
    return Def(label, _into_expr(value))


def ref(label: str, kind: RefKind = float) -> Ref:
    return Ref(label, kind)


@dataclass(frozen=True)
class Case:
    cond: Expr
    test: Expr

    def __str__(self) -> str:
        return f"when {self.cond} then {self.test}"


@dataclass(frozen=True)
class Rule:
    name: str


@dataclass(frozen=True)
class OneRule(Rule):
    test: Expr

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
    rules: list[Rule] = field(default_factory=list)

    def __str__(self) -> str:
        lines = []
        lines.append(f"{self.name}:")

        for r in self.rules:
            lines.append(f"- {r!s}")
        return "\n".join(lines)
