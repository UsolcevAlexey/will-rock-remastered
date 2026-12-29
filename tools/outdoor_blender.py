"""Convert local outdoor geometry into a single mesh with the spawn as origin."""
from pathlib import Path
import bpy
import json
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parents[1]/"build/level57"
scene = json.loads((folder/"scene.json").read_text())
m = scene["matrix"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.scale_length = .01
verts,faces,uvs,slots = [],[],[],[]
for part in scene["parts"]:
    if part["faces"][0]["material"] == "nebo_gorytile":
        continue
    offset = len(verts)
    for x,y,z in part["vertices"]:
        dx,dz = x-m[12],z-m[14]
        verts.append((100*(dx*m[8]+dz*m[10]),-100*(dx*m[0]+dz*m[2]),100*(y-m[13])))
    for face in part["faces"]:
        corners = face["corners"]
        faces.append([offset+v for v,t in corners])
        slots.append("M_"+face["material"])
        for v,t in corners:
            a,b = part["uv"][t]
            uvs.append((a,1-b))

tree = BVHTree.FromPolygons(verts,faces,all_triangles=True)
for x in range(0,2501,250):
    point,normal,idx,d = tree.ray_cast((x,0,200),(0,0,-1))
    print("GROUND",x,point,normal,slots[idx] if idx is not None else None)
mesh = bpy.data.meshes.new("Outdoor")
mesh.from_pydata(verts,[],faces)
layer = mesh.uv_layers.new()
for loop,uv in zip(layer.data,uvs):
    loop.uv = uv
names = sorted(set(slots))
for name in names:
    mesh.materials.append(bpy.data.materials.new(name))
for poly,slot in zip(mesh.polygons,slots):
    poly.material_index = names.index(slot)
if tree.ray_cast((0,0,0),(0,0,-1))[1].z < 0:
    for poly in mesh.polygons:
        poly.flip()
obj = bpy.data.objects.new("Outdoor",mesh)
bpy.context.scene.collection.objects.link(obj)
print("Bounds",obj.bound_box[:],len(mesh.polygons))
bpy.ops.export_scene.fbx(filepath=str(folder/"Outdoor.fbx"),object_types={"MESH"},
                         axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="STRIP")
