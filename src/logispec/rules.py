from dataclasses import dataclass
from itertools import pairwise

from logispec.elements import Beam


@dataclass
class Param:
    value: float
    label: str


@dataclass
class Range:
    min: float
    max: float

    def eval(self, param: Param) -> bool:
        v = param.value
        return self.min <= v <= self.max


@dataclass
class SingleVal:
    v: float

    def eq(self, param: Param) -> bool:
        vv = param.value
        return vv == self.v

    def less(self, param: Param) -> bool:
        return param.value > self.v

    def greater(self, param: Param) -> bool:
        return param.value < self.v


@dataclass
class Branch:
    param: Param
    range: Range

    def eval(self) -> bool:
        return self.range.eval(self.param)


@dataclass
class OrOneCondition:
    param: Param
    cond: SingleVal | Range

    def eval(self, when: Branch, otherwise: Branch) -> bool:
        return when.eval() if self.cond.eq(self.param) else otherwise.eval()


def rule_cut_beam_length(beam: Beam) -> bool:
    return OrOneCondition(Param(beam.cutouts_len, "beam.Cutout.Cutouts_Len"), SingleVal(0)).eval(
        Branch(Param(beam.length, "beam.Length"), Range(170, 3500)),
        Branch(Param(beam.length, "beam.Length"), Range(170, 720)),
    )


def rule_dist_between_cutouts(beam: Beam) -> bool:
    cutouts = sorted(beam._cutouts, key=lambda c: c._shape.origin.x)

    for prev, curr in pairwise(cutouts):
        dist = curr._shape.bounds().min_x - prev._shape.bounds().max_x
        if SingleVal(45).greater(Param(dist, "beam.Cutout.Dist")):
            return False
    return True


def rule_max_cutout_length(beam: Beam) -> bool:
    return Range(0, 12).eval(Param(beam.cutouts_len, "beam.Cutout.Cutouts_Len"))


def rule_cutout_length(beam: Beam) -> bool:
    for c in beam._cutouts:
        if not SingleVal(45).eq(Param(c.length, "beam.Cutout.Length")):
            return False
    return True


def rule_cutout_from_edge(beam: Beam) -> bool | None:
    if beam.cutouts_len == 0:
        return None

    left_cutout = min(beam._cutouts, key=lambda c: c._shape.origin.x)
    right_cutout = max(beam._cutouts, key=lambda c: c._shape.origin.x)

    left_cond = SingleVal(117.5).less(
        Param(left_cutout._shape.bounds().min_x, "beam.Cutout.Edge")
    )
    right_cond = SingleVal(beam.length - 117.5).greater(
        Param(right_cutout._shape.bounds().max_x, "beam.Cutout.Edge")
    )
    return left_cond and right_cond
