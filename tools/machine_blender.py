"""First-person machine gun art and local studio renders. Blender 4.5."""
from pathlib import Path
import bpy, bmesh, json
from mathutils import Vector, Matrix
from math import sin, cos, pi, radians
import numpy as np

folder = Path(__file__).resolve().parents[1]/'build/machine75'
data = json.loads((folder/'machine.json').read_text())['parts']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Blue slate')
scene.world.color = (.048,.064,.09)
mat = bpy.data.materials.new('MachineGun')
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
    m.from_pydata([(z,x,y*4.878715/3.96) for x,y,z in p['positions']],[],[[i for i,t in f] for f in p['faces']])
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


for pos,power,w,h,col in [((-4,-5,6),1050,7,3,(1,.86,.72)),((2,4,3),1150,8,1.2,(.75,.88,1)),((6,-4,1),420,3,2,(.86,.92,1)),((-2,-2,-4),385,6,2,(.87,.87,1))]:
    bpy.ops.object.light_add(type='AREA')
    o = bpy.context.object
    o.data.energy,o.data.shape,o.data.size,o.data.size_y,o.data.color = power,'RECTANGLE',w,h,col
    aim(o,pos,(0,0,0))
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 68

def render(stage):
    for suffix,pos,target,height in [
        ('',(4.4,-5.95,2.4),(1.15,0,.14),714),
        ('-action',(-1.63,-2.72,1.83),(-.06,0,.15),905),
        ('-front',(4.22,-1.79,1.06),(2.47,0,.22),810)]:
        scene.render.resolution_x,scene.render.resolution_y = 1440,height
        aim(cam,pos,target)
        scene.render.filepath = str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)

render('before')


def face(points,tone,smooth=False,coords=None):
    f = bm.faces.new(points)
    f.smooth = smooth
    for i,loop in enumerate(f.loops):
        a = i*2*pi/len(points)
        loop[uv].uv = coords[i] if coords else ((3400+144*tone+52*cos(a))/4096,1-(3788+30*sin(a))/4096)


def lathe(center,axis,profile,n=48):
    # Work in the same frame as the original pan, sights and tapered jacket.
    axis = Vector(axis).normalized()
    right = Vector((0,1,0)) if abs(axis.x)>.9 else Vector((1,0,0))
    right = (right-axis*right.dot(axis)).normalized()
    across = axis.cross(right)
    prev = []
    for z,r,key in profile:
        row = [bm.verts.new(Vector(center)+z*axis+r*(cos(i*2*pi/n)*right+sin(i*2*pi/n)*across))
               for i in range(n)]
        if prev:
            for i in range(n):
                j = (i+1)%n
                quad = [prev[i],prev[j],row[j],row[i]]
                coords = None
                if key=='pan':
                    coords = [((333+425*(v.co.x+.005))/512,1-(232+294*v.co.y)/512) for v in quad]
                elif key in ('tube','side'):
                    def sample(k,h):
                        if key=='tube':
                            # The original front model omits the underside.
                            a = .5+.49*sin(2*pi*k/n+.3)
                            return ((2+155*a)/512,1-(2+346*h/2.468)/512)
                        return ((220+283*(.5+.5*cos(2*pi*k/n)))/512,1-(392-64*(h-.29)/.15)/512)
                    coords = [sample(i,last),sample(i+1,last),sample(i+1,z),sample(i,z)]
                face(quad,key,True,coords)
        else:
            face(list(reversed(row)),1)
        prev,last = row,z
    face(prev,key)


def jacket():
    # Match the two source end rings and close the unseen arc. The
    # ferrules follow the dark bands of the old texture.
    origin = Vector((.266,.006,.234))
    axis = Vector((2.46,-.012,-.053)).normalized()
    rings = [(0,.131,1),(.021,.135,3),(.059,.136,2),(.065,.134,3)]
    for h in (.35,1.87):
        r = .131+.047*h
        rings.extend([(h-.02,r,'tube'),(h-.013,r+.002,1),(h-.009,r+.005,3),
                      (h+.008,r+.005,2),(h+.013,r+.003,3),(h+.02,r+.002,1)])
    rings += [(2.373,.245,'tube'),(2.38,.246,2),(2.386,.249,3),(2.438,.249,2),
              (2.449,.246,3),(2.457,.239,4),(2.462,.228,3),(2.462,.21,2),
              (2.456,.202,1),(2.441,.197,2),(2.414,.197,0),(2.414,.168,1),
              (2.423,.159,3),(2.427,.144,2),(2.422,.134,3),(2.408,.128,1),(2.21,.128,0)]
    lathe(origin,axis,rings,64)


def magazine():
    c = (-.005,0,0)
    lathe(c,(0,0,1),[(.290,.25,1),(.293,.264,2),(.298,.27,3),(.309,.27,2),
        (.314,.269,3),(.317,.266,1),(.412,.266,'side'),(.415,.269,1),(.420,.272,3),
        (.432,.272,2),(.438,.269,4),(.441,.263,3),(.441,.252,2),(.439,.247,1),
        (.437,.243,3),(.437,.159,'pan'),(.441,.152,2),(.446,.146,3),(.446,.115,'pan'),
        (.44,.107,1),(.44,.082,'pan'),(.444,.074,2),(.448,.067,3),(.45,.056,1),
        (.45,.049,3),(.451,.042,2),(.462,.04,2),(.466,.034,3),(.466,.029,1)],64)
    # Emboss the circle of painted studs and the raised winding key.
    for i in range(16):
        a = 2*pi*i/16
        lathe((c[0]+.207*cos(a),.207*sin(a),.436),(0,0,1),
              [(0,.009,1),(.004,.009,1),(.007,.007,3),(.010,.004,3)],12)
    box((-.005,0,.469),(.058,.012,.014),3,.002)


def box(center,dimensions,tone,bevel):
    vs = [bm.verts.new(Vector(center)+Vector([d*(.5 if k&(1<<i) else -.5)
          for i,d in enumerate(dimensions)])) for k in range(8)]
    for ids in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)):
        face([vs[j] for j in ids],tone)
    bm.normal_update()
    bmesh.ops.bevel(bm,geom=list({e for v in vs for e in v.link_edges}),offset=bevel,segments=3,affect='EDGES')



def grip():
    # The source grip has only a painted side and a narrow back edge.
    # Loft both cheeks around the same outline without moving the trigger.
    last = []
    for x,z,w,d in [(-.287,-.29,.061,.018),(-.287,-.275,.071,.024),
                     (-.283,-.258,.066,.028),(-.246,-.059,.060,.028),
                     (-.242,.003,.069,.028),(-.24,.056,.073,.023)]:
        row = []
        for i in range(24):
            a = i*pi/12
            row.append(bm.verts.new((x+w*cos(a),d*sin(a),z)))
        if not last:
            face(row[::-1],1)
        else:
            for i in range(24):
                quad = [last[i-1],last[i],row[i],row[i-1]]
                coords = None
                if -.27<z<.055:
                    coords = [((452-56*v.co.z+7*(v.co.x+.24-.17*v.co.z)/.069)/512,
                              1-(93-269*v.co.z)/512) for v in quad]
                face(quad,2,True,coords)
        last = row
    face(last,1)
    for s in (-1,1):
        for x,z in [(-.25,-.067),(-.278,-.229)]:
            lathe((x,s*.025,z),(0,s,0),[(0,.009,1),(.003,.009,3),(.005,.007,2)],12)
    # Round off the guard edge while retaining the two attachment points.
    last = []
    for i in range(25):
        a = pi*i/24
        x,z = -.118-.071*cos(a),.017-.057*sin(a)
        row = [bm.verts.new((x-.007*cos(a)*cos(j*pi/5),.019*sin(j*pi/5),
                             z-.007*sin(a)*cos(j*pi/5))) for j in range(10)]
        if last:
            for j in range(10):
                face([last[j-1],last[j],row[j],row[j-1]],2,True)
        last = row

def finish(obj,index):
    global bm,uv
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.active
    if index in (1,6):
        bmesh.ops.delete(bm,geom=list(bm.verts),context='VERTS')
        if index==1:
            magazine()
        else:
            jacket()
    else:
        if index==0:
            bm.faces.ensure_lookup_table()
            bm.verts.index_update()
            old = [f for f in bm.faces if any(v.index in (54,55,57,58,60,61,62,63,74,75,76,77) for v in f.verts)]
            bmesh.ops.delete(bm,geom=old,context='FACES')
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00002)
        bm.normal_update()
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>radians(22)]
        if edges:
            bmesh.ops.bevel(bm,geom=edges,offset=.004 if index==3 else .002,
                            clamp_overlap=True,segments=4,affect='EDGES')
        bm.normal_update()
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(0)<radians(45)
        if index==0:
            grip()
            # Close the rear-facing shell and add shallow receiver rails.
            box((.001,0,.231),(.763,.078,.115),1,.006)
            for s in (-1,1):
                box((-.001,.044*s,.275),(.724,.008,.009),3,.002)
                lathe((-.335,.044*s,.214),(0,s,0),[(0,.013,1),(.004,.014,2),(.006,.011,3),
                      (.007,.008,2)],16)
                lathe((.128,s*.016,.007),(0,s,0),[(0,.045,1),(.005,.045,2),(.009,.037,3),
                      (.01,.029,1),(.028,.025,2),(.033,.021,3),(.033,.013,1)],24)
            box((.008,0,.104),(.733,.035,.104),1,.005)
            for s in (-1,1):
                for x in (-.308,-.063,.322):
                    lathe((x,.017*s,.115),(0,s,0),[(0,.009,1),(.002,.009,2),(.004,.006,3)],12)
        if index==3:
            box((-.787,0,.128),(.018,.052,.159),1,.008)
        if index==2:
            lathe((-.234,.114,.231),(0,1,0),[(0,.022,2),(.008,.022,3),(.012,.018,2),
                  (.013,.014,1)],24)
        if index==7:
            box((2.343,.002,.451),(.078,.106,.019),2,.005)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.context.view_layer.objects.active = obj
    if index==3:
        mod = obj.modifiers.new('Stock curvature','SUBSURF')
        mod.levels = 2
        mod.uv_smooth = 'NONE'
        mod.subdivision_type = 'SIMPLE'
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        cage = [v.co.copy() for v in evaluated.data.vertices]
        mod.subdivision_type = 'CATMULL_CLARK'
        bpy.ops.object.modifier_apply(modifier=mod.name)
        assert len(cage)==len(obj.data.vertices)
        for v,p in zip(obj.data.vertices,cage):
            delta = v.co-p
            v.co = p+delta*min(.92,.006/max(.000001,delta.length))
    if index==3:
        mod = obj.modifiers.new('Stock budget','DECIMATE')
        mod.ratio = .34
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if index not in (1,6):
        mod = obj.modifiers.new('Highlights','WEIGHTED_NORMAL')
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
print('MachineGun triangles',sum(len(o.data.loop_triangles) for o in objects))
for o in list(scene.objects):
    if o.type!='MESH':
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
