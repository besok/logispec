from dataclasses import dataclass

from logispec.core.geometry import Shape


@dataclass
class Element[ShapeT: Shape]:
    _shape: ShapeT