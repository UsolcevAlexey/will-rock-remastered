"""Verify source-aligned local Bazooka79 visual actions and static LOD studies."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector

folder=Path(__file__).resolve().parents[1]/'build/bazooka79'
bpy.ops.wm.open_mainfile(filepath=str(folder/'FP.blend'),load_ui=False)
actor=bpy.data.objects['Armature']
view=bpy.data.objects['ViewModel']
scene=bpy.context.scene
data=json.loads((folder/'arms.json').read_text())
clips=data['clips']
assert set(bpy.data.actions.keys())=={c['name'] for c in clips}
assert len(clips)==5
assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001 for v in view.data.vertices)
poses={}
indexes={bone.name:i for i,bone in enumerate(actor.pose.bones)}
assert {'obj6','obj5','rocket','kurok_nospec'}<=indexes.keys()
assert not any(b.name=='LUpARM' for b in actor.pose.bones)
assert len(view.data.materials)==2
body_groups={view.vertex_groups[n].index for n in ['obj6','kurok_nospec']}
model_groups=body_groups|{view.vertex_groups[n].index for n in ['obj5','rocket']}
body=[v.index for v in view.data.vertices if v.groups[0].group in body_groups]
skin=[v.index for v in view.data.vertices if v.groups[0].group not in model_groups]
assert body and skin
# Track contact against the same surface patch throughout every action.
for c in clips:
    name=c['name']
    actor.animation_data.action=bpy.data.actions[name]
    length=c['stop']-c['start']
    assert tuple(actor.animation_data.action.frame_range)==(0,length),name
    poses[name]=[]
    for k in range(length+1):
        scene.frame_set(k)
        pose=np.array([np.array(b.matrix) for b in actor.pose.bones])
        assert np.isfinite(pose).all()
        poses[name].append(np.linalg.solve(pose[indexes['obj6']],pose[indexes['kurok_nospec']]))
        if k in (0,length//2,length):
            from mathutils.kdtree import KDTree
            mesh=view.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            tree=KDTree(len(body))
            for idx in body:tree.insert(mesh.vertices[idx].co,idx)
            tree.balance()
            gap=min(tree.find(mesh.vertices[idx].co)[2] for idx in skin)
            print('WR hand contact',name,k,gap,flush=True)
            assert gap<1,(name,k,gap)
    print('WR verified action',name,length+1,flush=True)
assert np.max(np.abs(np.diff(poses['SHOOT'],axis=0)))>.001
print('WR all poses and animated detail verified')

# Local first-person stills; no game process is launched.
bpy.ops.object.camera_add(location=(-44.874,22.201,19.832))
cam=scene.camera=bpy.context.object
cam.rotation_euler=Vector((1,-.052,-.024)).to_track_quat('-Z','Y').to_euler()
cam.data.lens=18
scene.render.resolution_x,scene.render.resolution_y=1440,810
scene.cycles.samples=20
for v in [(10,20,60),(-30,-30,20)]:
    bpy.ops.object.light_add(type='AREA',location=v)
    light=bpy.context.object
    light.data.energy=48500
    light.data.size=42
    light.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler()
for name,frame in [('IDLE',0),('RUN',28),('SHOOT',8),('PUT_ON',12)]:
    actor.animation_data.action=bpy.data.actions[name]
    scene.frame_set(frame)
    scene.render.filepath=str(folder/(name+str(frame)+'.png'))
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.open_mainfile(filepath=str(folder/'Parts.blend'),load_ui=False)
parts=list(bpy.context.scene.objects)
for obj in parts:obj.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
obj=bpy.context.object
bpy.context.view_layer.update()
before=np.array(obj.bound_box)
size=np.max(np.ptp(before,axis=0))
for level,ratio in enumerate((1,.48,.42)):
    if level:
        mod=obj.modifiers.new('Study','DECIMATE')
        mod.ratio=ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    assert len(obj.data.uv_layers)==1
    assert np.max(abs(before-np.array(obj.bound_box)))<max(.05,.02*size)
    print('WR static study LOD',level,len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(folder/f'Study_LOD{level}.fbx'),
        object_types={'MESH'},mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
