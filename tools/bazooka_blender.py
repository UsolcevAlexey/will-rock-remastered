"""Build local Bazooka79 art in the animated model's original coordinate frames."""
import bpy
import bmesh
import json
import sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
sys.path.insert(0,str(folder.parents[1]/'tools'))
from bazooka_maps import tiles

assets=json.loads((folder/'model.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.scale_length=.01
scene.render.engine='CYCLES'
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.render.resolution_x=1680
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Slate')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.065,.09,.13,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=1.1

def material(name,file):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    t=m.node_tree
    tx=t.nodes.new('ShaderNodeTexImage')
    tx.image=bpy.data.images.load(str(folder/file))
    t.links.new(tx.outputs['Color'],t.nodes.get('Principled BSDF').inputs['Base Color'])
    t.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.7
    return m


original={k:material('Source '+k,k+'.bmp') for k in tiles}
pbr=bpy.data.materials.new('Bazooka')
pbr.use_nodes=True
tree=pbr.node_tree
bs=tree.nodes.get('Principled BSDF')
def tex(name):
    n=tree.nodes.new('ShaderNodeTexImage')
    n.image=bpy.data.images.load(str(folder/(name+'.tga')))
    if name!='Game':n.image.colorspace_settings.name='Non-Color'
    return n.outputs['Color']
tree.links.new(tex('Game'),bs.inputs['Base Color'])
orm=tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('Game_ORM'),orm.inputs[0])
tree.links.new(orm.outputs[1],bs.inputs['Roughness'])
tree.links.new(orm.outputs[2],bs.inputs['Metallic'])
split=tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('Game_N'),split.inputs[0])
invert=tree.nodes.new('ShaderNodeMath')
invert.operation='SUBTRACT'
invert.inputs[0].default_value=1
tree.links.new(split.outputs[1],invert.inputs[1])
join=tree.nodes.new('ShaderNodeCombineColor')
tree.links.new(split.outputs[0],join.inputs[0])
tree.links.new(invert.outputs[0],join.inputs[1])
tree.links.new(split.outputs[2],join.inputs[2])
nm=tree.nodes.new('ShaderNodeNormalMap')
tree.links.new(join.outputs[0],nm.inputs['Color'])
tree.links.new(nm.outputs[0],bs.inputs['Normal'])


def mapped(tex,u,v):
    left,top,size=tiles[tex]
    return ((left+8+(size-16)*u)/4096,1-(top+8+(size-16)*v)/4096)

def create(p,transform,detail):
    name=p['name']
    coords=[Vector(v) for v in p['positions']]
    faces=[]
    uvs=[]
    slots=[]
    def face(idx,uv,slot=0):
        faces.append(idx)
        uvs.append(uv)
        slots.append(slot)
    for f in p['faces']:
        idx,texcoords=zip(*f['corners'])
        tex=f['tex']
        if detail and name=='obj6' and (158<=min(idx)<=202 or 229<=min(idx)<=245 or 286<=min(idx)<=311):
            continue
        uv=[p['uv'][i] for i in texcoords]
        corners=[mapped(tex,u,v) if detail else (u,1-v) for u,v in uv]
        if detail and curved(name,idx,coords,corners,face):continue
        face(idx,corners,list(tiles).index(tex))
    if detail:
        refine(name,coords,face)
    m=bpy.data.meshes.new(name)
    m.from_pydata([transform@v for v in coords],[],faces)
    uv=m.uv_layers.new()
    for mat in ([pbr] if detail else original.values()):
        m.materials.append(mat)
    for poly,corners,slot in zip(m.polygons,uvs,slots):
        poly.material_index=0 if detail else slot
        for i,co in zip(poly.loop_indices,corners):uv.data[i].uv=co
    m.update()
    obj=bpy.data.objects.new(name,m)
    scene.collection.objects.link(obj)
    if detail:
        finish(obj)
    return obj

def curved(name,idx,coords,uv,face):
    # Subdivide only the round regions. Interpolate face corners separately to
    # preserve painted seams and UV splits, then project onto the source arcs.
    axis=2
    origin=Vector()
    if name=='obj6' and min(idx)>=312:
        steps=4
    elif name=='item1&lod' and (max(idx)<82 or (min(idx)>=204 and max(idx)<282)):
        origin.y=19.994
        steps=6
    elif name in ('rocket','BULLET') and max(idx)<26:
        axis=2 if name=='rocket' else 1
        origin=coords[0].copy()
        steps=4
    else:
        return False
    def planar(pt):
        v=pt-origin
        v[axis]=0
        return v
    p=[coords[i] for i in idx]
    r=[planar(x).length for x in p]
    # Leave flat end plates unchanged.
    if max(x[axis] for x in p)-min(x[axis] for x in p)<.00001 and max(r)-min(r)<.001:
        return False
    rows=[]
    for i in range(steps+1):
        row=[]
        for j in range(steps+1-i):
            w=Vector((steps-i-j,i,j))/steps
            pt=sum((p[k]*w[k] for k in range(3)),Vector())
            t=sum((Vector(uv[k])*w[k] for k in range(3)),Vector((0,0)))
            d=planar(pt)
            if d.length>1.e-7:
                pt+=d.normalized()*(w.dot(Vector(r))-d.length)
            row.append((len(coords),t))
            coords.append(pt)
        if rows:
            last=rows[-1]
            for k in range(len(row)):
                face(*zip(last[k],row[k],last[k+1]))
                if k>0:face(*zip(last[k],row[k-1],row[k]))
        rows.append(row)
    return True

def refine(name,coords,face):
    if name!='obj6':return
    def swatch(k,u,v):
        return ((64+k*800+640*u)/4096,1-(3284+640*v)/4096)
    def lathe(profile,point,texture=None,n=64):
        # Profile values are axial position, radius and finish of the preceding strip.
        rows=[]
        for j,(z,r,k) in enumerate(profile):
            row=[]
            for i in range(n):
                a=2*pi*i/n
                row.append(len(coords))
                coords.append(Vector(point(z,r*cos(a),r*sin(a))))
            if rows:
                for i in range(n):
                    ii=(i+1)%n
                    uv=[texture(t/n,h) if k is None else swatch(k,t/n,q)
                        for t,h,q in [(i,prev,0),(i+1,prev,0),(i+1,z,1),(i,z,1)]]
                    face((rows[-1][i],rows[-1][ii],row[ii],row[i]),uv)
            rows.append(row)
            prev=z
    def stock(z,x,y):return (x,y,z)
    def wrap(a):
        return abs(((a-.25+.5)%1)-.5)*2
    def art(x,y):return mapped('w_gran_t',x/512,y/512)
    # The original first-person surface omits several backs of the shells.
    # Wrap the source halves around the complete contour, including the rear lip.
    lathe([(-1.084,.317,0),(-1.056,.333,1),(-.071,.333,None),(-.052,.337,2),
           (-.034,.337,1),(0,.33,0)],stock,lambda a,z:art(208-126*z,133+102*wrap(a)))
    lathe([(0,.324,0),(0,.405,4),(.007,.415,2),(.004,.433,3),(.018,.455,3),
           (.038,.462,3),(5.307,.462,None),(5.334,.453,1)],stock,
           lambda a,z:art(512*(1-z/5.334),127*wrap(a)))
    lathe([(2.143,.458,0),(2.143,.505,4),(2.154,.521,2),(2.18,.529,3),
           (3.847,.529,None),(3.874,.523,3),(3.884,.51,2),(3.884,.458,4)],stock,
           lambda a,z:art(306-167*(z-2.143)/1.741,127*wrap(a)))
    # Concentric turned lips and the thin dark join line on the painted tube.
    for z,r in [(2.049,.462),(3.936,.462),(5.31,.462),(10.665,.622)]:
        lathe([(z-.04,r-.009,0),(z-.034,r+.005,4),(z-.026,r+.012,3),
               (z+.012,r+.012,3),(z+.018,r+.009,2),(z+.026,r+.005,4),
               (z+.032,r-.005,4)],stock)
    lathe([(10.697,.615,0),(10.717,.608,3),(10.722,.593,2),(10.722,.47,3),
           (10.712,.453,1),(10.685,.45,0)],stock)
    # Oval wood handle follows the sloping centerline of the old grip.
    def grip(h,x,y):return (.138*x,-1.746+1.169*h,2.052+.115*h-.215*y)
    lathe([(0,.85,0),(.009,.95,1),(.03,.99,1),(.055,1,4),(.94,1,None),
           (.96,1.01,4),(.98,1.01,1),(1,.98,1)],grip,
          lambda a,h:art(196+43*wrap(a),384-106*h),40)
    # Raised dividers along the rows of painted cooling slots.
    for sign in [-1,1]:
        for deg in (23,67.5):
            for z in [2.143+(306-u)*1.741/167 for u in (186,200,214,227,240,253,266)]:
                a=radians(deg)
                def rib(h,x,y):
                    return (sign*(cos(a+h)*(.527+sign*x)),sin(a+h)*(.527+sign*x),z+y)
                lathe([(-.102,.007,1),(-.09,.014,1),(.09,.014,1),(.102,.007,1)],rib,n=8)
    # Small relief disks on the sight blocks follow the painted screw locations.
    for y,z in [(.17,1.025),(.17,1.281),(.345,4.496),(.142,4.496)]:
        x=.45 if z<2 else .456
        lathe([(x-.004,.084,0),(x+.01,.081,1),(x+.018,.065,2),
               (x+.019,.048,1),(x+.013,.039,0),(x+.013,.001,0)],
              lambda h,u,v:(h,y+u,z+v),n=20)

def finish(obj):
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    scale=max(obj.dimensions)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=scale*.000002)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=scale*.000001)
    # Treat separate hard-edged facets independently of the new smooth arcs.
    edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>radians(32)
           and e.calc_length()>scale*.004]
    if edges:
        bmesh.ops.bevel(bm,geom=edges,offset=scale*.0016,segments=3,
                        affect='EDGES',clamp_overlap=True,loop_slide=True)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=scale*.00001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    thin=[f for f in bm.faces if f.calc_area()<scale*scale*1.e-10]
    if thin:bmesh.ops.delete(bm,geom=thin,context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    # Some old UV triangles and new bevel strips collapse onto a line.
    # Give those corners a small footprint within the same patch so MikkTSpace
    # can calculate a finite tangent without losing the painted base color.
    uv=mesh.uv_layers.active.data
    repaired=0
    for p in mesh.polygons:
        p.use_smooth=True
        i,j,k=p.loop_indices
        a,b,c=[uv[l].uv.copy() for l in (i,j,k)]
        if abs((b-a).cross(c-a))<1.e-8:
            edge=max(((i,j,k),(j,k,i),(k,i,j)),key=lambda t:(uv[t[1]].uv-uv[t[0]].uv).length)
            i,j,k=edge
            d=uv[j].uv-uv[i].uv
            if d.length<.0003:
                d=Vector((.0004,0))
                uv[j].uv=uv[i].uv+d
            uv[k].uv+=Vector((-d.y,d.x)).normalized()*.0004
            repaired+=1
    print('WR restored UV area',obj.name,repaired,flush=True)
    mesh.set_sharp_from_angle(angle=radians(42))
    bpy.context.view_layer.objects.active=obj
    normals=obj.modifiers.new('Broad flat panel normals','WEIGHTED_NORMAL')
    normals.keep_sharp=True
    bpy.ops.object.modifier_apply(modifier=normals.name)

def aim(obj,pos,target):
    obj.location=pos
    obj.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler()

def study(group,transforms,export=None):
    def generate(detail):
        return [create(p,transforms[p['name']],detail) for p in assets[group]]
    objects=generate(False)
    pts=[v.co.copy() for o in objects for v in o.data.vertices]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    center=(lo+hi)/2
    size=max(hi-lo)
    print('WR bounds',group,lo,hi,flush=True)
    for o in objects:print('WR part',o.name,o.dimensions,flush=True)
    for name,offset,power in [('Key',(.5,-2,3),103),('Fill',(-2,1,1),64),('Rim',(1,2,1.5),145)]:
        light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'))
        scene.collection.objects.link(light)
        aim(light,center+Vector(offset)*size,center)
        light.data.energy=power*size*size
        light.data.shape='DISK'
        light.data.size=size*1.45
    cam=bpy.data.objects.new('Studio camera',bpy.data.cameras.new('Studio camera'))
    scene.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_end=size*20
    scene.camera=cam
    def render(stage):
        views=[('',(.56,-1.6,.52)),('-reverse',(-.6,1.6,.61))] if group=='fp' else [('',(.55,-1.6,.44))]
        if group=='fp':
            focus=initial['obj6']@Vector((0,-.34,2.6))
            aim(cam,focus+Vector((-.38,1.6,.48))*size,focus)
            cam.data.ortho_scale=size*.445
            scene.render.filepath=str(folder/(stage+'-detail.png'))
            bpy.ops.render.render(write_still=True)
            if '--closeup' in sys.argv:return
        for suffix,direction in views:
            aim(cam,center+Vector(direction).normalized()*size*3.2,center)
            bpy.context.view_layer.update()
            points=[cam.matrix_world.inverted()@p for p in pts]
            span=[max(v[i] for v in points)-min(v[i] for v in points) for i in range(2)]
            cam.data.ortho_scale=1.13*max(span[0],span[1]*1680/900)
            for i in range(2):
                shift=(max(v[i] for v in points)+min(v[i] for v in points))*.5
                cam.location+=cam.rotation_euler.to_matrix().col[i]*shift
            prefix='' if group=='fp' else group+'-'
            scene.render.filepath=str(folder/(prefix+stage+suffix+'.png'))
            bpy.ops.render.render(write_still=True)
    render('before')
    for o in objects:bpy.data.objects.remove(o,do_unlink=True)
    objects=generate(True)
    print('WR detail',group,sum(len(o.data.loop_triangles) for o in objects),flush=True)
    render('after')
    if '--closeup' in sys.argv:raise SystemExit(0)
    for o in list(scene.objects):
        if o.type!='MESH':
            bpy.data.objects.remove(o,do_unlink=True)
    if export:
        bpy.ops.object.select_all(action='SELECT')
        bpy.context.view_layer.objects.active=objects[0]
        if len(objects)>1:bpy.ops.object.join()
        bpy.ops.export_scene.fbx(filepath=str(folder/(export+'.fbx')),object_types={'MESH'},
                                 mesh_smooth_type='FACE',use_tspace=True,bake_anim=False,path_mode='STRIP')
        for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))

study('fp',initial)
# World meshes are separate from the FP rig. Rotate each into the studio basis.
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
basis=Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))
study('pickup',{'item1&lod':basis},'SM_Pickup')
study('ammo',{p['name']:basis@Matrix.Scale(100,4) for p in assets['ammo']},'SM_Ammo')
# Normalize the freestanding projectile to the matching in-hand study length.
distance=lambda vs:max((u-v).length for u in vs for v in vs)
length=distance([initial['rocket']@Vector(v) for v in assets['fp'][2]['positions']])
ratio=length/distance([Vector(v) for v in assets['projectile'][0]['positions']])
study('projectile',{'BULLET':basis@Matrix.Rotation(-pi/2,4,'X')@Matrix.Scale(ratio,4)},'SM_Projectile')
