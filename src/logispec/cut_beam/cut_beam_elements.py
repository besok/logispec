from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field

from logispec.core import Element
from logispec.core.geometry import OBB
from logispec.core.rules.logic import Expr, let, ref


class Cutout(ABC):
    @abstractmethod
    def width_with_index(self, i: int | None = None) -> Expr: ...

    @property
    @abstractmethod
    def width(self) -> Expr: ...

    @abstractmethod
    def max_x_with_index(self, i: int | None = None) -> Expr: ...

    @abstractmethod
    def min_x_with_index(self, i: int | None = None) -> Expr: ...
    @abstractmethod
    def origin_x_with_index(self, i: int | None = None) -> Expr: ...


class Beam(ABC):
    @property
    @abstractmethod
    def cutouts(self) -> Sequence[Cutout]: ...

    @property
    @abstractmethod
    def length(self) -> Expr: ...

    @property
    @abstractmethod
    def height(self) -> Expr: ...

    @property
    @abstractmethod
    def cutout_count(self) -> Expr: ...

    @property
    @abstractmethod
    def first_cutout_min_x(self) -> Expr: ...

    @property
    @abstractmethod
    def last_cutout_max_x(self) -> Expr: ...


@dataclass
class CutoutReal(Element[OBB], Cutout):
    def width_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return let(f"beam.cutout.{idx}width", self._shape.y_dim)

    @property
    def width(self) -> Expr:
        return let("beam.cutout.width", self._shape.y_dim)

    def max_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return let(f"beam.cutout.{idx}.max_x", self._shape.bounds().max_x)

    def min_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return let(f"beam.cutout.{idx}.min_x", self._shape.bounds().min_x)

    def origin_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return let(f"beam.cutout.{idx}.origin", self._shape.origin.x)


@dataclass
class CutoutSymbolic(Cutout):
    def width_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return ref(f"beam.cutout.{idx}width")

    @property
    def width(self) -> Expr:
        return ref("beam.cutout.width")

    def max_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return ref(f"beam.cutout.{idx}max_x")

    def min_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return ref(f"beam.cutout.{idx}min_x")

    def origin_x_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return ref(f"beam.cutout.{idx}origin")


@dataclass
class BeamReal(Element[OBB], Beam):
    _cutouts: Sequence[CutoutReal] = field(default_factory=Sequence)

    @property
    def cutouts(self) -> Sequence[Cutout]:
        return self._cutouts

    @property
    def length(self) -> Expr:
        return let("beam.length", self._shape.x_dim)

    @property
    def height(self) -> Expr:
        return let("beam.height", self._shape.z_dim)

    @property
    def cutout_count(self) -> Expr:
        return let("beam.cutout.count", len(self._cutouts))

    def _sorted_by_x_cutouts(self) -> Sequence[CutoutReal]:
        return sorted(self._cutouts, key=lambda c: c._shape.origin.x)

    @property
    def first_cutout_min_x(self) -> Expr:
        if len(self._cutouts) == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[0]

        return let("beam.cutout.0.min_x", c._shape.bounds().min_x)

    @property
    def last_cutout_max_x(self) -> Expr:
        if len(self._cutouts) == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[-1]

        return let(f"beam.cutout.{len(self._cutouts) - 1}.max_x", c._shape.bounds().max_x)


@dataclass
class BeamSymbolic(Beam):
    slots: int = 1

    @property
    def cutouts(self) -> Sequence[Cutout]:
        return tuple(CutoutSymbolic() for _ in range(self.slots))

    @property
    def length(self) -> Expr:
        return ref("beam.length")

    @property
    def height(self) -> Expr:
        return ref("beam.height")

    @property
    def cutout_count(self) -> Expr:
        return ref("beam.cutout.count", int)

    @property
    def first_cutout_min_x(self) -> Expr:
        if self.slots == 0:
            raise RuntimeError("no cutouts present")

        return ref("beam.cutout.0.min_x")

    @property
    def last_cutout_max_x(self) -> Expr:
        if self.slots == 0:
            raise RuntimeError("no cutouts present")

        return ref(f"beam.cutout.{self.slots - 1}.max_x")
