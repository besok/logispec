from dataclasses import dataclass, field

import numpy as np

from logispec.geometry import OBB, Shape, origin_rot_to_tm


@dataclass
class Element[ShapeT: Shape]:
    _shape: ShapeT


@dataclass
class Cutout(Element[OBB]):
    @property
    def length(self) -> float:
        return self._shape.x_dim


@dataclass
class Beam(Element[OBB]):
    _cutouts: list[Cutout] = field(default_factory=list)

    @property
    def length(self) -> float:
        return self._shape.x_dim

    @property
    def cutouts_len(self) -> int:
        return len(self._cutouts)