from typing import cast

import numpy as np
import pyvista as pv

from logispec.core.geometry import OBB, Cone, Cylinder, Shape, origin_rot_to_tm
from logispec.cut_beam.cut_beam_elements import Beam, Cutout, Element
 

def from_shape(
    shape: Shape,
    parent_tm: np.ndarray | None = None,
) -> pv.PolyData:
    local_tm = origin_rot_to_tm(shape.origin, shape.rot)
    world_tm = local_tm if parent_tm is None else parent_tm @ local_tm

    match shape:
        case OBB(x_dim=xd, y_dim=yd, z_dim=zd):
            return cast(
                pv.PolyData,
                pv.Cube(bounds=(-xd / 2, xd / 2, -yd / 2, yd / 2, -zd / 2, zd / 2))
                .triangulate()
                .transform(world_tm, inplace=False),
            )
        case Cylinder(radius=r, height=h):
            return cast(
                pv.PolyData,
                pv.Cylinder(
                    center=(0.0, 0.0, 0.0),
                    direction=(0.0, 0.0, 1.0),
                    radius=r,
                    height=h,
                )
                .triangulate()
                .transform(world_tm, inplace=False),
            )
        case Cone(radius=r, height=h):
            return cast(
                pv.PolyData,
                pv.Cone(
                    center=(0.0, 0.0, 0.0),
                    direction=(0.0, 0.0, 1.0),
                    radius=r,
                    height=h,
                )
                .triangulate()
                .transform(world_tm, inplace=False),
            )
        case _:
            raise RuntimeError(f"unexpected shape: {type(shape).__name__}")


def from_element(element: Element, tm_parent: np.ndarray | None) -> list[pv.PolyData]:
    match element:
        case Cutout():
            return [from_shape(element._shape, tm_parent)]
        case Beam() as b:
            parent_tm = origin_rot_to_tm(b._shape.origin, b._shape.rot)
            parent_with_cutouts = [from_shape(b._shape, None)]
            for c in b._cutouts:
                parent_with_cutouts.extend(from_element(c, parent_tm))

            return parent_with_cutouts

        case _:
            raise RuntimeError(f" unexpected element {type(element).__name__}")


def visualize(elements: list[Element]) -> None:
    pl = pv.Plotter()

    for elem in elements:
        for mesh in from_element(elem, None):
            pl.add_mesh(mesh)
  
    pl.show_axes()  # type: ignore[reportCallIssue]
    pl.show()
