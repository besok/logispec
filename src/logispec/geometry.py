import math
from dataclasses import dataclass

import numpy as np

@dataclass(frozen=True)
class Bounds:
    min_x:float
    min_y:float
    min_z:float

    max_x:float
    max_y:float
    max_z:float


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class RotEuler:
    rx_rad: float
    ry_rad: float
    rz_rad: float


@dataclass(frozen=True)
class Shape:
    origin: Vec3
    rot: RotEuler


@dataclass(frozen=True)
class OBB(Shape):
    x_dim: float
    y_dim: float
    z_dim: float

    @staticmethod
    def aabb(origin: Vec3, x_dim: float, y_dim: float, z_dim: float) -> "OBB":
        return OBB(
            origin=origin,
            x_dim=x_dim,
            y_dim=y_dim,
            z_dim=z_dim,
            rot=RotEuler(rx_rad=0, ry_rad=0, rz_rad=0),
        )

    def bounds_in(self, tm: np.ndarray) -> Bounds:
        b = self.bounds()
        corners = np.array(
                [
                    [x, y, z, 1.0]
                    for x in (b.min_x, b.max_x)
                    for y in (b.min_y, b.max_y)
                    for z in (b.min_z, b.max_z)
                ],
                dtype=np.float64,
            )
        transformed = (tm @ corners.T)[:3]
    
        mins = transformed.min(axis=1)
        maxs = transformed.max(axis=1)
        return Bounds(
            min_x=float(mins[0]),
            min_y=float(mins[1]),
            min_z=float(mins[2]),
            max_x=float(maxs[0]),
            max_y=float(maxs[1]),
            max_z=float(maxs[2]),
        )

        
    def bounds(self) -> Bounds:
        x1 = self.origin.x - self.x_dim/2
        x2 = self.origin.x + self.x_dim/2
        y1 = self.origin.y - self.y_dim/2
        y2 = self.origin.y + self.y_dim/2
        z1 = self.origin.z - self.z_dim/2
        z2 = self.origin.z + self.z_dim/2
        

        return Bounds(
            min_x = min(x1,x2),
            max_x = max(x1,x2),
            min_y = min(y1,y2),
            max_y = max(y1,y2),
            min_z = min(z1,z2),
            max_z = max(z1,z2),
        )


@dataclass(frozen=True)
class Cylinder(Shape):
    radius: float
    height: float


@dataclass(frozen=True)
class Cone(Shape):
    radius: float
    height: float


def tm_to_origin_rot(tm: list[list[float]]) -> tuple[Vec3, RotEuler]:
    if len(tm) != 4 or any(len(row) != 4 for row in tm):
        raise ValueError("Expected a 4x4 transformation matrix")

    origin = Vec3(x=float(tm[0][3]), y=float(tm[1][3]), z=float(tm[2][3]))

    r00, r01, r02 = tm[0][0], tm[0][1], tm[0][2]
    r10, r11, r12 = tm[1][0], tm[1][1], tm[1][2]
    r20, r21, r22 = tm[2][0], tm[2][1], tm[2][2]

    sx = math.sqrt(r00 * r00 + r10 * r10 + r20 * r20)
    sy = math.sqrt(r01 * r01 + r11 * r11 + r21 * r21)
    sz = math.sqrt(r02 * r02 + r12 * r12 + r22 * r22)
    if sx == 0.0 or sy == 0.0 or sz == 0.0:
        raise ValueError("Degenerate rotation matrix with zero-length basis axis")

    r00, r10, r20 = r00 / sx, r10 / sx, r20 / sx
    r01, r11, r21 = r01 / sy, r11 / sy, r21 / sy
    r02, r12, r22 = r02 / sz, r12 / sz, r22 / sz

    sy_clamp = max(-1.0, min(1.0, -r20))
    ry = math.asin(sy_clamp)

    if abs(math.cos(ry)) > 1e-6:
        rx = math.atan2(r21, r22)
        rz = math.atan2(r10, r00)
    else:
        rx = math.atan2(-r12, r11)
        rz = 0.0

    return (origin, RotEuler(rx_rad=rx, ry_rad=ry, rz_rad=rz))


def origin_rot_to_tm(origin: Vec3, rot: RotEuler) -> np.ndarray:
    cx, sx = np.cos(rot.rx_rad), np.sin(rot.rx_rad)
    cy, sy = np.cos(rot.ry_rad), np.sin(rot.ry_rad)
    cz, sz = np.cos(rot.rz_rad), np.sin(rot.rz_rad)

    rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)

    tm = np.eye(4, dtype=np.float64)
    tm[:3, :3] = rz @ ry @ rx
    tm[:3, 3] = [origin.x, origin.y, origin.z]
    return tm
