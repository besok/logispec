from logispec.elements import Beam, Cutout
from logispec.geometry import OBB, Vec3
from logispec.rules_beam import (
    rule_cut_beam_cutout_count,
    rule_cut_beam_cutout_dist,
    rule_cut_beam_cutout_first_from_edge,
    rule_cut_beam_cutout_last_from_edge,
    rule_cut_beam_cutout_no_dup,
    rule_cut_beam_cutout_width,
    rule_cut_beam_height,
    rule_cut_beam_length,
)
from logispec.vis import visualize


def test_beams():
    cutouts = []
    for i in range(4):
        cutouts.append(Cutout(OBB.aabb(origin=Vec3(x=i*20, y=0, z=0), x_dim=10.,y_dim=10., z_dim=10.)))

    beam = Beam(
        OBB.aabb(origin=Vec3(100,100,100), x_dim=200, y_dim=30,z_dim=30),
        cutouts
    )

    visualize([beam])
        


def test_rule_printed():
    cutouts = []
    for i in range(4):
        cutouts.append(Cutout(OBB.aabb(origin=Vec3(x=i*20, y=0, z=0), x_dim=10.,y_dim=10., z_dim=10.)))

    beam = Beam(
        OBB.aabb(origin=Vec3(100,100,100), x_dim=200, y_dim=30,z_dim=30),
        cutouts
    )

    for r in [
        rule_cut_beam_length,
        rule_cut_beam_cutout_count,
        rule_cut_beam_height,
        rule_cut_beam_cutout_width,
        rule_cut_beam_cutout_first_from_edge,
        rule_cut_beam_cutout_last_from_edge,
        rule_cut_beam_cutout_dist,
        rule_cut_beam_cutout_no_dup,
        
    ]:
        print(f"{r(beam)}")
    assert False