"""Local visual comparison of the existing minigun pickup, not a gameplay model."""
from pathlib import Path
import bpy
import json
from mathutils import Vector
from math import radians
folder=Path(__file__).resolve().parents[1]/'build/minigun78'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Preview')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.07,.11,.15,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=1.1
materials={}
for k,name in [(4,'minigun_item'),(5,'minigun_ammo')]:
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    node=material.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(folder/(name+'.bmp')))
    principled=material.node_tree.nodes.get('Principled BSDF')
    principled.inputs['Roughness'].default_value=.75
    material.node_tree.links.new(node.outputs['Color'],principled.inputs['Base Color'])
    materials[k]=material
objects=[]
points=[]
for part in json.loads((folder/'pickup.json').read_text()):
    xyz=[(x,-z,y) for x,y,z in part['positions']]
    points.extend(Vector(v) for v in xyz)
    mesh=bpy.data.meshes.new(part['name'])
    mesh.from_pydata(xyz,[],[[v for v,t in f] for f in part['faces']])
    uv=mesh.uv_layers.new()
    for polygon,face in zip(mesh.polygons,part['faces']):
        for loop,(_,t) in zip(polygon.loop_indices,face):
            u,v=part['uv'][t]
            uv.data[loop].uv=(u,1-v)
    mesh.update()
    obj=bpy.data.objects.new(part['name'],mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(materials[part['texture']])
    objects.append(obj)
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)/2
size=max(hi-lo)
def aim(obj,pos):
    obj.location=pos
    obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam)
aim(cam,center+Vector((1.1,-1.6,.8)).normalized()*size*3.2)
cam.data.type='ORTHO'
cam.data.ortho_scale=size*1.35
cam.data.clip_end=size*20
scene.camera=cam
for name,offset,power in [('Key',(2,-2,3),160),('Fill',(-2,-1,1),100),('Rim',(0,2,2),125)]:
    light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'))
    scene.collection.objects.link(light)
    aim(light,center+Vector(offset)*size)
    light.data.energy=power*size*size
    light.data.shape='DISK'
    light.data.size=size*1.8
def render(name):
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
render('pickup-before')
for obj in objects:
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bevel=obj.modifiers.new('Visual edge rounding','BEVEL')
    bevel.width=max(.0001,min(size*.0023,max(obj.dimensions)*.018))
    bevel.segments=3
    bevel.limit_method='ANGLE'
    bevel.angle_limit=radians(28)
    bevel.use_clamp_overlap=True
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    for poly in obj.data.polygons:poly.use_smooth=True
    obj.data.set_sharp_from_angle(angle=radians(55))
for material in materials.values():
    tree=material.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.53
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=170
    noise.inputs['Detail'].default_value=2
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.07
    bump.inputs['Distance'].default_value=.015*size
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
render('pickup-after')
for obj in list(scene.objects):
    if obj.type!='MESH':bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for obj in objects:obj.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.object.join()
print('WR pickup visual study triangles',len(bpy.context.object.data.loop_triangles))
bpy.ops.export_scene.fbx(filepath=str(folder/'PickupStudy.fbx'),object_types={'MESH'},
    mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'PickupStudy.blend'))
