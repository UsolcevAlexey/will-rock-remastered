"""Compare projected solid silhouettes of the two Blender scenes."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import tan, radians

folder = Path(sys.argv[-1]).resolve()


def geometry(name):
    bpy.ops.wm.open_mainfile(filepath=str(folder / (name + ".blend")), load_ui=False)
    verts, faces = [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        start = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([start+i for i in p.vertices] for p in obj.data.polygons)
    print(name, sum(len(p)-2 for p in faces), "triangles")
    return BVHTree.FromPolygons(verts, faces)


def mask(tree, loc, fov):
    origin = Vector(loc)
    front = (Vector((11, -1.8, 3))-origin).normalized()
    right = front.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(front)
    front *= 800/tan(radians(fov/2))
    offsets = [right*(x-799.5) for x in range(1600)]
    rows = [front+up*(449.5-y) for y in range(900)]
    return np.array([[tree.ray_cast(origin, row+dx)[0] is not None for dx in offsets] for row in rows])


variant = "Game" if "--game" in sys.argv else "Finish" if "--finish" in sys.argv else "Detail"
stock, detail = geometry("Stock"), geometry(variant)
for loc, fov in [((-23, 78, 20), 32), ((-62, 42, 19), 39)]:
    a, b = [mask(tree, loc, fov) for tree in (stock, detail)]
    print(loc, "mask IoU", (a & b).sum() / (a | b).sum(), "pixels changed", (a ^ b).sum())
