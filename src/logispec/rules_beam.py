from itertools import pairwise

from logispec.elements import Beam
from logispec.rules import (
    Case,
    GroupRule,
    Rule,
    Value,
)


def rule_cut_beam_length(beam: Beam) -> Rule:
    return Rule(
        "rule_cut_beam_length",
        cases=[Case(beam.cutout_count > 0, beam.length.in_range(170, 720))],
        default=beam.length.in_range(170, 3500),
    )


def rule_cut_beam_cutout_count(beam: Beam) -> Rule:
    return Rule("rule_cut_beam_cutout_count", default=beam.cutout_count.in_range(0, 12))


def rule_cut_beam_height(beam: Beam) -> Rule:
    return Rule("rule_cut_beam_height", cases=[Case(beam.cutout_count > 0, beam.height <= 40)])


def rule_cut_beam_cutout_width(beam: Beam) -> Rule:
    return GroupRule(
        "rule_cut_beam_cutout_width",
        rules=[Rule(default=c.width(i).eq(45.0)) for i, c in enumerate(beam._cutouts)],
    )


def rule_cut_beam_cutout_first_from_edge(beam: Beam) -> Rule:
    return Rule(
        "rule_cut_beam_cutout_first_from_edge",
        cases=[
            Case(
                beam.cutout_count > 0,
                beam.first_cutout_min_x >= -beam.length / 2 + 117.5,
            )
        ],
    )


def rule_cut_beam_cutout_last_from_edge(beam: Beam) -> Rule:
    return Rule(
        "rule_cut_beam_cutout_last_from_edge",
        cases=[
            Case(
                beam.cutout_count > 0,
                beam.last_cutout_max_x <= beam.length / 2 - 117.5,
            )
        ],
    )


def rule_cut_beam_cutout_dist(beam: Beam) -> Rule:
    cutouts = beam._sorted_by_x_cutouts()

    rules = []

    for (li, lhs), (ri, rhs) in pairwise(enumerate(cutouts)):
        prev_max = Value.new(f"beam.cutout.max_x.{li}", lhs._shape.bounds().max_x)
        next_min = Value.new(f"beam.cutout.min_x.{ri}", rhs._shape.bounds().min_x)
        rules.append(Rule(default=next_min - prev_max >= 55.0))

    return GroupRule("rule_cut_beam_cutout_dist", rules=rules)


def rule_cut_beam_cutout_no_dup(beam: Beam) -> Rule:
    cutouts = beam._sorted_by_x_cutouts()

    rules = []

    for (li, lhs), (ri, rhs) in pairwise(enumerate(cutouts)):
        orig_li = Value.new(f"beam.cutout.origin.{li}", lhs._shape.origin.x)
        orig_ri = Value.new(f"beam.cutout.origin.{ri}", rhs._shape.origin.x)
        rules.append(Rule(default=orig_li.ne(orig_ri)))

    return GroupRule("rule_cut_beam_cutout_no_dup", rules=rules)
