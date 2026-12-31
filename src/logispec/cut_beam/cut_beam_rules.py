from itertools import pairwise

from logispec.core.rules.logic import (
    Case,
    CondRule,
    GroupRule,
    OneRule,
    Rule,
    Section,
    Value,
)
from logispec.cut_beam.cut_beam_elements import Beam


def rule_cut_beam_length(beam: Beam) -> Rule:
    return CondRule(
        "rule_cut_beam_length",
        cases=[
            Case(beam.cutout_count.ne(0), beam.length.in_range(170, 720)),
            Case(beam.cutout_count.eq(0), beam.length.in_range(170, 3500)),
        ],
    )


def rule_cut_beam_cutout_count(beam: Beam) -> Rule:
    return OneRule("rule_cut_beam_cutout_count", beam.cutout_count.in_range(0, 12))


def rule_cut_beam_height(beam: Beam) -> Rule:
    return CondRule("rule_cut_beam_height", cases=[Case(beam.cutout_count > 0, beam.height <= 40)])


def rule_cut_beam_cutout_width(beam: Beam) -> Rule:
    return GroupRule(
        "rule_cut_beam_cutout_width",
        rules=[
            OneRule(name=f"rule_cut_beam_cutout_width.{i}", test=c.width_with_index(i).eq(45.0))
            for i, c in enumerate(beam._cutouts)
        ],
    )


def rule_cut_beam_cutout_first_from_edge(beam: Beam) -> Rule:
    return CondRule(
        "rule_cut_beam_cutout_first_from_edge",
        cases=[
            Case(
                beam.cutout_count > 0,
                beam.first_cutout_min_x >= -beam.length / 2 + 117.5,
            )
        ],
    )


def rule_cut_beam_cutout_last_from_edge(beam: Beam) -> Rule:
    return CondRule(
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
        prev_max = Value.new(lhs._shape.bounds().max_x, f"beam.cutout.{li}.max_x")
        next_min = Value.new(rhs._shape.bounds().min_x, f"beam.cutout.{ri}.min_x")
        rules.append(
            OneRule(name=f"rule_cut_beam_cutout_dist.{li}_{ri}", test=next_min - prev_max >= 55.0)
        )

    return GroupRule("rule_cut_beam_cutout_dist", rules=rules)


def rule_cut_beam_cutout_no_dup(beam: Beam) -> Rule:
    cutouts = beam._sorted_by_x_cutouts()

    rules = []

    for (li, lhs), (ri, rhs) in pairwise(enumerate(cutouts)):
        orig_li = Value.new(lhs._shape.origin.x, f"beam.cutout.{li}.origin")
        orig_ri = Value.new(rhs._shape.origin.x, f"beam.cutout.{ri}.origin")
        rules.append(
            OneRule(name=f"rule_cut_beam_cutout_no_dup.{li}_{ri}", test=orig_li.ne(orig_ri))
        )

    return GroupRule("rule_cut_beam_cutout_no_dup", rules=rules)


def cut_beam_section(beam: Beam) -> Section:
    return Section(
        name="section_cut_beam",
        dsc="The rules to describe cut beam operation",
        rules=[
            r(beam)
            for r in [
                rule_cut_beam_length,
                rule_cut_beam_cutout_count,
                rule_cut_beam_height,
                rule_cut_beam_cutout_width,
                rule_cut_beam_cutout_first_from_edge,
                rule_cut_beam_cutout_last_from_edge,
                rule_cut_beam_cutout_dist,
                rule_cut_beam_cutout_no_dup,
            ]
        ],
    )
