"""Blender 4.5. Build a visual shell aligned to the unchanged #57 collision."""
import bpy
import json
import sys
import numpy as np
from pathlib import Path
from collections import defaultdict
from functools import lru_cache

root = Path(__file__).resolve().parents[1]/"build"
refine = "--sculpt" in sys.argv
output = root/("sculpt61" if refine else "art59")
output.mkdir(exist_ok=True)
if refine:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import outdoor_profiles as profiles
data = json.loads((root/"level57/scene.json").read_text())
m = data["matrix"]
groups = defaultdict(list)
for part in data["parts"]:
    positions = []
    for x,y,z in part["vertices"]:
        dx,dz = x-m[12],z-m[14]
        positions.append([100*(dx*m[8]+dz*m[10]),-100*(dx*m[0]+dz*m[2]),100*(y-m[13])])
    for face in part["faces"]:
        mat = face["material"]
        if mat=="nebo_gorytile":
            continue
        # Reverse winding, as in the original gravel ray check.
        groups[mat].append([positions[v]+part["uv"][t] for v,t in reversed(face["corners"])])


@lru_cache(None)
def grid(n):
    points = [(a,b) for a in range(n+1) for b in range(n+1-a)]
    lookup = {p:i for i,p in enumerate(points)}
    tris = []
    for a,b in points:
        if a+b<n:
            tris.append([lookup[a,b],lookup[a+1,b],lookup[a,b+1]])
        if a+b<n-1:
            tris.append([lookup[a+1,b],lookup[a+1,b+1],lookup[a,b+1]])
    return np.array([[a,b,n-a-b] for a,b in points])/n,np.array(tris)


def sculpt(mat,src,n):
    weights,tri = grid(n)
    pts = weights@src
    pos = pts[:,:,:3]
    if refine and mat in profiles.profiles:
        pos += profiles.rounded(mat,src,weights)
    x,y,z = pos.transpose(2,0,1)
    u,v = pts[:,:,3:].transpose(2,0,1)
    if mat in ("mount","stone","skaly"):
        # World-space strata and fractures agree across duplicated UV boundaries.
        ridge = np.sin(x*.015+y*.028+z*.039+np.sin(y*.014))
        vein = np.sin(x*.057-y*.041+z*.022+ridge*1.9)
        depth = (np.abs(ridge)-.5)*20+vein*3+np.sin(x*.19+y*.13+z*.15)*1.4
        pos += depth[:,:,None]*[.46,.61,.58]
    elif mat=="grav_002":
        z += .85*np.sin(x*.095+y*.082)*np.cos(y*.16)+.4*np.cos(x*.29-y*.17)
    elif mat=="kolo_at2":
        # Shared radial directions keep flutes continuous across UV splits.
        axes = defaultdict(lambda: np.zeros(3))
        for face in src:
            normal = np.cross(face[1,:3]-face[0,:3],face[2,:3]-face[0,:3])
            for point in face:
                axes[tuple(point[:3].round(2))] += normal
        for i,face in enumerate(src):
            radial = weights@np.array([axes[tuple(p[:3].round(2))] for p in face])
            radius = np.linalg.norm(radial,axis=1)
            # Retain end rings and deepen the twenty channels between arrises.
            cut = 4.6*np.abs(np.sin(20*np.pi*u[i]))**.65
            fade = np.clip(np.minimum(v[i],1-v[i])*30,0,1)
            pos[i] -= radial*(fade*cut/np.maximum(radius,1))[:,None]
    elif mat=="baza_bar":
        # Lift the pale figures and mouldings from the darker recessed panels.
        img = np.frombuffer((root/"level57/T_baza_bar.bmp").read_bytes(),np.uint8,offset=54)
        lum = img.reshape(512,512,3)[::-1].mean(2)
        shade = lum[(v*512).astype(int)%512,(u*512).astype(int)%512]
        normal = np.cross(src[:,1,:3]-src[:,0,:3],src[:,2,:3]-src[:,0,:3])
        normal /= np.maximum(1,np.linalg.norm(normal,axis=1))[:,None]
        height = np.clip((shade-105)/92,0,1)*3.4
        if refine:
            height = profiles.relief(lum,u,v)
        height *= np.clip(weights.min(1)*45,0,1)
        pos += normal[:,None,:]*height[:,:,None]
    elif mat.startswith("discobol") or mat=="stat_oblom":
        # Local convex refinement with fixed borders on fragmented sculpture.
        z += np.sin(x*.26+y*.17)*.38*np.clip(weights.min(1)*12,0,1)
    indices = (tri[None]+np.arange(len(src))[:,None,None]*len(weights)).reshape(-1,3)
    return pts.reshape(-1,5),indices


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.scale_length = .01
batches = defaultdict(list)
for mat,faces in groups.items():
    src = np.array(faces)
    group,n = "Architecture",1
    if mat in ("stone","mount","skaly"):
        group,n = "Cliffs",8
    if mat=="grav_002":
        group,n = "Sand",12
    if mat=="kolo_at2":
        group,n = "Columns",32
    if mat=="baza_bar":
        group,n = "Relief",88
    if mat.startswith("discobol") or mat=="stat_oblom":
        group,n = "Fragments",7
    if refine:
        if mat=="grav_002":
            continue
        if mat=="fronton_01":
            batches["Moulding"].append(("plint_02",*profiles.pediment(src)))
        if mat in ("statuya","leo1"):
            group,n = "Figures",7
        if mat in ("kap_001","kol_008"):
            group,n = "Capitals",6
        if mat=="stones_oblom":
            group,n = "Fragments",8
        if mat=="baza_bar":
            n = 128
        if mat=="stone":
            n = 12
    batches[group].append((mat,*sculpt(mat,src,n)))

for name,items in batches.items():
    mesh = bpy.data.meshes.new(name)
    vertices,faces,slots = [],[],[]
    start = 0
    for k,(mat,points,indices) in enumerate(items):
        label = "M_"+mat
        mesh.materials.append(bpy.data.materials.get(label) or bpy.data.materials.new(label))
        vertices.append(points)
        faces.append(indices+start)
        slots.extend([k]*len(indices))
        start += len(points)
    points = np.concatenate(vertices)
    faces = np.concatenate(faces)
    assert np.isfinite(points).all()
    mesh.from_pydata(points[:,:3].tolist(),[],faces.tolist())
    uv = points[faces.ravel(),3:].copy()
    uv[:,1] = 1-uv[:,1]
    mesh.uv_layers.new().data.foreach_set("uv",uv.astype("f").ravel())
    mesh.polygons.foreach_set("material_index",np.array(slots,dtype="i"))
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if name!="Architecture" or refine:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=.005)
        bpy.ops.object.mode_set(mode="OBJECT")
        if name=="Fragments":
            mod = obj.modifiers.new("Soften chisel edges","SMOOTH")
            mod.factor = .55
            mod.iterations = 4
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if refine and name=="Architecture":
            bevel = obj.modifiers.new("Worn edges","BEVEL")
            bevel.width = 1.6
            bevel.segments = 3
            bevel.limit_method = "ANGLE"
            bevel.angle_limit = .65
            bevel.harden_normals = True
            bpy.ops.object.modifier_apply(modifier=bevel.name)
        elif name!="Relief" or refine:
            bpy.ops.object.shade_smooth_by_angle(angle=1.16 if refine else .8)
    print(name,len(mesh.polygons),flush=True)
    bpy.ops.export_scene.fbx(filepath=str(output/(name+".fbx")),use_selection=True,
                             axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="STRIP")
    obj.select_set(False)
