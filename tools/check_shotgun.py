"""Check all local actions, reverse draw, weights and optional static LOD candidates."""
from pathlib import Path
import bpy, json, sys
import numpy as np

machine = '--machine' in sys.argv
crossbow = '--crossbow' in sys.argv
bomb = '--bomb' in sys.argv
folder = Path(__file__).resolve().parents[1]/'build'/('bomb77' if bomb else 'crossbow76' if crossbow else 'machine75' if machine else 'shotgun74')
bpy.ops.wm.open_mainfile(filepath=str(folder/'FP.blend'),load_ui=False)
actor = bpy.data.objects['Armature']
view = bpy.data.objects['ViewModel']
scene = bpy.context.scene
clips = json.loads((folder/'arms.json').read_text())['clips']
assert set(bpy.data.actions.keys()) == {c['name'] for c in clips}
assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001 for v in view.data.vertices)
poses = {}
for c in clips:
    name = c['name']
    action = bpy.data.actions[name]
    actor.animation_data.action = action
    length = abs(c['stop']-c['start'])
    assert tuple(action.frame_range)==(0,length)
    poses[name] = []
    for k in range(length+1):
        scene.frame_set(k)
        pose = np.array([np.array(b.matrix) for b in actor.pose.bones])
        assert np.isfinite(pose).all()
        poses[name].append(pose)
    print(name,length+1,'keys per channel')
if not crossbow:
    np.testing.assert_allclose(poses['TAKE_OFF'],poses['PUT_ON'][::-1],atol=.0001)
if bomb:
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix, Vector
    assert len(poses)==7
    np.testing.assert_allclose(poses['RECHARGE'],poses['PUT_ON'],atol=.0001)
    tracks = json.loads((folder/'arms.json').read_text())['bones']
    indices = {b.name:i for i,b in enumerate(actor.pose.bones)}
    for clip in clips:
        step = 1 if clip['stop']>=clip['start'] else -1
        for i,p in enumerate(poses[clip['name']]):
            for b in tracks:
                if 'visible' in b:
                    joint = {'RUKA_PR_&nospec':'RHAND','RUKA_LEV_&nospec':'LHAND'}.get(b['name'],b['name'])
                    assert (p[indices[joint]][0,3]>-450)==bool(b['visible'][clip['start']+step*i][0])
    actor.animation_data.action = bpy.data.actions['SHOOT']
    groups = [view.vertex_groups[v.groups[0].group].name for v in view.data.vertices]
    shell_faces = [tuple(f.vertices) for f in view.data.polygons if groups[f.vertices[0]].startswith('bomb_')]
    for k in (0,20,37,42,58):
        scene.frame_set(k)
        mesh = view.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        points = [v.co.copy() for v in mesh.vertices]
        surface = BVHTree.FromPolygons(points,shell_faces)
        for hand in ('R','L') if k in (20,37,42) else ('R',):
            gap = min(surface.find_nearest(v)[3] for v,g in zip(points,groups) if g.startswith(hand))
            assert gap<.1,(k,hand,gap)
            print('SHOOT',k,hand,'nearest contact (cm)',gap)
        if k==58:
            bounds = np.array([v[:] for v,g in zip(points,groups) if g.startswith('bomb_')])
            center = (bounds.min(0)+bounds.max(0))/2
            print('Last visible center',center)
            np.testing.assert_allclose(center,[8.74685,-14.44942,23.51067],atol=.01)
elif crossbow:
    tracks = json.loads((folder/'arms.json').read_text())['bones']
    assert len(poses)==9
    indices = {b.name:i for i,b in enumerate(actor.pose.bones)}
    for side in ['jnt1_7','jnt4_7']:
        assert np.ptp([p[indices[side]] for p in poses['SHOOT']],axis=0).max()>1
    # Compare each moving cable terminal to the center of the original cam.
    for i in range(1,7):
        name = f'cyl{i}'
        wheel = 'pCylinder24' if i<=3 else 'pCylinder24_1'
        def vertices(key):
            j = view.vertex_groups[key].index
            return np.array([v.co[:] for v in view.data.vertices if v.groups[0].group==j])
        cable = vertices(name)
        wheel_pts = vertices(wheel)
        terminal = np.r_[cable[-12:].mean(0),1]
        hub = np.r_[(wheel_pts.max(0)+wheel_pts.min(0))/2,1]
        distances = [np.linalg.norm(p[indices[name]]@terminal-p[indices[wheel]]@hub)
                     for frames in poses.values() for p in frames]
        # Endpoints lie inside the cam rim (radius 2.33).
        assert min(distances)>1.9 and max(distances)<2.33
        print(name,'terminal offset',min(distances),max(distances))
    for clip in clips:
        for i,p in enumerate(poses[clip['name']]):
            for b in tracks:
                if 'visible' in b:
                    joint = 'RHAND' if b['name'].startswith('RUKA_PR') else b['name']
                    assert (p[indices[joint]][0,3]>-450)==bool(b['visible'][clip['start']+i][0])
elif machine:
    body = actor.pose.bones.keys().index('bmerge3325_2')
    for part in ('bmerge3324','revol618'):
        index = actor.pose.bones.keys().index(part)
        relative = [np.linalg.inv(p[body]) @ p[index] for p in poses['SHOOT']]
        assert np.ptp(relative,axis=0).max()>.001
    actor.animation_data.action = bpy.data.actions['IDLE']
    scene.frame_set(0)
    mesh = view.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    verts = np.array([v.co[:] for v in mesh.vertices if v.groups[0].group==view.vertex_groups['revol618'].index])
    print("Muzzle",verts[verts[:,0] > verts[:,0].max()-2].mean(0))
else:
    lever = actor.pose.bones.keys().index('shotgun_fin24')
    body = actor.pose.bones.keys().index('shotgun_fin_1')
    for name in ('SHOOT','RECHARGE'):
        relative = [np.linalg.inv(p[body]) @ p[lever] for p in poses[name]]
        print(name,'relative lever travel',np.ptp(relative,axis=0).max())
print('Animation checks passed')
bpy.ops.wm.open_mainfile(filepath=str(folder/'Parts.blend'),load_ui=False)
parts = list(bpy.context.scene.objects)
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
obj = bpy.context.object
before = np.array(obj.bound_box)
for level,ratio in enumerate((1,.48,.42)):
    if level:
        mod = obj.modifiers.new('Simplify','DECIMATE')
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    assert len(obj.data.uv_layers)==1
    assert np.max(abs(before-np.array(obj.bound_box)))<.05
    print('LOD',level,len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(folder/f'Study_LOD{level}.fbx'),object_types={'MESH'},
                             mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')

if bomb:
    # Use the compact pose from the source action for the separate range prop.
    top = next(b for b in tracks if b['name']=='bomb_up')
    from mathutils import Quaternion
    basis = Matrix.Rotation(np.pi/2,4,'X')
    def upper(k):
        return basis @ Matrix.LocRotScale(Vector(top['pos'][k]),Quaternion(top['rot'][k]).conjugated(),None) @ basis.inverted()
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Parts.blend'),load_ui=False)
    bpy.data.objects['bomb_up'].data.transform(upper(161) @ upper(0).inverted())
    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects['bomb_down']
    bpy.ops.object.join()
    prop = bpy.context.object
    prop.name = 'SM_Thrown'
    mod = prop.modifiers.new('Flight budget','DECIMATE')
    mod.ratio = .14
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.scene.unit_settings.scale_length = .01
    prop.data.transform(Matrix.Scale(10.6,4))
    print('Flight',len(prop.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(folder/'SM_Thrown.fbx'),object_types={'MESH'},
                             mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
