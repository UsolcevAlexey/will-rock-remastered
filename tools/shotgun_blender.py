"""First-person shotgun art and local studio renders. Blender 4.5."""
from pathlib import Path
import bpy, bmesh, json
from mathutils import Vector, Matrix
from math import sin, cos, pi, radians
import numpy as np

folder = Path(__file__).resolve().parents[1]/'build/shotgun74'
data = json.loads((folder/'shotgun.json').read_text())['parts']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Blue slate')
scene.world.color = (.048,.064,.09)
mat = bpy.data.materials.new('Shotgun')
mat.use_nodes = True
tree = mat.node_tree
bs = tree.nodes.get('Principled BSDF')
def texture(name):
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(str(folder/name))
    return node

base = texture('stock.bmp')
tree.links.new(base.outputs[0],bs.inputs[0])
objects = []
for p in data:
    m = bpy.data.meshes.new(p['name'])
    m.from_pydata([(z,x,y) for x,y,z in p['positions']],[],[[i for i,t in f] for f in p['faces']])
    uv = m.uv_layers.new()
    for f,poly in zip(p['faces'],m.polygons):
        for idx,(_,t) in zip(poly.loop_indices,f):
            u,v = p['uv'][t]
            uv.data[idx].uv = (u,1-v)
    m.materials.append(mat)
    obj = bpy.data.objects.new(p['name'],m)
    scene.collection.objects.link(obj)
    objects.append(obj)


def aim(o,point,target):
    o.location = point
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()


for pos,power,w,h,col in [((-4,-5,6),1050,7,3,(1,.86,.72)),((2,4,3),1150,8,1.2,(.75,.88,1)),((6,-4,1),540,3,2,(.86,.92,1)),((-2,-2,-4),260,6,2,(.87,.87,1))]:
    bpy.ops.object.light_add(type='AREA')
    o = bpy.context.object
    o.data.energy,o.data.shape,o.data.size,o.data.size_y,o.data.color = power,'RECTANGLE',w,h,col
    aim(o,pos,(0,0,0))
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 68

def render(stage):
    for suffix,pos,target,height in [
        ('',(8,-21,6),(-.12,0,-.53),620),
        ('-action',(-3,-8.3,2.6),(-1.34,0,-.23),804),
        ('-front',(8,-3,1.4),(4.05,0,-.32),804)]:
        scene.render.resolution_x,scene.render.resolution_y = 1440,height
        aim(cam,pos,target)
        scene.render.filepath = str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)

render('before')


def connected(seed):
    group = {seed}
    queue = [seed]
    while queue:
        for edge in queue.pop().link_edges:
            for v in edge.verts:
                if v not in group:
                    group.add(v)
                    queue.append(v)
    return group


def face(v,tone,smooth=False,coords=None):
    f = bm.faces.new(v)
    f.smooth = smooth
    for i,l in enumerate(f.loops):
        a = 2*pi*i/len(v)
        l[uv].uv = coords[i] if coords else ((3080+192*tone+65*cos(a))/4096,1-(3924+85*sin(a))/4096)


def turn(origin,axis,profile,n=40):
    # Cross sections are fitted to the two original decagonal tubes.
    orient = Vector(axis).normalized().to_track_quat('Z','Y')
    prev = []
    for z,r,tone in profile:
        row = [bm.verts.new(Vector(origin)+orient @ Vector((r*cos(2*pi*i/n),r*sin(2*pi*i/n),z))) for i in range(n)]
        if prev:
            for i in range(n):
                j = (i+1)%n
                coords = None
                if tone==-1:
                    u = (372+131*i/n)/512
                    w = (372+131*(i+1)/n)/512
                    coords = [(u,.98),(w,.98),(w,.19),(u,.19)]
                face([prev[i],prev[j],row[j],row[i]],tone,True,coords)
        prev = row
    face(prev,tone)


def bolt(x,y,z,r,side,slot):
    origin = Vector((x,y*side,z))
    turn(origin,(0,side,0),[(h*r,w*r,t) for h,w,t in [
        (-.22,1,1),(.025,1,1),(.08,.92,3),(.08,.84,2),(.045,.77,0),
        (.18,.76,2),(.27,.66,3),(.31,.52,2)]],24)
    if slot:
        # Twin raised halves leave a narrow shadowed slot on the crown.
        for sign in [-1,1]:
            prev = []
            for h,rad in [(.30,.56),(.37,.53),(.395,.48)]:
                row = []
                for k in range(13):
                    a = .112+(pi-.224)*k/12
                    v = Vector((rad*cos(a),side*h,sign*rad*sin(a)))
                    row.append(bm.verts.new(origin+r*(Matrix.Rotation(.45,3,'Y') @ v)))
                if side*sign>0:
                    row.reverse()
                if prev:
                    for k in range(len(row)):
                        face([prev[k-1],prev[k],row[k],row[k-1]],2 if h<.38 else 3)
                prev = row
            face(prev,3)


def finish(obj,index):
    global bm,uv
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    uv = bm.loops.layers.uv.active
    if index==0:
        old = set().union(*(connected(bm.verts[i]) for i in (130,132,245,246,248)))
        assert len(old)==86
        bmesh.ops.delete(bm,geom=list(old),context='VERTS')
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00004)
    bm.normal_update()
    if index!=6:
        bmesh.ops.dissolve_limit(bm,angle_limit=radians(.4),verts=list(bm.verts),
                             edges=list(bm.edges),delimit={'UV'})
    bm.normal_update()
    width = [.012,.039,.024,.004,.004,.006,.009][index]
    bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>radians(23)],
                    offset=width,segments=4,profile=.5,clamp_overlap=True,affect='EDGES')
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(0)<radians(44)
    if index==0:
        axis = (1,0,-.0963)
        turn((5.104,.0004,-.399),axis,[
            (-5.5,.115,0),(-.127,.115,-1),(-.115,.116,2),(-.098,.116,2),
            (-.094,.113,3),(-.089,.113,1),(-.085,.115,3),(-.012,.115,2),
            (-.004,.113,3),(0,.108,4),(0,.096,3),(-.004,.0915,2),
            (-.014,.0915,1),(-.68,.0915,0)])
        turn((5.08,.0004,-.588),axis,[
            (-3.47,.084,0),(-.103,.084,-1),(-.093,.084,1),(-.085,.083,2),
            (-.079,.084,3),(-.012,.084,2),(-.003,.081,3),(0,.074,3),
            (0,.066,2),(-.004,.062,1),(-.004,.058,1),(.001,.054,3),(.003,.048,2)],32)
        for side in (-1,1):
            for x,y,z,r in [(-1.768,.189,.138,.073),(-1.123,.189,-.085,.054),(-1.582,.189,-.187,.059),
                            (-2.387,.154,-.037,.031),(-2.092,.159,.103,.029),(-2.121,.159,-.135,.029)]:
                bolt(x,y,z,r,side,r>.04)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.context.view_layer.objects.active = obj
    if index in (1,2):
        # Blend subdivision against an equally tessellated cage to protect the grip.
        mod = obj.modifiers.new('Soft contours','SUBSURF')
        mod.levels = 1
        mod.uv_smooth = 'NONE'
        mod.subdivision_type = 'SIMPLE'
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        cage = [v.co.copy() for v in ev.data.vertices]
        mod.subdivision_type = 'CATMULL_CLARK'
        bpy.ops.object.modifier_apply(modifier=mod.name)
        assert len(cage)==len(obj.data.vertices)
        for v,p in zip(obj.data.vertices,cage):
            d = v.co-p
            v.co = p+d*min(.96,.026/max(.00001,d.length))
        obj.data.update()
    if index in (0,1,3,4,5,6):
        mod = obj.modifiers.new('Retain curvature','DECIMATE')
        mod.ratio = .76 if index==0 else .66
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    mod = obj.modifiers.new('Plate highlights','WEIGHTED_NORMAL')
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    print(obj.name,len(obj.data.loop_triangles))


for i,obj in enumerate(objects):
    finish(obj,i)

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

render('after')
print('Shotgun triangles',sum(len(o.data.loop_triangles) for o in objects))
for o in list(scene.objects):
    if o.type!='MESH':
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
