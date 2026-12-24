from dataclasses import dataclass, field

from logispec.geometry import OBB, Shape
from logispec.rules import Value


@dataclass
class Element[ShapeT: Shape]:
    _shape: ShapeT


@dataclass
class Cutout(Element[OBB]):
    @property
    def length(self) -> Value:
        return Value(*("beam.cutout.length", self._shape.x_dim))

    @property
    def width(self) -> Value:
        return Value(*("beam.cutout.width", self._shape.y_dim))


@dataclass
class Beam(Element[OBB]):
    _cutouts: list[Cutout] = field(default_factory=list)

    @property
    def length(self) -> Value:
        return Value(*("beam.length", self._shape.x_dim))

    @property
    def height(self) -> Value:
        return Value(*("beam.height", self._shape.z_dim))

    @property
    def cutout_count(self) -> Value:
        return Value(*("beam.cutout.count", len(self._cutouts)))

    def _sorted_by_x_cutouts(self) -> list[Cutout]:
        return sorted(self._cutouts, key=lambda c: c._shape.origin.x)

    @property
    def first_cutout_min_x(self) -> Value:
        if self.cutout_count == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[0]

        return Value(*("beam.cutout.first.min_x", c._shape.bounds().min_x))
    @property
    def last_cutout_max_x(self) -> Value:
        if self.cutout_count == 0:
            raise RuntimeError("no cutouts present")

        c = self._sorted_by_x_cutouts()[-1]

        return Value(*("beam.cutout.last.max_x", c._shape.bounds().max_x))

    