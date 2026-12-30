"""Studio pass invoked by arms_blender.py -- --crossbow --study build/crossbow76."""
import json
from math import sin, cos, pi, radians
from mathutils import Vector
import bmesh
import bpy
import numpy as np

parts = json.loads((folder/'crossbow.json').read_text())['parts']
limbs = {a['name']:a for a in data['limbs']}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Slate')
scene.world.color = (.055,.073,.102)


def aim(o,pos,target):
    o.location = pos
    o.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()


for pos,power,w,h,col in [((-32,-62,65),106000,70,34,(1,.86,.72)),((22,44,37),115000,80,15,(.75,.88,1)),
                           ((60,-42,10),46000,32,28,(.86,.92,1)),((-20,-20,-44),38500,62,20,(.87,.87,1))]:
    bpy.ops.object.light_add(type='AREA')
    o = bpy.context.object
    o.data.energy,o.data.shape,o.data.size,o.data.size_y,o.data.color = power,'RECTANGLE',w,h,col
    aim(o,pos,(0,0,0))
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 60


def render(stage):
    for suffix,pos,target,height in [
        ('',(-94,129,106),(2,0,0),980),
        ('-rail',(-38,-56,37),(-4,0,6),900),
        ('-limb',(-3,-83,46),(18,-19,1),900)]:
        scene.render.resolution_x,scene.render.resolution_y = 1500,height
        aim(cam,pos,target)
        scene.render.filepath = str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)


materials = {}
for k,file in [(4,'crossbow_ammo.bmp'),(5,'crossbow.bmp')]:
    mat = bpy.data.materials.new(file)
    mat.use_nodes = True
    tree = mat.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(folder/file))
    tree.links.new(tex.outputs[0],tree.nodes.get('Principled BSDF').inputs[0])
    materials[k] = mat

objects = {}
for p in parts:
    name = p['name']
    m = bpy.data.meshes.new(name)
    if name in limbs:
        pts = [sum((initial[names[j]] @ Vector(v)*k for j,k,v in infl),Vector())
               for infl in limbs[name]['vertices']]
    else:
        pts = [initial[name] @ Vector(v) for v in p['positions']]
    m.from_pydata(pts,[],[[i for i,t in f] for f in p['faces']])
    uv = m.uv_layers.new()
    for f,poly in zip(p['faces'],m.polygons):
        for idx,(_,t) in zip(poly.loop_indices,f):
            u,v = p['uv'][t]
            uv.data[idx].uv = (u,1-v)
    m.materials.append(materials[p['texture']])
    obj = bpy.data.objects.new(name,m)
    scene.collection.objects.link(obj)
    objects[name] = obj
    if name in limbs:
        for i,influences in enumerate(limbs[name]['vertices']):
            for joint,w,v in influences:
                if w>.00001:
                    group = obj.vertex_groups.get(names[joint]) or obj.vertex_groups.new(name=names[joint])
                    group.add([i],w,'REPLACE')
print('Source',sum(len(o.data.loop_triangles) for o in objects.values()))
render('before')

mat = bpy.data.materials.new('Crossbow')
mat.use_nodes = True
tree = mat.node_tree
bs = tree.nodes.get('Principled BSDF')
# The basis follows the stock rather than the camera.
X = Vector((1,-.0524,-.024)).normalized()
Y = Vector((.0524,1,0)).normalized()
Z = X.cross(Y)
origin = Vector((0,.338,0))


def center(x,y,z):
    return origin+x*X+y*Y+z*Z


def atlas(u,v,ammo=False):
    return (.75+.25*u,1-.25*v) if ammo else (.75*u,1-.75*v)


def face(points,key=1,smooth=False,coords=None):
    f = bm.faces.new(points)
    f.smooth = smooth
    for i,loop in enumerate(f.loops):
        a = i*2*pi/len(points)
        loop[uv].uv = coords[i] if coords else ((256+512*key+154*cos(a))/4096,(512+224*sin(a))/4096)
    return f


def lathe(base,axis,rings,n=28):
    axis = axis.normalized()
    right = axis.orthogonal().normalized()
    across = axis.cross(right)
    prev = []
    for z,r,key in rings:
        row = [bm.verts.new(base+z*axis+r*(cos(i*2*pi/n)*right+sin(i*2*pi/n)*across))
               for i in range(n)]
        if prev:
            for i in range(n):
                j = (i+1)%n
                coords = None
                if callable(key):
                    coords = [key(i/n,last),key((i+1)/n,last),key((i+1)/n,z),key(i/n,z)]
                face([prev[i],prev[j],row[j],row[i]],key,True,coords)
        else:
            face(row[::-1],0)
        prev,last = row,z
    face(prev,key if not callable(key) else 0)


def box(c,size,key,rounding=.06,axes=(X,Y,Z),steps=3):
    vs = [bm.verts.new(c+sum((axis*d*(.5 if k&(1<<i) else -.5)
          for i,(axis,d) in enumerate(zip(axes,size))),Vector())) for k in range(8)]
    for ids in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)):
        face([vs[j] for j in ids],key)
    bm.normal_update()
    bmesh.ops.bevel(bm,geom=list({e for v in vs for e in v.link_edges}),offset=rounding,segments=steps,affect='EDGES')


def screw(c,axis,r):
    lathe(c,axis,[(0,r,0),(.09*r,r,0),(.15*r,.83*r,2),(.22*r,.77*r,2),(.24*r,.68*r,1)],16)
    a = axis.orthogonal().normalized()
    box(c+axis*(.24*r),(r*1.12,r*.18,r*.05),0,.012,(a,axis.cross(a),axis))


def rebuild(name,v):
    # The six cables have distinct animated scales. Keep their authored endpoints.
    if name in ['cyl'+str(i) for i in range(1,7)]:
        a,b = sum(v[::2],Vector())/4,sum(v[1::2],Vector())/4
        length = (b-a).length
        def cord(t,h):
            return atlas((124+384*h/length)/512,(494+15*t)/512)
        lathe(a,b-a,[(0,.18,4),(.45,.19,4),(.55,.16,2),(length-.54,.16,cord),
                      (length-.48,.18,2),(length,.18,4)],12)
    elif name.startswith('arrow') or name=='pCylinderShape32':
        a = sum(v[5:9],Vector())/4
        b = sum(v[1:5],Vector())/4
        l = (b-a).length
        def shaft(t,h):
            return atlas((4+201*h/l)/256,(221+27*t)/256,True)
        lathe(a,b-a,[(0,.49,0),(.24,.54,3),(.4,.51,3),(l-.66,.51,shaft),(l-.55,.56,3),
                     (l-.27,.56,3),(l-.22,.49,0),(l,.53,1),(l+.14,.56,2),((v[0]-a).length,.012,2)],16)
    elif name.startswith('pCylinder24'):
        c = sum(v[:10],Vector())/10
        lathe(c,Z,[(0,2.18,1),(.09,2.33,2),(.23,2.33,1),(.31,2.11,2),(.7,2.11,0),
                   (.8,2.33,1),(.98,2.33,1),(1.07,2.24,2),(1.07,1.9,1),(1.01,1.84,0)],36)
        for i in range(6):
            a = i*pi/3
            lathe(c+1.62*(X*cos(a)+Y*sin(a)),Z,[(1,.13,0),(1.05,.14,2),(1.08,.12,3)],10)
    elif name.startswith('pCylinder25'):
        c = sum(v[:10],Vector())/10
        lathe(c,Z,[(0,1.15,0),(.11,1.35,2),(.38,1.35,1),(.48,1.24,1),
                   (2.43,1.24,0),(2.51,1.38,1),(2.76,1.38,1),(2.85,1.26,2),(2.87,.94,0)],32)
    elif name.startswith('pCube17'):
        c = sum(v,Vector())/len(v)
        lathe(c,Z,[(-2.78,.74,0),(-2.67,.82,1),(2.53,.82,1),(2.74,.71,2)],10)
        screw(c+2.74*Z,Z,.57)
    elif name=='cyl7':
        a,b = sum(v[::2],Vector())/6,sum(v[1::2],Vector())/6
        l = (b-a).length
        def crank(t,h):
            return atlas((139+103*h/l)/512,(363+47*t)/512)
        lathe(a,b-a,[(0,2.2,0),(.13,2.48,2),(.44,2.48,1),(.54,2.38,3),
                     (1.3,2.46,crank),(l-1.3,2.46,crank),(l-.55,2.38,crank),
                     (l-.49,2.48,3),(l-.14,2.48,1),(l,2.32,2),(l+.1,1.05,0),(l+2.17,1.05,1)],24)
        screw(a,-Y,.84)
    elif name=='pCylinder4':
        lathe(center(-12.2,0,10.9),X,[(0,1.56,0),(.24,1.59,1),(16.9,1.59,0),(17.2,1.51,1)],40)
    elif name in ['pCylinder9','pCylinder6']:
        rear = name=='pCylinder9'
        axis = -X if rear else X
        c = center(-12.94 if rear else 1.65,0,10.9)
        r,l = (2.49,2.65) if rear else (2.17,4.05)
        def band(t,h):
            return atlas((130+126*t)/512,(304+36*h/l)/512)
        lathe(c,axis,[(0,r-.36,1),(.11,r,1),(.28,r,2),(.35,r-.04,0),(l-.46,r-.04,band),
                      (l-.41,r,1),(l-.14,r,1),(l,r-.12,2),(l,r-.46,0),(l-.09,r-.52,1),
                      (l-.37,r-.52,0),(l-.41,r-.62,2)],48)
        for i in range(36):
            a = 2*pi*i/36
            d = Y*cos(a)+Z*sin(a)
            box(c+axis*(l*.5)+d*(r-.04),(l*.53,.115,.09),1,.023,(axis,d.cross(axis),d),1)
        # Sample the original circular blue glass rather than the black rim.
        vs = [bm.verts.new(c+axis*(l-.35)+(r-.63)*(Y*cos(i*pi/24)+Z*sin(i*pi/24))) for i in range(48)]
        glass = face(vs[::-1] if rear else vs,7)
        for loop in glass.loops:
            d = (loop.vert.co-c)/(r-.63)
            loop[uv].uv = atlas((357+19*d.dot(Y))/512,(238-19*d.dot(Z))/512)
    elif name=='pCylinder11':
        c = sum(v[:10],Vector())/10
        axis = (sum(v[10:20],Vector())/10-c).normalized()
        lathe(c,axis,[(-.07,1.94,1),(-.07,2.18,2),(.01,2.31,1),(.2,2.31,1),
                      (.28,2.21,2),(.28,2.08,1),(.21,1.96,0)],40)
    elif name=='pCylinder23':
        c = center(-10.9,0,4.65)
        lathe(c,Y,[(-1.68,1.43,1),(-1.53,1.61,2),(1.53,1.61,5),(1.68,1.43,2)],32)
        for s in (-1,1):
            screw(c+Y*(1.68*s),s*Y,1.06)
    else:
        raise ValueError(name)


def round_limb(obj):
    # Complete the missing outer face from the authored taper. Interpolate the
    # original skin weights onto every new row before subdividing the bend.
    verts = list(bm.verts)
    top = [24,14,15,16,17,18,19] if obj.name=='pCube18' else list(range(14,21))
    layer = bm.verts.layers.deform.active
    bottom = []
    for i,j in enumerate(top):
        src = verts[j]
        p = bm.verts.new(src.co+verts[i].co-verts[7+i].co)
        for k,w in src[layer].items():
            p[layer][k] = w
        bottom.append(p)
    for i in range(6):
        a,b = verts[top[i]],verts[top[i+1]]
        strip = [a,b,bottom[i+1],bottom[i]]
        u,v = (192,250,306,361,409,451,491)[i:i+2]
        face(strip,5,coords=[atlas(x/512,y/512) for x,y in [(u,12),(v,12),(v,61),(u,61)]])
        face([bottom[i],bottom[i+1],verts[i+1],verts[i]],1)
    for i in (0,6):
        face([verts[i],bottom[i],verts[top[i]],verts[7+i]],5)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.join_triangles(bm,faces=list(bm.faces),angle_face_threshold=.08,angle_shape_threshold=1.5)
    bm.normal_update()
    edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>.68]
    bmesh.ops.bevel(bm,geom=edges,offset=.13,segments=2,affect='EDGES')


def fittings(name):
    if name=='pCube11':
        # The crank was disconnected on the side hidden from the camera.
        a,b = center(-3,-4,2), center(-11.45,-4,-7.8)
        d = (b-a).normalized()
        box((a+b)*.5,((b-a).length+1.6,1.05,2.1),1,.21,(d,Y,d.cross(Y)))
        for c in (a,b):
            screw(c-.55*Y,-Y,.84)
        for s in (-1,1):
            box(center(-2.87,s*3,3.38),(4.5,1.65,.21),5,.078)
            for x in [-4.25,-1.45]:
                screw(center(x,s*3,3.49),Z,.28)
    if name=='pCube3':
        for s in (-1,1):
            box(center(12.5,s*2.52,2.61),(39.2,1.14,.2),1,.075)
            box(center(12.5,s*2.12,2.72),(38.9,.18,.09),2,.036)
            for x in (1.3,25.1):
                screw(center(x,s*2.76,2.72),Z,.24)
    if name=='pCube6':
        for s in (-1,1):
            box(center(30.2,s*5.45,.49),(3.8,5.73,4.52),5,.19)
            for y in (4.4,6.65):
                screw(center(30.2,s*y,2.75),Z,.51)
    if name=='pCube7':
        box(center(-14.65,0,-3.93),(27.7,6.08,4.3),0,.38)
        for s in (-1,1):
            for z in (-2.43,-3.14,-3.85):
                box(center(-14.65,s*3.13,z),(26.87,.17,.13),5,.05)
    if name=='pCube10':
        # Reconstruct the stock cheeks along the open first-person shell.
        rows = []
        for x,r,top,bot in [(-39.42,2.1,-6.62,-10.9),(-28.5,2.23,-6.55,-10.9),
                             (-14,2.14,-6.5,-10.92),(-7.6,1.98,-6.46,-6.96)]:
            row = []
            for i in range(16):
                a = 2*pi*i/16
                def shape(t):
                    return float(np.sign(t))*abs(t)**.43
                row.append(bm.verts.new(center(x,r*shape(cos(a)),(top+bot+(top-bot)*shape(sin(a)))*.5)))
            if rows:
                for i in range(16):
                    quad = [rows[-1][i-1],rows[-1][i],row[i],row[i-1]]
                    face(quad,1,True,[atlas((262+(v.co.x+40)*5.75)/512,(417+24*(v.co.z+11)/6)/512) for v in quad])
            else:
                face(row[::-1],0)
            rows.append(row)
        face(rows[-1],1)
        box(center(-39.56,0,-8.77),(.53,4.39,4.43),0,.23)
    if name=='pCylinder3':
        box(center(11.62,0,-6.69),(26.85,8.35,12.58),5,1.19)
        for s in (-1,1):
            box(center(11.65,s*4.22,-6.68),(24.65,.38,4.24),0,.16)
            for x in (1.2,22.26):
                screw(center(x,s*4.41,-6.66),s*Y,.56)
    if name=='pCylinder5':
        lathe(center(-6.8,0,13.55),Z,[(0,1.06,1),(.1,1.13,3),(.25,1.09,2)],24)
        screw(center(-6.8,0,13.8),Z,.73)


for p in parts:
    name = p['name']
    obj = objects[name]
    obj.data.materials[0] = mat
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.active
    for f in bm.faces:
        for loop in f.loops:
            u,v = loop[uv].uv
            loop[uv].uv = atlas(u,1-v,p['texture']==4)
    if name in limbs:
        round_limb(obj)
    elif name.startswith(('cyl','pCylinder24','pCylinder25','pCube17','arrow')) or name in (
            'pCylinderShape32','pCylinder4','pCylinder9','pCylinder6','pCylinder11','pCylinder23'):
        pts = [v.co.copy() for v in bm.verts]
        bmesh.ops.delete(bm,geom=list(bm.verts),context='VERTS')
        rebuild(name,pts)
    else:
        bm.normal_update()
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>.39]
        if edges:
            bmesh.ops.bevel(bm,geom=edges,offset=.09,segments=3,clamp_overlap=True,affect='EDGES')
        fittings(name)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(0)<radians(41)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.context.view_layer.objects.active = obj
    if name in limbs:
        mod = obj.modifiers.new('Continuous bend','SUBSURF')
        mod.levels = 2
        mod.uv_smooth = 'NONE'
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    else:
        mod = obj.modifiers.new('Highlights','WEIGHTED_NORMAL')
        mod.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=mod.name)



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
print('Crossbow triangles',sum(len(o.data.loop_triangles) for o in objects.values()))
for o in list(scene.objects):
    if o.type!='MESH':
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
