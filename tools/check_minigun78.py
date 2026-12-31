"""Verify source-aligned local Minigun78 visual actions and static LOD studies."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector

folder=Path(__file__).resolve().parents[1]/'build/minigun78'
bpy.ops.wm.open_mainfile(filepath=str(folder/'FP.blend'),load_ui=False)
actor=bpy.data.objects['Armature']
view=bpy.data.objects['ViewModel']
scene=bpy.context.scene
data=json.loads((folder/'arms.json').read_text())
clips=data['clips']
assert set(bpy.data.actions.keys())=={c['name'] for c in clips}
assert len(clips)==10
assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001 for v in view.data.vertices)
poses={}
indexes={bone.name:i for i,bone in enumerate(actor.pose.bones)}
visual=[name for name in indexes if name.startswith('mng_visual_')]
assert visual
visibility=next(b for b in data['bones'] if b['name']=='cube2_nospec')['visible']
for c in clips:
    name=c['name']
    actor.animation_data.action=bpy.data.actions[name]
    length=abs(c['stop']-c['start'])
    assert tuple(actor.animation_data.action.frame_range)==(0,length),name
    step=1 if c['stop']>=c['start'] else -1
    poses[name]=[]
    for k in range(length+1):
        scene.frame_set(k)
        pose=np.array([np.array(b.matrix) for b in actor.pose.bones])
        assert np.isfinite(pose).all()
        for bone in visual:
            assert (pose[indexes[bone]][0,3]>-450)==bool(visibility[c['start']+k*step][0]),(name,k,bone)
        poses[name].append(pose)
    print('WR verified action',name,length+1)
np.testing.assert_allclose(poses['TAKE_OFF'],poses['PUT_ON'][::-1],atol=.0001)
# Check rotation relative to the stationary casing, independent of hand motion.
relative=[np.linalg.inv(frame[indexes['obj7']]) @ frame[indexes['obj3']] for frame in poses['SHOOT']]
for start,stop in zip(relative,relative[1:]):
    step=np.linalg.solve(start,stop)[:3,:3]
    angle=np.degrees(np.arccos(np.clip((np.trace(step)-1)/2,-1,1)))
    np.testing.assert_allclose(angle,15,atol=.1)
print('WR all action poses, reverse draw, rotation and visibility verified')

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
for name,frame in [('IDLE',0),('RUN',28),('RECHARGE',40),('START_SHOOT',40)]:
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
