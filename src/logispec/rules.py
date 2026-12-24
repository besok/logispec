from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class Value:
    label: str
    value: float | int

    @classmethod
    def new(cls, s: str | tuple[str, float | int] = ""):
        if isinstance(s, str):
            label, _, num = s.partition(":")
            return cls(label, float(num or 0)) if "." in num else cls(label, int(num or 0))

        if isinstance(s, tuple):
            label, v = s
            return cls(label, v)

    def map(self, op: Callable[[float | int], float | int]) -> "Value":
        return Value(self.label, op(self.value))


def div(d: float) -> Callable[[float | int], float | int]:
    return lambda a: a / d

def plus(rhs: float) -> Callable[[float | int], float | int]:
    return lambda a: a + rhs

def neg() -> Callable[[float | int], float | int]:
        return lambda a: -a


@dataclass
class Eval:
    res: bool
    ctx: str = ""


class Test(ABC):
    @abstractmethod
    def ids(self) -> list[str]: ...

    @abstractmethod
    def eval(self) -> Eval: ...

    def to_z3(self) -> None:
        return None


@dataclass(frozen=True)
class Case:
    cond: Test
    test: Test


@dataclass
class Range(Test):
    val: Value
    min: float
    max: float
    eps: float = 1e-9
    min_in: bool = True
    max_in: bool = True

    def ids(self) -> list[str]:
        return [self.val.label]

    def eval(self) -> Eval:
        _, v = self.val.label, self.val.value

        min_ok = v >= self.min - self.eps if self.min_in else v > self.min + self.eps
        max_ok = v <= self.max + self.eps if self.max_in else v < self.max - self.eps

        return Eval(min_ok and max_ok)


@dataclass
class Greater(Test):
    lhs: Value
    rhs: float
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label]

    def eval(self) -> Eval:
        return Eval(self.lhs.value > self.rhs + self.eps)


@dataclass
class GreaterOrEq(Test):
    lhs: Value
    rhs: float | Value
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label] + [self.rhs.label] if isinstance(self.rhs, Value) else []

    def eval(self) -> Eval:
        rhs = self.rhs.value if isinstance(self.rhs, Value) else self.rhs
        return Eval(self.lhs.value >= rhs - self.eps)


@dataclass
class Less(Test):
    lhs: Value
    rhs: float
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label]

    def eval(self) -> Eval:
        return Eval(self.lhs.value < self.rhs - self.eps)


@dataclass
class LessOrEq(Test):
    lhs: Value
    rhs: float
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label]

    def eval(self) -> Eval:
        return Eval(self.lhs.value <= self.rhs + self.eps)


@dataclass
class Equal(Test):
    lhs: Value
    rhs: float
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label]

    def eval(self) -> Eval:
        return Eval(-self.eps <= (self.lhs.value - self.rhs) <= self.eps)


@dataclass
class NotEqual(Test):
    lhs: Value
    rhs: float | Value
    eps: float = 1e-9

    def ids(self) -> list[str]:
        return [self.lhs.label] + ([self.rhs.label] if isinstance(self.rhs, Value) else [])

    def eval(self) -> Eval:
        v = self.lhs.value
        rhs = self.rhs.value if isinstance(self.rhs, Value) else self.rhs
        if abs(v - rhs) > self.eps:
            return Eval(True)
        return Eval(False, f"{self.lhs.label}={v} == {self.rhs} (eps={self.eps})")


@dataclass(frozen=True)
class Rule:
    cases: list[Case] = field(default_factory=list)
    default: Test | None = None


@dataclass(frozen=True)
class GroupRule(Rule):
    rules: list[Rule] = field(default_factory=list)
