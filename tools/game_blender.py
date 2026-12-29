"""Reduce the local high-poly study while retaining the original UV atlas."""
from pathlib import Path
import sys
import bpy

folder = Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(folder / "Finish.blend"), load_ui=False)
objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for obj in objects:
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    before = len(obj.data.loop_triangles)
    target = {"obj15": 5200, "obj20_nospec": 4600, "obj19": 1950}.get(obj.name, 620)
    if before > target:
        mod = obj.modifiers.new("Retain silhouette", "DECIMATE")
        mod.ratio = target/before
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if obj.name in ("obj15", "obj19"):
        normals = obj.modifiers.new("Flat faces after reduction", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
        normals.weight = 90
        bpy.ops.object.modifier_apply(modifier=normals.name)
    print(obj.name, before, len(obj.data.loop_triangles))
    assert len(obj.data.uv_layers) == 1
    obj.select_set(False)

for obj in objects:
    obj.select_set(True)
if "--parts" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Parts.blend"))
    sys.exit(0)
bpy.ops.object.join()
obj = bpy.context.object
obj.name = "SM_Game"
assert len(obj.data.materials) == 1
print("WR triangles", len(obj.data.loop_triangles))
mat = obj.data.materials[0]
nodes = mat.node_tree.nodes
for node in nodes:
    if node.type == "TEX_IMAGE":
        node.image = bpy.data.images.load(str(folder / "Game.tga"))
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Game.blend"))
bpy.ops.export_scene.fbx(filepath=str(folder / "SM_Game.fbx"), object_types={"MESH"},
                         mesh_smooth_type="FACE", axis_forward="-Y", axis_up="Z",
                         bake_anim=False, path_mode="STRIP")
