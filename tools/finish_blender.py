"""Local hard-surface study using the two previous Blender scenes."""
from pathlib import Path
from math import radians, sin, cos, pi
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import barycentric_transform, intersect_point_tri_2d

folder = Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(folder / "Stock.blend"), load_ui=False)
scene = bpy.context.scene
panel = scene.objects["obj20_nospec"]
anchors = []
for x, y in ((863, 736), (942, 986)):
    point = Vector((x/1024, 1-y/1024))
    for f in panel.data.polygons:
        uv = [panel.data.uv_layers.active.data[i].uv.copy() for i in f.loop_indices]
        if not intersect_point_tri_2d(point, *uv):
            continue
        verts = [panel.data.vertices[i].co for i in f.vertices]
        pos = barycentric_transform(point.to_3d(), *[v.to_3d() for v in uv], *verts)
        anchors.append((pos, f.normal.copy()))
assert len(anchors) == 4, anchors
bpy.data.objects.remove(panel, do_unlink=True)
with bpy.data.libraries.load(str(folder / "Detail.blend")) as (src, dst):
    dst.objects = ["obj20_nospec"]
panel = dst.objects[0]
scene.collection.objects.link(panel)
finish = bpy.data.materials.new("Finish")
finish.use_nodes = True
tree = finish.node_tree
tex = tree.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(folder / "Finish.tga"))
tree.links.new(tex.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def weighted(obj):
    activate(obj)
    m = obj.modifiers.new("Planar highlights", "WEIGHTED_NORMAL")
    m.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=m.name)


for obj in list(scene.objects):
    if obj.type != "MESH":
        continue
    obj.data.materials.clear()
    obj.data.materials.append(finish)
    if obj == panel:
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    # Remove internal flat diagonals before rebuilding the edge loops.
    bmesh.ops.dissolve_limit(bm, angle_limit=radians(.6), delimit={"UV"},
                             verts=list(bm.verts), edges=list(bm.edges))
    bm.normal_update()
    # Cut a rolled shoulder on long rails independently of short sight edges.
    for long, width, segments in [(True, .185, 8), (False, .052, 4)]:
        edges = [e for e in bm.edges if e.is_manifold and
                 (abs((e.verts[0].co-e.verts[1].co).x) > 7) == long
                 and e.calc_face_angle(0) > radians(19 if long else 35)]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=width, segments=segments,
                            profile=.5, clamp_overlap=True, affect="EDGES")
        bm.normal_update()
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    # Recess the two dark slide panels on the original atlas coordinates.
    if obj.name == "obj15":
        layer = bm.loops.layers.uv.active
        def zone(loop):
            u, v = loop[layer].uv
            x, y = u*1024, (1-v)*1024
            if 96 < y < 160 and x < 375:
                return min(x-129-.27*(y-110), 290+.27*(y-110)-x, y-110, 158-y)
            if 514 < y < 585 and x < 545:
                return min(x-144-.26*(y-520), 375+.26*(y-520)-x, y-520, 579-y)
            return -1000
        faces = [f for f in bm.faces if abs(f.normal.y) > .96 and f.calc_area() > 3
                 and any(zone(l) > -200 for l in f.loops)]
        bmesh.ops.subdivide_edges(bm, edges=list({e for f in faces for e in f.edges}),
                                  cuts=60, use_grid_fill=True)
        bm.normal_update()
        for v in bm.verts:
            d = max((zone(l) for l in v.link_loops), default=-1)
            if d > 0 and abs(v.normal.y) > .95:
                v.co.y -= (.105 if v.normal.y > 0 else -.105)*min(1., d/8)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(0) < radians(45)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    weighted(obj)
    print("WR", obj.name, len(obj.data.polygons))


def screw(pos, axis):
    # Turn a domed cap and collar, then cut the slot through the crown.
    profile = [(.51, -.14), (.51, .025), (.49, .06), (.445, .07),
               (.424, .04), (.405, .065), (.40, .115), (.37, .15), (.29, .18), (.16, .20)]
    verts, faces = [], []
    n = 64
    for j, (r, z) in enumerate(profile):
        for i in range(n):
            a = i*2*pi/n
            verts.append((r*cos(a), r*sin(a), z))
            if j:
                k = n*j+i
                t = n*j+(i+1)%n
                faces.append((k-n, t-n, t, k))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))])
    mesh = bpy.data.meshes.new("Cap")
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new("Cap", mesh)
    scene.collection.objects.link(obj)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, .23), scale=(.052, .42, .15))
    cutter = bpy.context.object
    activate(obj)
    cut = obj.modifiers.new("Slot", "BOOLEAN")
    cut.operation = "DIFFERENCE"
    cut.object = cutter
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bevel = obj.modifiers.new("Lip", "BEVEL")
    bevel.width = .011
    bevel.segments = 3
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    weighted(obj)
    uv = mesh.uv_layers.active or mesh.uv_layers.new()
    assert len(mesh.uv_layers) == 1
    for loop in mesh.loops:
        v = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((319+v.x*24)/1024, 1-(629+v.y*22)/1024)
    mesh.materials.append(finish)
    obj.matrix_world = Matrix.Translation(pos+.055*axis) @ axis.to_track_quat("Z","Y").to_matrix().to_4x4() @ Matrix.Rotation(-.46,4,"Z")
    print("WR cap", pos, axis)


for anchor in anchors:
    screw(*anchor)
activate(panel)
for obj in scene.objects:
    if obj.type == "MESH":
        obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Finish.blend"))
bpy.ops.object.join()
bpy.context.object.name = "SM_Finish"
bpy.ops.export_scene.fbx(filepath=str(folder / "SM_Finish.fbx"), object_types={"MESH"}, mesh_smooth_type="FACE",
                         axis_forward="-Y", axis_up="Z", bake_anim=False, path_mode="STRIP")
