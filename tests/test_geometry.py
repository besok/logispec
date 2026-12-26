import logging

from logispec.core.geometry import OBB, Vec3
from logispec.core.rules import Env, eval_section
from logispec.cut_beam.cut_beam_elements import Beam, Cutout
from logispec.cut_beam.cut_beam_rules import cut_beam_rules
from logispec.vis import visualize

logger = logging.getLogger(__name__)


def test_beams():
    cutouts = []
    for i in range(4):
        cutouts.append(
            Cutout(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = Beam(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)

    visualize([beam])


def test_rule_printed():
    cutouts = []
    for i in range(4):
        cutouts.append(
            Cutout(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = Beam(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)

    rules = cut_beam_rules(beam)
    print(f"{rules}") 

def test_rule_evaluated():
    cutouts = []
    for i in range(4):
        cutouts.append(
            Cutout(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = Beam(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)
    
    for r, outcome in eval_section(cut_beam_rules(beam), Env()):
        print("########")
        print(f"{r!s}") 
        print(f"{outcome}") 


    assert False
