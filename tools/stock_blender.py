"""Read the local reference export and build an editable Blender scene and static FBX."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

folder = Path(sys.argv[-1]).resolve()
data = json.loads((folder / "pistol.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
# One template unit per cm, preserving every axis at the same scale.
basis = Matrix(((0, 0, 1), (-1, 0, 0), (0, 1, 0)))
material = bpy.data.materials.new("Stock")
material.use_nodes = True
nodes = material.node_tree.nodes
tex = nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(folder / "Restored.bmp"))
material.node_tree.links.new(tex.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])

for part in data["parts"]:
    mesh = bpy.data.meshes.new(part["name"])
    faces = [list(reversed(face)) for face in part["faces"]]
    mesh.from_pydata([basis @ Vector(v) for v in part["positions"]], [],
                     [[v for v, t in face] for face in faces])
    assert not mesh.validate()
    uv = mesh.uv_layers.new()
    for poly, face in zip(mesh.polygons, faces):
        for loop, (_, index) in zip(poly.loop_indices, face):
            u, v = part["uv"][index]
            uv.data[loop].uv = (u, 1-v)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(part["name"], mesh)
    scene.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

for name, marker in data["markers"].items():
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    rot = Matrix(marker["axes"]).transposed().normalized()
    obj.matrix_world = Matrix.LocRotScale(basis @ Vector(marker["origin"]),
                                        basis @ rot @ basis.inverted(), None)
    obj.empty_display_type = "ARROWS"

bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Stock.blend"))
bpy.ops.object.join()
bpy.context.object.name = "SM_Stock"
assert len(bpy.context.object.data.polygons) == 598
bpy.ops.export_scene.fbx(filepath=str(folder / "SM_Stock.fbx"), object_types={"MESH"},
                         axis_forward="-Y", axis_up="Z", bake_anim=False, path_mode="STRIP")
