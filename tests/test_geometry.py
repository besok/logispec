from logispec.elements import Beam, Cutout
from logispec.geometry import OBB, Vec3
from logispec.vis import visualize


def test_beams():
    cutouts = []
    for i in range(4):
        cutouts.append(Cutout(OBB.aabb(origin=Vec3(x=i*20, y=0, z=0), x_dim=10.,y_dim=10., z_dim=10.)))

    beam = Beam(
        OBB.aabb(origin=Vec3(100,100,100), x_dim=200, y_dim=30,z_dim=30),
        cutouts=cutouts
    )

    visualize([beam])
        
    