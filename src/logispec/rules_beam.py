from itertools import pairwise

from logispec.elements import Beam
from logispec.rules import (
    Case,
    Equal,
    Greater,
    GreaterOrEq,
    GroupRule,
    LessOrEq,
    NotEqual,
    Range,
    Rule,
    Value,
    div,
    neg,
    plus,
)


def rule_cut_beam_length(beam: Beam) -> Rule:
    return Rule(
        cases=[Case(Greater(beam.cutout_count, 0), Range(beam.length, 170, 720))],
        default=Range(beam.length, 170, 3500),
    )


def rule_cut_beam_cutout_count(beam: Beam) -> Rule:
    return Rule(default=Range(beam.cutout_count, 0, 12))


def rule_cut_beam_height(beam: Beam) -> Rule:
    return Rule(cases=[Case(Greater(beam.cutout_count, 0), LessOrEq(beam.height, 40))])


def rule_cut_beam_cutout_width(beam: Beam) -> Rule:
    return GroupRule(rules=[Rule(default=Equal(c.width, 45.0)) for c in beam._cutouts])


def rule_cut_beam_cutout_first_from_edge(beam: Beam) -> Rule:
    return Rule(
        cases=[
            Case(
                Greater(beam.cutout_count, 0),
                GreaterOrEq(beam.first_cutout_min_x, beam.length.map(neg()).map(div(2)).map(plus(117.5))),
            )
        ]
    )


def rule_cut_beam_cutout_last_from_edge(beam: Beam) -> Rule:
    return Rule(
        cases=[
            Case(
                Greater(beam.cutout_count, 0),
                LessOrEq(beam.last_cutout_max_x, beam.length.value / 2 - 117.5),
            )
        ]
    )


def rule_cut_beam_cutout_dist(beam: Beam) -> Rule:
    cutouts = beam._sorted_by_x_cutouts()

    rules = []

    for (li, lhs), (ri, rhs) in pairwise(enumerate(cutouts)):
        delta = abs(rhs._shape.bounds().min_x - lhs._shape.bounds().max_x)
        rules.append(Rule(default=GreaterOrEq(Value(f"beam.cutout.dist.{li}_{ri}", delta), 55.0)))

    return GroupRule(rules=rules)


def rule_cut_beam_cutout_no_dup(beam: Beam) -> Rule:
    cutouts = beam._sorted_by_x_cutouts()

    rules = []

    for (li, lhs), (ri, rhs) in pairwise(enumerate(cutouts)):
        rules.append(
            Rule(
                default=NotEqual(
                    Value(f"beam.cutout.origin.{li}", lhs._shape.origin.x),
                    Value(f"beam.cutout.origin.{ri}", rhs._shape.origin.x),
                )
            )
        )

    return GroupRule(rules=rules)
