"""Local 4K shovel atlas and matched Blender review, following shovel_blender.py."""
import bpy
import numpy as np
from pathlib import Path
from math import radians
from mathutils import Vector,Matrix

folder = Path(__file__).resolve().parents[1]/'build/shovel73'
bpy.ops.wm.open_mainfile(filepath=str(folder/'Shovel.blend'),load_ui=False)
scene = bpy.context.scene
# Native BGR rows in the local bitmap are bottom-up and sRGB encoded.
src = np.fromfile(folder/'blade.bmp',np.uint8,offset=54).reshape(512,512,3)[::-1,:,::-1]/255.
rng = np.random.default_rng(73)
size = 4096
color,normal,orm = [np.empty((size,size,3),np.uint8) for _ in range(3)]
height = np.empty((size,size),np.float32)
x = (np.arange(size,dtype=np.float32)[None,:]+.5)/8-.5
X = np.floor(x).astype(int)
u = x-X
def pack(a):
    return np.clip(a*255+.5,0,255).astype(np.uint8)

for start in range(0,size,128):
    rows = slice(start,start+128)
    y = (np.arange(start,start+128,dtype=np.float32)[:,None]+.5)/8-.5
    Y = np.floor(y).astype(int)
    v = y-Y
    def sample(i,j):
        return src[(Y+j).clip(0,511),(X+i).clip(0,511)]
    a = sample(0,0)*(1-u[:,:,None])+sample(1,0)*u[:,:,None]
    b = sample(0,1)*(1-u[:,:,None])+sample(1,1)*u[:,:,None]
    rgb = a*(1-v[:,:,None])+b*v[:,:,None]
    lum = rgb.mean(axis=2)
    wood = y<158
    rust = np.clip((rgb[:,:,0]-rgb[:,:,2]-.008)*6,0,1)
    grit = rng.standard_normal(lum.shape,dtype=np.float32)
    pores = np.sin(9*y+1.4*np.sin(x*.22+y*.56)+.5*np.sin(.4*x))*.55
    pores += .25*np.sin(18*y+.9*np.sin(.27*x))+.2*grit
    streak = np.sin(16*x-3*y+.2*np.sin(y*.46))
    scratch = np.maximum(0,np.sin(x*3.23+y*.8)+np.sin(x*4.8+y*1.24)-1.88)
    fine = np.where(wood,.054*pores,.024*grit+.019*streak+.71*scratch)
    color[rows] = pack(rgb*(1+fine[:,:,None]*1.9)+fine[:,:,None]*.24)
    height[rows] = lum*4.5+np.where(wood,pores*.20,grit*(.035+.066*rust)-scratch+.032*streak)
    orm[rows] = pack(np.stack([.83+.17*np.clip(lum*4,0,1),
        np.where(wood,.58-lum*.16,.59-lum*.37+.23*rust)-fine,
        np.where(wood,.01,.84-.51*rust)],axis=2))
for i in range(0,size,128):
    rows = slice(i,i+128)
    dy,dx = np.gradient(height[max(0,i-1):i+129])
    mid = slice(int(i>0),int(i>0)+128)
    vec = np.stack([-dx[mid],-dy[mid],np.ones_like(dx[mid])],axis=2)
    normal[rows] = pack(.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True))
# Unused top right of the atlas holds fittings and bands.
for k,t in enumerate((.32,.58)):
    region = np.s_[128:384,3456+k*288:3712+k*288]
    color[region] = pack(t+rng.normal(0,.023,(256,256,1)))
    normal[region] = [128,128,255]
    orm[region] = [245,95,225]
for name,arr in [('Game',color),('Game_N',normal),('Game_ORM',orm)]:
    header = bytearray(18)
    header[2],header[13],header[15],header[16],header[17] = 2,16,16,24,32
    (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())

mat = bpy.data.materials.new('Shovel')
mat.use_nodes = True
tree = mat.node_tree
bs = tree.nodes.get('Principled BSDF')
def tex(name):
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(str(folder/(name+'.tga')))
    if name!='Game':
        node.image.colorspace_settings.name = 'Non-Color'
    return node.outputs[0]
tree.links.new(tex('Game'),bs.inputs[0])
sep = tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('Game_ORM'),sep.inputs[0])
tree.links.new(sep.outputs[1],bs.inputs['Roughness'])
tree.links.new(sep.outputs[2],bs.inputs['Metallic'])
# DirectX normals use the opposite green channel to Blender.
split = tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('Game_N'),split.inputs[0])
join = tree.nodes.new('ShaderNodeCombineColor')
inv = tree.nodes.new('ShaderNodeMath')
inv.operation = 'SUBTRACT'
inv.inputs[0].default_value = 1
tree.links.new(split.outputs[1],inv.inputs[1])
for j in range(3):
    tree.links.new(inv.outputs[0] if j==1 else split.outputs[j],join.inputs[j])
nm = tree.nodes.new('ShaderNodeNormalMap')
tree.links.new(join.outputs[0],nm.inputs[1])
tree.links.new(nm.outputs[0],bs.inputs['Normal'])

def render(stage):
    cam = scene.camera
    for suffix,z,size,roll in [('',2.06,6.14,65),('-head',3.53,3.66,24)]:
        cam.location = (2.9,-9,z+1.45)
        rot = (Vector((0,0,z))-cam.location).to_track_quat('-Z','Y').to_matrix()
        cam.rotation_euler = (rot @ Matrix.Rotation(radians(roll),3,'Z')).to_euler()
        cam.data.ortho_scale = size
        scene.render.filepath = str(folder/('pbr-'+stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)

render('before')
parts = [o for o in scene.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for obj in parts:
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    stud = obj.name.startswith('Stud')
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if obj.name!='obj2_2':
        mod = obj.modifiers.new('Simplify','DECIMATE')
        mod.ratio = .36 if stud else .48
        bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh = obj.data
    layer = mesh.uv_layers.active or mesh.uv_layers.new()
    for f in mesh.polygons:
        if stud or (obj.name=='obj1_nospec_1' and f.material_index):
            for j,idx in enumerate(f.loop_indices):
                a = j*6.283185/len(f.vertices)
                layer.data[idx].uv = ((3584+288*int(stud)+96*np.cos(a))/4096,1-(256+96*np.sin(a))/4096)
        f.material_index=0
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj.select_set(False)
render('after')
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = scene.objects['revol11_nospec_1']
bpy.ops.object.join()
model = bpy.context.object
print('Shovel triangles',len(model.data.loop_triangles),flush=True)
assert len(model.data.materials)==1 and len(model.data.loop_triangles)<11000
for o in list(scene.objects):
    if o.type!='MESH':
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
