"""Matched studio views and two independently animated shell meshes."""
from pathlib import Path
from math import sin, cos, pi, radians
import json
import bpy
from mathutils import Matrix, Vector, Quaternion

folder = Path(__file__).resolve().parents[1]/'build/bomb77'
parts = json.loads((folder/'bomb.json').read_text())['parts']
top = next(b for b in json.loads((folder/'arms.json').read_text())['bones'] if b['name']=='bomb_up')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 18
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Slate')
scene.world.color = (.057,.076,.104)
basis = Matrix.Rotation(pi/2,4,'X')


def pose(k):
    return basis @ Matrix.LocRotScale(Vector(top['pos'][k]),Quaternion(top['rot'][k]).conjugated(),None) @ basis.inverted()


def aim(obj,pos,target):
    obj.location = pos
    obj.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()


for pos,power,w,h,col in [((-2,-3,4),430,3,2,(1,.88,.72)),((1,2,2),480,3,.62,(.68,.84,1)),
                            ((3,-1,.6),120,1,2,(.84,.92,1)),((-1,-2,-2),135,3,1,(.9,.89,1))]:
    bpy.ops.object.light_add(type='AREA')
    o = bpy.context.object
    o.data.energy,o.data.shape,o.data.size,o.data.size_y,o.data.color = power,'RECTANGLE',w,h,col
    aim(o,pos,(0,0,.38))
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 64


def render(stage):
    for suffix,k,pos,target,height in [
        ('',0,(1.53,-3.48,1.52),(0,0,.36),1440),
        ('-joint',0,(-.8,-2.21,.61),(0,0,.398),880),
        ('-closed',161,(-1.16,-2.61,1.78),(0,0,0),1240)]:
        objects[1].matrix_world = pose(k)
        scene.render.resolution_x,scene.render.resolution_y = 1440,height
        aim(cam,pos,target)
        scene.render.filepath = str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)
    objects[1].matrix_world = pose(0)
    bpy.context.view_layer.update()


mat = bpy.data.materials.new('Bomb')
mat.use_nodes = True
tree = mat.node_tree
bs = tree.nodes.get('Principled BSDF')
source = tree.nodes.new('ShaderNodeTexImage')
source.image = bpy.data.images.load(str(folder/'stock.bmp'))
tree.links.new(source.outputs[0],bs.inputs[0])
objects = []
for part in parts:
    m = bpy.data.meshes.new(part['name'])
    m.from_pydata([basis @ Vector(v) for v in part['positions']],[],[[i for i,t in f] for f in part['faces']])
    uv = m.uv_layers.new()
    for f,poly in zip(part['faces'],m.polygons):
        for idx,(_,t) in zip(poly.loop_indices,f):
            u,v = part['uv'][t]
            uv.data[idx].uv = (u,1-v)
    m.materials.append(mat)
    obj = bpy.data.objects.new(part['name'],m)
    scene.collection.objects.link(obj)
    objects.append(obj)
import sys
if '--quick' not in sys.argv:
    render('before')


def coord(u,v):
    return u/512,1-v/512


def face(ids,key,coords=None,smooth=True):
    faces.append(ids)
    if coords is None:
        coords = [coord(122+50*key+15*cos(i*2*pi/len(ids)),220+9*sin(i*2*pi/len(ids))) for i in range(len(ids))]
    uvs.append(coords)
    smoothing.append(smooth)


def point(angle,r,z):
    verts.append((r*sin(angle),-r*cos(angle),z))
    return len(verts)-1


def turn(profile,n=64,reverse=False,knurl=0):
    # Profile order is bottom to top, keys describe the finish of each band.
    prev = []
    for z,r,key in profile:
        row = [point(i*2*pi/n-7*pi/8,r+(knurl if i%2 else 0),z) for i in range(n)]
        if prev:
            for i in range(n):
                j = (i+1)%n
                ids = [prev[i],prev[j],row[j],row[i]]
                uv = None
                if callable(key):
                    uv = [key(i/n,last),key((i+1)/n,last),key((i+1)/n,z),key(i/n,z)]
                if reverse:
                    ids.reverse()
                    if uv:
                        uv.reverse()
                face(ids,key,uv)
        prev,last = row,z
    return row


def plug(z,sign):
    def ring(rows,n=64,knurl=0):
        return turn([(z+sign*h,r,key) for h,r,key in rows],n,sign<0,knurl)
    ring([(-.018,.198,0),(-.009,.193,0),(-.003,.19,2),(0,.184,1),
          (0,.173,1),(-.005,.168,0),(-.006,.145,0),(.002,.141,1),
          (.005,.136,2),(.005,.129,1),(.001,.125,0),(.001,.106,1),
          (-.007,.102,0),(-.007,.078,0)])
    ring([(-.005,.158,0),(.003,.158,1),(.006,.154,2),(.006,.149,1),
          (.002,.146,1),(-.006,.146,0)],96,.006)
    inner = ring([(-.009,.082,0),(.001,.082,1),(.006,.078,2),(.007,.073,1)])
    # Recessed diagonal slot within the painted end plug.
    for side in (-1,1):
        ids = [inner[i%64] for i in range(1,32)] if side==1 else [inner[i] for i in range(33,64)]
        if sign<0:
            ids.reverse()
        face(ids,0,[coord(80+20*verts[i][0]/.073,124-20*verts[i][1]/.073) for i in ids],False)
        a,b = ids[0],ids[-1]
        lower = []
        for i in [a,b]:
            x,y,h = verts[i]
            lower.append(len(verts))
            verts.append((x,y,h-sign*.012))
        face([a,b,lower[1],lower[0]],1,smooth=False)
    slot = [inner[i] for i in (0,1,31,32,33,63)]
    inner = []
    for i in slot:
        x,y,h = verts[i]
        inner.append(len(verts))
        verts.append((x,y,h-sign*.012))
    if sign<0:
        inner.reverse()
    face(inner,0,smooth=False)


def shell(upper):
    # Eight opposed diagonal sectors move together at the end of SHOOT.
    # Retain the painted stripe, serials and stencils on the same sectors.
    sign = 1 if upper else -1
    base = .04 if upper else -.17
    seam = 329 if upper else 418
    stops = [97,142,205,244,302,345,409,458,509]
    def u(t):
        k = min(7,int(t))
        return stops[k]+(stops[k+1]-stops[k])*(t-k)
    def angle(t):
        return (t-3.5)*pi/4+(.00677 if upper else 0)
    def radius(t):
        return .539-.007*cos(8*angle(t))
    def shell_uv(t,h):
        return coord(u(t),seam-h*(246 if upper else -234))
    rows = []
    n = 96
    # Round the shoulder but keep the center of the flat end at its source height.
    for h,r,key in [(0,None,'paint'),(.032,.531,'paint'),(.072,.522,'paint'),
                    (.124,.501,'paint'),(.177,.472,'paint'),(.228,.432,'paint'),
                    (.27,.391,'paint'),(.302,.348,'paint'),(.324,.308,'paint'),
                    (.338,.268,'paint'),(.342,.249,'paint'),(.343,.239,5),
                    (.342,.234,7),(.338,.229,1),(.338,.218,5),(.34,.214,7),
                    (.34,.201,5),(.337,.197,1),(.325,.195,0)]:
        row = [point(angle(i/12),radius(i/12) if r is None else r,base+sign*h) for i in range(n)]
        if rows:
            for i in range(n):
                j = (i+1)%n
                ids = [rows[-1][i],rows[-1][j],row[j],row[i]]
                uv = None
                if key=='paint':
                    uv = [shell_uv(t,y) for t,y in ((i/12,last),((i+1)/12,last),((i+1)/12,h),(i/12,h))]
                face(ids if upper else ids[::-1],key,uv if upper or not uv else uv[::-1])
        rows.append(row)
        last = h
    plug(base+sign*.347,sign)

    # Roll the edges of every tooth. Each side is inset at the join so that
    # it can meet the opposite rim when the two original pivots rotate.
    for k in range(8):
        previous = None
        for i in range(13):
            f = i/12
            t = k+f
            a = angle(t)
            q = f if upper else 1-f
            d = .006+.322*q
            shift = .012*(1-2*f)
            r = radius(t)
            row = [rows[0][(k*12+i)%n]]
            depths = [0]
            for offset,frac in [(.001,.28),(0,.85),(-.003,.96),(-.009,1),(-.018,1),
                                (-.027,.985),(-.034,.94),(-.036,.76),(-.036,0)]:
                row.append(point(a+shift*frac,r+offset,base-sign*d*frac))
                depths.append(-d*frac)
            if previous:
                for j in range(len(row)-1):
                    ids = [previous[j+1],row[j+1],row[j],previous[j]]
                    uv = None
                    if j<4:
                        uv = [shell_uv(t-1/12,prev_depths[j+1]),shell_uv(t,depths[j+1]),
                              shell_uv(t,depths[j]),shell_uv(t-1/12,prev_depths[j])]
                    key = (5,5,5,5,7,2,1,6,6)[j]
                    face(ids if upper else ids[::-1],key,uv if upper or not uv else uv[::-1])
            if i in (0,12):
                face(row if (i==0)==upper else row[::-1],1,smooth=False)
            previous,prev_depths = row,depths
    # The deep sleeve stays inside the bore in the compressed pose.
    if upper:
        turn([(-.388,.141,0),(-.388,.175,1),(-.383,.185,2),(-.374,.188,1),
              (-.359,.188,3),(-.355,.185,4),(-.351,.185,3),(-.347,.188,1),
              (-.028,.188,lambda t,z:coord(4-z*213,508-300*t)),(-.018,.195,2),
              (-.009,.2,1),(.014,.2,5),(.028,.216,1),(.031,.28,5),(.034,.44,5),(.037,.446,1),(.037,.45,0),(.034,.456,7),(.034,.49,5),
              (.04,.506,1),(.042,.529,5)])
    else:
        turn([(-.172,.529,5),(-.17,.499,5),(-.164,.493,1),(-.161,.47,5),(-.161,.451,5),(-.165,.447,1),(-.165,.44,0),
              (-.161,.436,7),(-.161,.304,5),(-.158,.30,7),(-.158,.29,5),
              (-.153,.266,7),(-.151,.25,5),(-.149,.237,1),(-.145,.221,2),
              (-.149,.205,1),(-.164,.2,0),(-.314,.2,0),(-.321,.192,1),(-.321,.109,0)])
        shaft = [(-.33,.106,1)]
        for i in range(18):
            h = -.31+i*.045
            shaft.extend([(h,.116,3),(h+.007,.126,4),(h+.022,.126,lambda t,z:coord(168+175*t,53+139*((z+.31)/.85))),
                          (h+.029,.117,3),(h+.037,.114,1)])
        shaft.extend([(.506,.12,3),(.518,.115,4),(.518,.001,3)])
        turn(shaft,40)


for j,obj in enumerate(objects):
    verts,faces,uvs,smoothing = [],[],[],[]
    shell(j==1)
    m = bpy.data.meshes.new(obj.name+' detail')
    m.from_pydata(verts,[],faces)
    uv = m.uv_layers.new()
    for poly,coords,smooth in zip(m.polygons,uvs,smoothing):
        poly.use_smooth = smooth
        for idx,c in zip(poly.loop_indices,coords):
            uv.data[idx].uv = c
    assert not m.validate()
    m.materials.append(mat)
    obj.data = m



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
for o in objects:
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
print('Bomb triangles',sum(len(o.data.loop_triangles) for o in objects))
for o in list(scene.objects):
    if o.type!='MESH':
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
