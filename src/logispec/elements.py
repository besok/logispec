from dataclasses import dataclass

from logispec.geometry import OBB, Shape
 

@dataclass
class Element:
    _shape: Shape

class Cutout(Element):
    def __init__(self, one: OBB) -> None:
        self._shape = one
        
class Beam(Element):
    def __init__(self, obb: OBB, cutouts: list[Cutout] | None = None) -> None:
        self._shape = obb
        self._cutouts = cutouts if cutouts is not None else []
        
