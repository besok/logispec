import logging

from logispec.core.geometry import OBB, Vec3
from logispec.core.rules.eval import EvalCtx, eval_section
from logispec.core.rules.solver import Verifier
from logispec.cut_beam.cut_beam_elements import Beam, BeamReal, BeamSymbolic, Cutout, CutoutReal
from logispec.cut_beam.cut_beam_rules import cut_beam_section
from logispec.vis import visualize

logger = logging.getLogger(__name__)


def test_vis_beam():
    cutouts = []
    for i in range(4):
        cutouts.append(
            CutoutReal(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = BeamReal(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)

    visualize([beam])


def test_rule_printed():
    cutouts = []
    for i in range(4):
        cutouts.append(
            CutoutReal(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = BeamReal(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)

    rules = cut_beam_section(beam)
    print(f"{rules}")
    assert False

def test_rule_symbolic_printed():
 
    beam = BeamSymbolic()

    rules = cut_beam_section(beam)
    print(f"{rules}")
    assert False

def test_rule_evaluated():
    cutouts = []
    for i in range(4):
        cutouts.append(
            CutoutReal(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = BeamReal(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)
    ctx = EvalCtx()
    for o in eval_section(cut_beam_section(beam), ctx):
        print(f"{o!s}")
        print()

    print(f"{ctx}")
    
    assert False

def test_rule_symbolic_evaluated_failed():
 
    beam = BeamSymbolic()
    ctx = EvalCtx()
    for o in eval_section(cut_beam_section(beam), ctx):
        print(f"{o!s}")
        print()

    print(f"{ctx}")
    
    assert False

def test_section_real_lowered():
    cutouts = []
    for i in range(4):
        cutouts.append(
            CutoutReal(OBB.aabb(origin=Vec3(x=i * 20, y=0, z=0), x_dim=10.0, y_dim=10.0, z_dim=10.0))
        )

    beam = BeamReal(OBB.aabb(origin=Vec3(100, 100, 100), x_dim=200, y_dim=30, z_dim=30), cutouts)
    
    v = Verifier()
    v.add(cut_beam_section(beam))
     
    print(f"{v.describe()}")
    
    assert False

def test_section_symbolic_lowered():
  
    beam = BeamSymbolic()
    
    v = Verifier()
    v.add(cut_beam_section(beam))
     
    print(f"{v.describe()}")
    
    assert False