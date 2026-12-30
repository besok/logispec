from dataclasses import dataclass, field

from logispec.core import Element
from logispec.core.geometry import OBB
from logispec.core.rules.logic import Value


@dataclass
class Cutout(Element[OBB]):
    def width_with_index(self, i: int | None = None) -> Value:
        idx = "" if i is None else f"{i}."
        return Value.new(self._shape.y_dim, f"beam.cutout.{idx}width")

    @property
    def width(self) -> Value:
        return Value.new(self._shape.y_dim, "beam.cutout.width")


@dataclass
class Beam(Element[OBB]):
    _cutouts: list[Cutout] = field(default_factory=list)

    @property
    def length(self) -> Value:
        return Value.new(self._shape.x_dim, "beam.length")

    @property
    def height(self) -> Value:
        return Value.new(self._shape.z_dim, "beam.height")

    @property
    def cutout_count(self) -> Value:
        return Value.new(len(self._cutouts), "beam.cutout.count")

    def _sorted_by_x_cutouts(self) -> list[Cutout]:
        return sorted(self._cutouts, key=lambda c: c._shape.origin.x)

    @property
    def first_cutout_min_x(self) -> Value:
        if len(self._cutouts) == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[0]

        return Value.new(c._shape.bounds().min_x, "beam.cutout.0.min_x")

    @property
    def last_cutout_max_x(self) -> Value:
        if len(self._cutouts) == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[-1]

        return Value.new(c._shape.bounds().max_x, f"beam.cutout.{len(self._cutouts) - 1}.max_x")
