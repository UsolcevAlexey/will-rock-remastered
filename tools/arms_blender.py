"""Bake original bone-local skinning and animation tracks into an FBX rig."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

folder = Path(sys.argv[-1]).resolve()
data = json.loads((folder / "arms.json").read_text())
bones = data["bones"]
names = {b["id"]: b["name"] for b in bones}


def pose(frame):
    world = {}
    for b in bones:
        m = b["bind"]
        local = Matrix([m[i:i+4] for i in range(0,16,4)]).transposed()
        if frame is not None and "rot" in b:
            def key(attr):
                return b[attr][frame % len(b[attr])]
            local = Matrix.LocRotScale(Vector(key("pos")), Quaternion(key("rot")).conjugated(), Vector(key("scale")))
        world[b["name"]] = world.get(b.get("parent"), Matrix.Identity(4)) @ local
    return world


shovel = "--shovel" in sys.argv
shotgun = "--shotgun" in sys.argv
machine = "--machine" in sys.argv
crossbow = "--crossbow" in sys.argv
bomb = "--bomb" in sys.argv
minigun = "--minigun" in sys.argv
bazooka = "--bazooka" in sys.argv
acid = "--acid" in sys.argv
medusa = "--medusa" in sys.argv
atomic = "--atomic" in sys.argv
nuke = "--nuke" in sys.argv
# Some ACD meshes use the same source joint but have independent visibility.
aliases = {}
if shovel or shotgun or machine or crossbow or bomb or minigun or bazooka or acid or medusa or atomic or nuke:
    # Use the same camera-space transform as the Colt.
    bones = json.loads((folder.parent/"pistol53/arms.json").read_text())["bones"]
rest = pose(0)
bones = data["bones"]
basis = Matrix(((0,0,1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1))) @ rest["null97"].inverted()


mirror = Matrix.Diagonal((1,-1,1,1))
camera = mirror @ basis
if medusa or nuke:
    # Remove the MDG export parent and retain the original centimetre units.
    # Rotate the complete pose about the same eye as FP53, including both hands.
    origin = Matrix.Translation(camera.translation)
    base = camera if nuke else camera @ pose(None)["null98"].inverted()
    units = (base @ pose(None)["flame_txt"]).to_scale().x
    camera = origin @ Matrix.Rotation(np.pi,4,"Z") @ Matrix.Scale(1/units,4) @ origin.inverted() @ base
if bomb:
    # The grenade template faces back along the view axis. Rotate the
    # whole rig about the common eye position so the throw moves forward.
    eye = Matrix.Translation((-44.874,22.201,19.832))
    camera = eye @ Matrix.Rotation(np.pi,4,"Z") @ eye.inverted() @ camera
bind = pose(None)
inverse = {}
hide = {}
hide_always = {b["name"] for b in bones if "visible" in b and not any(k[0] for k in b["visible"])}

if crossbow or minigun or bazooka or acid or medusa or atomic or nuke:
    initial = {k:camera @ v for k,v in pose(1 if minigun else 0).items()}
    # Recover the two flexible limbs from the template's joint-local samples.
    for limb in data.get("limbs",[]):
        pts = np.array(limb["bind"]).reshape(-1,3)
        for i in sorted(set(t[0] for v in limb["vertices"] for t in v if t[1]>.00001)):
            samples = [(k,p) for k,v in enumerate(limb["vertices"]) for j,w,p in v if j==i and w>.00001]
            idx,values = zip(*samples)
            X = np.c_[pts[list(idx)],np.ones(len(idx))]
            solution = np.linalg.lstsq(X,values,rcond=None)[0]
            assert np.max(abs(X@solution-values)) < .00001
            joint = "mng_visual_"+names[i] if minigun else names[i]
            if acid:
                aliases["hose_"+joint] = joint
                joint = "hose_"+joint
            inverse[joint] = Matrix(np.column_stack((solution,[0,0,0,1])).T.tolist())
    if "--study" in sys.argv:
        import runpy
        study = "nuke" if nuke else "atomic" if atomic else "medusa" if medusa else "acid" if acid else "bazooka" if bazooka else "minigun" if minigun else "crossbow"
        runpy.run_path(str(Path(__file__).with_name(study+"_blender.py")),
                       init_globals=dict(folder=folder,initial=initial,data=data,names=names))
        raise SystemExit(0)

bpy.ops.wm.open_mainfile(filepath=str(folder / "Parts.blend"), load_ui=False)
scene = bpy.context.scene
scene.render.fps = 60
scene.unit_settings.scale_length = .01
parts = [o for o in scene.objects if o.type == "MESH"]
for obj in parts:
    if bomb:
        # The study has both halves in the lower shell frame at IDLE.
        name = obj.name
        local = Matrix.Rotation(np.pi/2,4,"X")
        rest_pose = pose(0)
        transform = camera @ rest_pose["bomb_down"] @ local.inverted()
        obj.data.transform(transform)
        inverse[name] = (camera @ rest_pose[name]).inverted()
        obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1., "REPLACE")
        hide[name] = name
        continue
    if crossbow or minigun or bazooka or acid or medusa or atomic or nuke:
        if obj.vertex_groups:
            # Convert the rounded, posed surface back to the flexible mesh bind frame.
            matrices = [initial[aliases.get(g.name,g.name.removeprefix("mng_visual_"))] @ inverse[g.name] for g in obj.vertex_groups]
            if minigun:
                for g in obj.vertex_groups:
                    hide[g.name] = obj.name
            for v in obj.data.vertices:
                total = sum(g.weight for g in v.groups)
                assert total>0
                for g in v.groups:
                    g.weight /= total
                m = sum((matrices[g.group]*g.weight for g in v.groups),Matrix.Identity(4)*0)
                v.co = m.inverted() @ v.co
        else:
            name = obj.name
            inverse[name] = initial[name].inverted()
            if crossbow and name in {f"cyl{i}" for i in range(1,7)}:
                # A rotated non-uniform cable stretch cannot be decomposed
                # after baking its starting orientation into the vertices.
                obj.data.transform(inverse[name])
                inverse[name] = Matrix.Identity(4)
            obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1., "REPLACE")
            if (medusa or nuke) and name=="obj2":
                hide[name] = "ballon"
            if any(b["name"]==name and "visible" in b for b in bones):
                hide[name] = name
        continue
    if shotgun or machine:
        name = obj.name
        local = Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1)))
        # Recover each part's pivot from the common weapon frame.
        root_part = "bmerge3325_2" if machine else "shotgun_fin_1"
        if machine:
            local[2][1] = 4.878715/3.96
        to_joint = bind[name].inverted() @ bind[root_part] @ local.inverted()
        transform = camera @ pose(0)[name] @ to_joint
        obj.data.transform(transform)
        inverse[name] = to_joint @ transform.inverted()
        obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1., "REPLACE")
        continue
    if shovel:
        name = "revol11_nospec_1"
        # Blender study uses (z,x,y) in template units.
        local = Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1)))
        transform = camera @ pose(0)[name] @ local.inverted()
        obj.data.transform(transform @ obj.matrix_world)
        obj.matrix_world = Matrix.Identity(4)
        inverse[name] = local.inverted() @ transform.inverted()
        obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1., "REPLACE")
        continue
    name = obj.name if obj.name in ("obj15","clip","obj_47") else "null97"
    inverse[name] = bind[name].inverted() @ bind["null97"] @ Matrix(((0,0,1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1))).inverted() @ mirror
    obj.data.transform(mirror @ obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.flip_normals()
    obj.data.materials[0].name = "Pistol"
    obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1., "REPLACE")
    if name in ("clip","obj_47"):
        hide[name] = name

if nuke:
    sys.path.insert(0,str(Path(__file__).parent))
    from weapon_studio import pbr_material
    mat = pbr_material(folder,"Sleeves","Hands")
else:
    img = bpy.data.images.load(str(folder / "Arm.dds"))
    assert img.size[0] == 1024
    img.filepath_raw = str(folder / "Arm.png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new("Sleeves")
    mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    tree.links.new(node.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])

for arm in data["arms"]:
    if (bazooka or atomic) and arm["name"] in hide_always:
        continue
    pts = np.array(arm["bind"]).reshape(-1,3)
    scale = 7.17
    mesh = bpy.data.meshes.new(arm["name"])
    mesh.from_pydata(pts*scale,[],[[p[0] for p in f] for f in arm["faces"]])
    uv = mesh.uv_layers.new()
    for f, corners in zip(mesh.polygons,arm["faces"]):
        f.use_smooth = True
        for i,(_,u,v) in zip(f.loop_indices,corners):
            uv.data[i].uv = ((8+4080*u)/4096,(8+4080*v)/4096) if nuke else (u,v)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(arm["name"],mesh)
    scene.collection.objects.link(obj)
    parts.append(obj)
    # Recover the affine inverse bind of each joint from stored local points.
    for i in sorted(set(t[0] for v in arm["vertices"] for t in v)):
        samples = [(k,w,p) for k,v in enumerate(arm["vertices"]) for j,w,p in v if j==i and w>.00001]
        if not samples:
            continue
        idx,weights,values = zip(*samples)
        target = np.array(values)
        X = np.c_[pts[list(idx)]*scale,np.ones(len(idx))]
        solution = np.linalg.lstsq(X,target,rcond=None)[0]
        assert np.max(abs(X@solution-target)) < .00001
        name = names[i]
        if (acid or medusa) and arm["name"].startswith("RUKA_PR"):
            aliases["right_"+name] = name
            name = "right_"+name
            hide[name] = arm["name"]
        inverse[name] = Matrix(np.column_stack((solution,[0,0,0,1])).T.tolist())
        if not (shovel or shotgun or machine or crossbow or bomb or minigun or bazooka or acid or medusa or atomic or nuke) and i >= 42:
            hide[name] = "null92_1_3"
        if bomb or (crossbow and arm["name"].startswith("RUKA_PR")):
            hide[name] = arm["name"]
        group = obj.vertex_groups.new(name=name)
        for k,w,p in samples:
            group.add([k],w,"REPLACE")
    if "--detail" in sys.argv:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        # Bound smoothing relative to linear subdivision at identical topology.
        mod = obj.modifiers.new("Hand surface", "SUBSURF")
        mod.subdivision_type = "SIMPLE"
        mod.levels = 2
        mod.uv_smooth = "NONE"
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        cage = [v.co.copy() for v in evaluated.data.vertices]
        mod.subdivision_type = "CATMULL_CLARK"
        bpy.ops.object.modifier_apply(modifier=mod.name)
        assert len(cage) == len(mesh.vertices)
        for vert, point in zip(mesh.vertices, cage):
            d = vert.co-point
            vert.co = point+d*min(.94, .39/max(d.length, .00001))
        mesh.update()
        coords = mesh.uv_layers.active.data
        offsets = {}
        for loop in mesh.loops:
            x,y = coords[loop.index].uv
            if not nuke and x>.30 and y>.31:
                wave = np.sin(52*y+2*np.sin(21*x)) + .35*np.sin(98*y-13*x)
                offsets[loop.vertex_index] = .073*wave+.105*np.exp(-((y-.326)/.011)**2)
        normals = [v.normal.copy() for v in mesh.vertices]
        for idx,height in offsets.items():
            mesh.vertices[idx].co += normals[idx]*height
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL",limit=4)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        mesh.update()
        print("WR",obj.name,len(mesh.loop_triangles),"triangles")

bpy.ops.object.select_all(action="DESELECT")
for obj in parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
model = bpy.context.object
model.name = "ViewModel"
rig = bpy.data.armatures.new("FP")
actor = bpy.data.objects.new("Armature",rig)
scene.collection.objects.link(actor)
actor.select_set(True)
bpy.context.view_layer.objects.active = actor
bpy.ops.object.mode_set(mode="EDIT")
for name in ["FP_Root",*inverse]:
    bone = rig.edit_bones.new(name)
    bone.head, bone.tail = (0,0,0),(0,1,0)
    if name != "FP_Root":
        bone.parent = rig.edit_bones["FP_Root"]
bpy.ops.object.mode_set(mode="OBJECT")
model.parent = actor
model.modifiers.new("Skin","ARMATURE").object = actor
visibility = {b["name"]:b["visible"] for b in bones if "visible" in b}
actor.animation_data_create()
for clip in data["clips"]:
    action = bpy.data.actions.new(clip["name"])
    action.use_fake_user = True
    actor.animation_data.action = action
    previous = {}
    step = 1 if clip["stop"]>=clip["start"] else -1
    for frame in range(clip["start"],clip["stop"]+step,step):
        w = pose(frame)
        for name,inv in inverse.items():
            bone = actor.pose.bones[name]
            source_name = name.removeprefix("mng_visual_") if minigun else aliases.get(name,name)
            delta = camera @ w[source_name] @ inv
            pos,rot,scale = delta.decompose()
            if name in previous and previous[name].dot(rot)<0:
                rot.negate()
            previous[name] = rot.copy()
            if name in hide and not visibility[hide[name]][frame][0]:
                pos = Vector((-500,0,0))
                scale = Vector((.0001,)*3)
            bone.location, bone.rotation_quaternion, bone.scale = pos,rot,scale
            for prop in ["location","rotation_quaternion","scale"]:
                bone.keyframe_insert(data_path=prop,frame=abs(frame-clip["start"]))
    print("WR",action.name,action.frame_range[:])
actor.animation_data.action = bpy.data.actions["IDLE"]
scene.frame_start, scene.frame_end = 0,59
scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"FP.blend"))
if bomb:
    # Interchange requires two intervals. Pad only the export copy, keeping
    # both original samples in FP.blend and the source 500 ms in the range.
    actor.animation_data.action = bpy.data.actions["TAKE_OFF_EMPTY"]
    scene.frame_set(1)
    for bone in actor.pose.bones:
        if bone.name in inverse:
            for prop in ["location","rotation_quaternion","scale"]:
                bone.keyframe_insert(data_path=prop,frame=2)
    actor.animation_data.action = bpy.data.actions["IDLE"]
    scene.frame_set(0)
bpy.ops.export_scene.fbx(filepath=str(folder/"SK_FP.fbx"),object_types={"ARMATURE","MESH"},
                         use_selection=True,add_leaf_bones=False,bake_anim=True,
                         bake_anim_use_all_actions=True,bake_anim_simplify_factor=0,
                         bake_anim_use_nla_strips=False,mesh_smooth_type="FACE",path_mode="STRIP")
