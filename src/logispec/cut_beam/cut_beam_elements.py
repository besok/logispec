from dataclasses import dataclass, field

from logispec.core import Element
from logispec.core.geometry import OBB
from logispec.core.rules.logic import Expr, let


@dataclass
class Cutout(Element[OBB]):
    def width_with_index(self, i: int | None = None) -> Expr:
        idx = "" if i is None else f"{i}."
        return let(f"beam.cutout.{idx}width", self._shape.y_dim)

    @property
    def width(self) -> Expr:
        return let("beam.cutout.width", self._shape.y_dim)


@dataclass
class Beam(Element[OBB]):
    _cutouts: list[Cutout] = field(default_factory=list)

    @property
    def length(self) -> Expr:
        return let("beam.length", self._shape.x_dim)

    @property
    def height(self) -> Expr:
        return let("beam.height", self._shape.z_dim)

    @property
    def cutout_count(self) -> Expr:
        return let("beam.cutout.count", len(self._cutouts))

    def _sorted_by_x_cutouts(self) -> list[Cutout]:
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
