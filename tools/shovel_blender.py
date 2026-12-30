"""Matched local Blender 4.5 studies of the first-person shovel (#73)."""
import bpy, bmesh, json
from math import sin, cos, pi, radians
from mathutils import Matrix, Vector

from pathlib import Path

folder = Path(__file__).resolve().parents[1]/'build/shovel73'
data = json.loads((folder/'shovel.json').read_text())['parts']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 18
scene.cycles.use_denoising = True
scene.render.resolution_x,scene.render.resolution_y = 1280,800
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.057,.076,.107)
img = bpy.data.images.load(str(folder/'blade.bmp'))


def material(name,metal,rough,texture=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    if texture:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tree.links.new(tex.outputs[0],bs.inputs[0])
    else:
        bs.inputs[0].default_value = (.22,.24,.25,1)
    return m


stock = material('Original',0,.54)
objects = []
for part in data:
    mesh = bpy.data.meshes.new(part['name'])
    mesh.from_pydata([(z,x,y) for x,y,z in part['positions']],[],
                     [[v for v,t in f] for f in part['faces']])
    layer = mesh.uv_layers.new()
    for f,p in zip(part['faces'],mesh.polygons):
        for loop,(_,t) in zip(p.loop_indices,f):
            u,v = part['uv'][t]
            layer.data[loop].uv = (u,1-v)
    mesh.materials.append(stock)
    obj = bpy.data.objects.new(part['name'],mesh)
    scene.collection.objects.link(obj)
    objects.append(obj)


def aim(o,point,target):
    o.location = point
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()


for pos,size,power,color in [((-4,-4,6),4,430,(1,.88,.74)),((3,-2,1),3,175,(.72,.84,1)),((2,3,5),3,570,(1,.91,.8))]:
    bpy.ops.object.light_add(type='AREA')
    o = bpy.context.object
    o.data.energy,o.data.size,o.data.color = power,size,color
    aim(o,pos,(0,0,2))
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.type = 'ORTHO'


def render(stage):
    for suffix,z,size,roll in [('',2.06,6.14,65),('-head',3.53,3.66,24)]:
        aim(cam,(2.9,-9,z+1.45),(0,0,z))
        cam.rotation_euler = (cam.rotation_euler.to_matrix() @ Matrix.Rotation(radians(roll),3,'Z')).to_euler()
        cam.data.ortho_scale = size
        scene.render.filepath = str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)


render('before')

# Round each original eight-sided section without changing its taper or UV seams.
def round_part(obj,is_wood):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    axis = Vector((.0084,-.006,1)).normalized()
    center = Vector((.004,-.012,1.914))
    radius = bm.verts.layers.float.new("Radius")
    def radial(v):
        d = v.co-center
        return d-axis*d.dot(axis)
    for v in bm.verts:
        v[radius] = radial(v).length
    bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=5,use_grid_fill=True)
    for v in bm.verts:
        r = radial(v)
        if r.length>.001:
            v.co += r.normalized()*(v[radius]-r.length)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.calc_face_angle(0)<radians(55)
    if is_wood:
        for _ in range(4):
            bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if v.co.z<-.41],
                                  factor=.65,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()
    mod = obj.modifiers.new("Rounded shoulders","BEVEL")
    mod.width = .012 if is_wood else .006
    mod.segments = 3
    mod.angle_limit = radians(40)


def detail(m,wood):
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    tex = next(n for n in tree.nodes if n.type=='TEX_IMAGE')
    def node(name):
        return tree.nodes.new('ShaderNode'+name)
    def link(a,b):
        tree.links.new(a,b)
    coord = node('TexCoord')
    stretch = node('VectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (18,18,1) if wood else (1,1,3)
    link(coord.outputs['Object'],stretch.inputs[0])
    noise = node('TexNoise')
    noise.inputs['Scale'].default_value = 6 if wood else 52
    noise.inputs['Detail'].default_value = 4
    link(stretch.outputs[0],noise.inputs[0])
    mix = node('MixRGB')
    mix.blend_type='OVERLAY'
    mix.inputs[0].default_value = .77
    link(tex.outputs[0],mix.inputs[1])
    link(noise.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bs.inputs[0])
    ramp = node('ValToRGB')
    for stop,value in zip(ramp.color_ramp.elements,(.67,.26) if wood else (.69,.19)):
        stop.color = (value,value,value,1)
    link(mix.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs['Roughness'])
    bump = node('Bump')
    bump.inputs['Strength'].default_value = .37
    bump.inputs['Distance'].default_value = .009 if wood else .006
    link(mix.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])


wood = material('Oiled ash',0,.48)
steel = material('Hammered steel',.77,.43)
nickel = material('Worn rivets',.9,.29,False)
rim = material('Honed bevel',.84,.30,False)
detail(wood,True)
detail(steel,False)
band = material('Blackened bands',.78,.39,False)
def polish(m):
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    coord = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeVectorMath')
    mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = (1,4,10)
    tree.links.new(coord.outputs['Object'],mapping.inputs[0])
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 44
    tree.links.new(mapping.outputs[0],grain.inputs[0])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    for stop,value in zip(ramp.color_ramp.elements,(.075,.54)):
        stop.color = (value,value*1.02,value*1.04,1)
    tree.links.new(grain.outputs[0],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs[0])
    tree.links.new(grain.outputs[0],bs.inputs['Roughness'])
for m in (rim,band):
    polish(m)
# Retain painted nicks where they cross the honed edge.
tree = rim.node_tree
bs = tree.nodes.get("Principled BSDF")
wear = tree.nodes.new('ShaderNodeTexImage')
wear.image = img
tint = tree.nodes.new('ShaderNodeMixRGB')
tint.blend_type = 'MULTIPLY'
tint.inputs[0].default_value = .82
tree.links.new(bs.inputs[0].links[0].from_socket,tint.inputs[1])
tree.links.new(wear.outputs[0],tint.inputs[2])
tree.links.new(tint.outputs[0],bs.inputs[0])
handle,socket,blade = objects
for o in objects:
    o.data.materials[0] = wood if o==handle else steel
round_part(handle,True)
socket.data.materials.append(band)
for f in socket.data.polygons:
    if min(f.vertices)>=18:
        f.material_index = 1
round_part(socket,False)

# Follow the painted fasteners in the original UV triangle chart.
from mathutils.geometry import barycentric_transform, intersect_point_tri_2d
mesh = blade.data
mesh.materials.append(rim)
for v in mesh.vertices:
    x,y,z = v.co
    v.co.y -= .105*x*x
mesh.update()
for f in mesh.polygons:
    if any(36<=i<=45 for i in f.vertices) and f.center.z>2.8:
        f.material_index = 1
mod = blade.modifiers.new('Soft forged edges','BEVEL')
mod.width = .009
mod.segments = 3
mod.angle_limit = radians(25)
mod.harden_normals = True
blade.modifiers.new('Face highlights','WEIGHTED_NORMAL')

def rivet(pos,n,r):
    # A turned head and a narrow seating lip.
    verts,faces = [],[]
    for k,(scale,h) in enumerate([(1,-.31),(1,.04),(.94,.14),(.77,.16),(.72,.32),(.53,.48),(.25,.56)]):
        for i in range(16):
            a = i*pi/8
            verts.append((r*scale*cos(a),r*scale*sin(a),h*r))
            if k:
                u = k*16+i
                v = k*16+(i+1)%16
                faces.append((u-16,v-16,v,u))
    faces.append(tuple(range(96,112)))
    geo = bpy.data.meshes.new('Stud')
    geo.from_pydata(verts,[],faces)
    geo.materials.append(nickel)
    for f in geo.polygons:
        f.use_smooth = True
    stud = bpy.data.objects.new('Stud',geo)
    scene.collection.objects.link(stud)
    stud.location = pos
    stud.rotation_euler = n.to_track_quat('Z','Y').to_euler()
    stud.parent = blade if r>.02 else socket


for x,y in [(123,j) for j in (369,401,432,464)]+[(210,j) for j in (369,401,432,464)]+[(137,341),(166,329),(195,341)]:
    p = Vector((x/512,1-y/512))
    found = {}
    for f in mesh.polygons:
        uv = [mesh.uv_layers.active.data[i].uv.copy() for i in f.loop_indices]
        if not intersect_point_tri_2d(p,*uv) or abs(f.normal.y)<.8:
            continue
        co = barycentric_transform(p.to_3d(),*[v.to_3d() for v in uv],*[mesh.vertices[i].co for i in f.vertices])
        sign = 1 if co.y>-.02 else -1
        if sign not in found or sign*co.y>sign*found[sign].y:
            found[sign] = co
    for sign,co in found.items():
        rivet(co,Vector((.21*co.x,1,0)).normalized()*sign,.033)

for z in (2.145,2.63):
    for i in range(12):
        a = i*pi/6
        n = Vector((cos(a),sin(a),0))
        rivet(Vector((.004+.0084*(z-1.914),-.012-.006*(z-1.914),z))+.173*n,n,.018)
render('after')
assert len(blade.children)==22 and len(socket.children)==24
img.pack()
graph = bpy.context.evaluated_depsgraph_get()
print("Triangles",sum(len(o.evaluated_get(graph).data.loop_triangles) for o in scene.objects if o.type=='MESH'))
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Shovel.blend'))
