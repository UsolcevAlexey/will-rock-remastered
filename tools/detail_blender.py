"""Build the separate static detail study from the local #34 Blender source."""
from math import hypot, radians, cos, pi
from pathlib import Path
import sys
import bpy
import bmesh

folder = Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(folder / "Stock.blend"), load_ui=False)
objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
assert sum(len(o.data.polygons) for o in objects) == 598
steel = objects[0].data.materials[0]
steel.name = "Steel"
grip = steel.copy()
grip.name = "Grip"


def ramp(v):
    v = min(1., max(0., v))
    return v*v*(3-2*v)


def relief(x, y):
    # Coordinates are in the local HD atlas. Heights are in scene units.
    for cx, cy in [(863, 736), (942, 986)]:
        dx, dy = x-cx, y-cy
        r = hypot(dx, dy)
        if r < 15:
            slot = ramp(2.4-abs(.9*dx+.44*dy))
            return .045*ramp((15-r)/3) + ramp((11-r)/2)*(.09-.055*slot-.028*(r/11)**2)
    r = hypot(x-943, y-863)
    if r < 20:
        return ramp((20-r)/4)*(.04+.055*ramp(2-abs(r-10)))
    # Rounded badge surround and alternating diamond facets on the panels.
    d = hypot(max(0, abs(x-878)-34), y-790)
    if d < 25:
        return ramp((25-d)/4)*(.04+.042*ramp(2-abs(d-18)))
    w = x-.305*(y-760)
    mask = ramp((w-817)/6)*ramp((941-w)/6)*ramp((y-725)/9)*ramp((998-y)/10)
    mask *= ramp((hypot((x-933)*.93, y-934)-37)/6)
    return mask*(.014+.009*cos(pi*(x/3+y/5))*cos(pi*(x/3-y/5)))


for obj in objects:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    panel = obj.name == "obj20_nospec"
    if panel:
        obj.data.materials[0] = grip
    # Cap each bevel by local feature size to avoid collapsing narrow edges.
    edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle() > radians(24)]
    for e in edges:
        e.smooth = False
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=.085 if panel else .065,
                        segments=4, profile=.5, clamp_overlap=True, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    if panel:
        # Keep tiny bevel strips light. Split the panel interiors and share
        # edge vertices so the raised details cannot open cracks at UV seams.
        large = [f for f in bm.faces if f.calc_area() > .38]
        selected = {e for f in large for e in f.edges}
        bmesh.ops.subdivide_edges(bm, edges=list(selected), cuts=32, use_grid_fill=True)
        bm.normal_update()
        uv = bm.loops.layers.uv.active
        for v in bm.verts:
            if abs(v.normal.y) < .68:
                continue
            coord = next(iter(v.link_loops))[uv].uv
            h = relief(coord.x*1024, (1-coord.y)*1024)
            v.co.y += h if v.normal.y > 0 else -h
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for edge in bm.edges:
        edge.smooth = edge.is_manifold and edge.calc_face_angle(0) < radians(46)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    assert not obj.data.validate()
    normal = obj.modifiers.new("Face weighted highlights", "WEIGHTED_NORMAL")
    normal.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=normal.name)
    print("WR", obj.name, len(obj.data.polygons), obj.data.materials[0].name)

for obj in objects:
    obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Detail.blend"))
bpy.ops.object.join()
bpy.context.object.name = "SM_Detail"
bpy.ops.export_scene.fbx(filepath=str(folder / "SM_Detail.fbx"), object_types={"MESH"},
                         axis_forward="-Y", axis_up="Z", bake_anim=False, path_mode="STRIP")
