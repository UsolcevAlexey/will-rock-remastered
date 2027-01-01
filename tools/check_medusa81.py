"""Verify source-aligned local Medusa81 visual actions and static LOD studies."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

legacy='--nuke' in sys.argv
folder=Path(__file__).resolve().parents[1]/'build'/('nuke83' if legacy else 'medusa81')
bpy.ops.wm.open_mainfile(filepath=str(folder/'FP.blend'),load_ui=False)
actor=bpy.data.objects['Armature']
view=bpy.data.objects['ViewModel']
scene=bpy.context.scene
data=json.loads((folder/'arms.json').read_text())
clips=data['clips']
assert set(bpy.data.actions.keys())=={c['name'] for c in clips}
assert len(clips)==7
assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001 for v in view.data.vertices)
poses={}
indexes={bone.name:i for i,bone in enumerate(actor.pose.bones)}
if legacy:
    assert {'flame_txt','ballon','obj2','obj8','obj4'}<=indexes.keys()
    assert {mat.name for mat in view.data.materials}=={'Nuke','Tank','Sleeves'}
else:
    assert {'flame_txt','ballon','obj2','obj16','pCylinder8'}<=indexes.keys()
    assert {mat.name for mat in view.data.materials}=={'Medusa','Tank','Control','Sleeves'}
    right=[i for name,i in indexes.items() if name.startswith('right_')]
    assert right
vis={b['name']:b['visible'] for b in data['bones'] if 'visible' in b}
groups={g.index:g.name for g in view.vertex_groups}
body=[v.index for v in view.data.vertices if groups[v.groups[0].group].startswith(('flame_txt','obj13','obj17','obj16','obj4','obj8'))]
skin=[v.index for v in view.data.vertices if groups[v.groups[0].group].startswith(('L','null'))]
assert body and skin
for c in clips:
    name=c['name']
    actor.animation_data.action=bpy.data.actions[name]
    length=abs(c['stop']-c['start'])
    assert tuple(actor.animation_data.action.frame_range)==(0,length),name
    poses[name]=[]
    for k in range(length+1):
        scene.frame_set(k)
        pose=np.array([np.array(b.matrix) for b in actor.pose.bones])
        assert np.isfinite(pose).all()
        frame=c['start']+k*(1 if c['stop']>c['start'] else -1)
        if not legacy:
            assert all((pose[i,0,3]>-450)==bool(vis['RUKA_PR_nospec'][frame][0]) for i in right)
        for part in ('ballon','obj2'):
            assert (pose[indexes[part],0,3]>-450)==bool(vis['ballon'][frame][0])
        poses[name].append(pose)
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
np.testing.assert_allclose(poses['PUT_ON'],poses['TAKE_OFF'][::-1],atol=.0002)
if legacy:
    # The handle rotates with the lever about its original X axis.
    rotation=next(b['rot'] for b in data['bones'] if b['name']=='obj8')
    for k,p in enumerate(poses['SHOOT']):
        relative=np.linalg.solve(p[indexes['flame_txt']],p[indexes['obj8']])
        w=rotation[120+k][0]
        np.testing.assert_allclose(np.trace(relative[:3,:3]),4*w*w-1,atol=.0002)
        np.testing.assert_allclose(p[indexes['obj4']],p[indexes['obj8']],atol=.0002)
    print('WR verified legacy lever rotation')
else:
    # Isolate the moving red control from the motion of the gun and hands.
    motion=[np.linalg.solve(p[indexes['obj16']],p[indexes['pCylinder8']])[:3,3] for p in poses['SHOOT']]
    travel=np.linalg.norm(np.array(motion)-motion[0],axis=1)
    assert abs(travel.max()-.256)<.002 and travel[-1]<.002,travel
    print('WR control travel, visibility and reverse draw verified',travel.max())

# Local first-person stills; no game process is launched.
bpy.ops.object.camera_add(location=(-44.874,22.201,19.832))
cam=scene.camera=bpy.context.object
cam.rotation_euler=Vector((1,-.052,-.024)).to_track_quat('-Z','Y').to_euler()
cam.data.lens=18
scene.render.resolution_x,scene.render.resolution_y=1440,810
scene.render.resolution_percentage=100
scene.cycles.samples=20
for v in [(10,20,60),(-30,-30,20)]:
    bpy.ops.object.light_add(type='AREA',location=v)
    light=bpy.context.object
    light.data.energy=48500
    light.data.size=42
    light.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler()
for name,frame in [('IDLE',0),('SHOOT',24 if legacy else 6),('RECHARGE',24),('RECHARGE',49),('IDLE_1',32)]:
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
