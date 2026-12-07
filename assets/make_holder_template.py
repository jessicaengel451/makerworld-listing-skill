"""Gridfinity 1.5x1.5 holder for the Rinvoq square bottle.

Same format as the 1x1 "Gridfinity Prescription Bottle Holder": solid block,
single pocket, stacking lip on top. Half-pitch (21 mm) feet so a 1.5-unit bin
drops into a standard 42 mm baseplate.

Run:  python make_holders.py     (needs: manifold3d numpy trimesh)
"""
import math
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold

# ---- shared format -------------------------------------------------------
PITCH = 42.0
UNITS = 1.5
OUTER = UNITS * PITCH - 0.5      # 62.5 mm outside
TOTAL_H = 30.1                   # matches the existing printed holders
BASE_H = 4.75                    # gridfinity foot height
LIP_H = 3.75                     # stacking lip (0.7 + 1.8 + 1.25), as in the 1x1 STL
SHELF_Z = TOTAL_H - LIP_H        # top of the solid block / mouth of the pocket
FLOOR_Z = 6.0                    # pocket floor (1.25 mm of solid above the feet)
CORNER_R = 3.75
CLEARANCE = 0.0                  # pocket sizes below are final (already rounded up)
MOUTH_CHAMFER = 0.8
SEG = 128

HOLDERS = {
    # name: (shape, pocket size in mm)
    # Rinvoq bottle: square, measured 47.4 x 47.2 mm. Pocket rounded up to 49.
    "rinvoq-square-49": ("square", 49.0),
}
SQUARE_POCKET_R = 5.0            # corner radius of the square pocket


def rrect(size, r):
    """Rounded square cross-section, centred."""
    r = max(r, 0.01)
    core = CrossSection.square([size - 2 * r, size - 2 * r], center=True)
    return core.offset(r, JoinType.Round, circular_segments=SEG)


def loft(sections):
    """Convex stack: sections = [(z, CrossSection), ...] -> hull of consecutive pairs."""
    parts = []
    for (z0, a), (z1, b) in zip(sections, sections[1:]):
        pts = [[x, y, z0] for poly in a.to_polygons() for x, y in poly]
        pts += [[x, y, z1] for poly in b.to_polygons() for x, y in poly]
        parts.append(Manifold.hull_points(np.array(pts, dtype=np.float64)))
    out = parts[0]
    for p in parts[1:]:
        out += p
    return out


def foot(size):
    """One gridfinity foot (z 0..4.75), top face `size` wide."""
    return loft([
        (0.0, rrect(size - 5.9, 0.8)),
        (0.8, rrect(size - 4.3, 1.6)),
        (2.6, rrect(size - 4.3, 1.6)),
        (BASE_H, rrect(size, CORNER_R)),
    ])


def body():
    half = PITCH / 2
    n = round(UNITS * 2)
    f = foot(half - 0.5)
    feet = Manifold()
    for i in range(n):
        for j in range(n):
            feet += f.translate([(i - (n - 1) / 2) * half, (j - (n - 1) / 2) * half, 0])
    block = loft([(BASE_H, rrect(OUTER, CORNER_R)), (TOTAL_H, rrect(OUTER, CORNER_R))])
    # stacking-lip recess: narrow at the shelf, opening out towards the top
    recess = loft([
        (SHELF_Z, rrect(OUTER - 5.2, CORNER_R - 2.6)),
        (SHELF_Z + 0.7, rrect(OUTER - 3.8, CORNER_R - 1.9)),
        (SHELF_Z + 2.5, rrect(OUTER - 3.8, CORNER_R - 1.9)),
        (TOTAL_H, rrect(OUTER - 1.3, CORNER_R - 0.65)),
        (TOTAL_H + 1, rrect(OUTER - 1.3, CORNER_R - 0.65)),
    ])
    return feet + block - recess


def pocket(shape, measured):
    size = measured + CLEARANCE
    if shape == "round":
        sec = lambda grow: CrossSection.circle(size / 2 + grow, SEG * 2)
    else:
        sec = lambda grow: rrect(size + 2 * grow, SQUARE_POCKET_R + grow)
    return loft([
        (FLOOR_Z, sec(0)),
        (SHELF_Z - MOUTH_CHAMFER, sec(0)),
        (SHELF_Z, sec(MOUTH_CHAMFER)),
        (SHELF_Z + 0.01, sec(MOUTH_CHAMFER)),
    ])


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for name, (shape, measured) in HOLDERS.items():
        m = body() - pocket(shape, measured)
        mesh = m.to_mesh()
        tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
        path = os.path.join(here, f"{name}-holder-1.5x1.5.stl")
        tm.export(path)
        ext = tm.bounds[1] - tm.bounds[0]
        print(f"{name}: {ext.round(2)} mm, watertight={tm.is_watertight}, "
              f"volume={tm.volume / 1000:.1f} cm3 -> {os.path.basename(path)}")


if __name__ == "__main__":
    main()
