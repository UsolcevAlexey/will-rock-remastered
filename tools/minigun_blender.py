"""Visual-only studio study of the existing local Minigun78 game asset."""
import bpy
import json
from mathutils import Vector
from math import radians, sin, cos, pi, atan2

parts=json.loads((folder/'minigun.json').read_text())['parts']
flex={a['name']:a for a in data['limbs']}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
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

materials={4:material('Original diffuse','minigun.bmp'),5:material('Original accessory diffuse','minigun_ammo.bmp')}
objects=[]
for p in parts:
    name=p['name']
    if name in flex:
        points=[sum((initial[names[j]]@Vector(v)*k for j,k,v in infl),Vector())
                for infl in flex[name]['vertices']]
    else:
        points=[initial[name]@Vector(v) for v in p['positions']]
    m=bpy.data.meshes.new(name)
    m.from_pydata(points,[],[[v for v,t in f] for f in p['faces']])
    uv=m.uv_layers.new()
    for poly,corners in zip(m.polygons,p['faces']):
        for idx,(_,t) in zip(poly.loop_indices,corners):
            u,v=p['uv'][t]
            uv.data[idx].uv=(u,1-v)
    m.update()
    m.materials.append(materials[p['texture']])
    obj=bpy.data.objects.new(name,m)
    scene.collection.objects.link(obj)
    objects.append((obj,p['texture']))
    if name in flex:
        for i,infl in enumerate(flex[name]['vertices']):
            for j,w,_ in infl:
                if w>.00001:
                    joint="mng_visual_"+names[j]
                    group=obj.vertex_groups.get(joint) or obj.vertex_groups.new(name=joint)
                    group.add([i],w,'REPLACE')

pts=[v.co.copy() for obj,_ in objects for v in obj.data.vertices]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2
size=max(hi-lo)
axis=max(range(3),key=lambda i:(hi-lo)[i])
def aim(o,pos,target):
    o.location=pos
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()

for name,offset,power in [('Key',(1,-2,3),115),('Fill',(-2,1,2),80),('Rim',(2,2,2),155)]:
    light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'))
    scene.collection.objects.link(light)
    aim(light,center+Vector(offset)*size,center)
    light.data.energy=power*size*size
    light.data.shape='DISK'
    light.data.size=size*1.7
cam=bpy.data.objects.new('Studio camera',bpy.data.cameras.new('Studio camera'))
scene.collection.objects.link(cam)
cam.data.type='ORTHO'
cam.data.ortho_scale=size*1.45
cam.data.clip_end=size*20
scene.camera=cam
views=[('',(1.1,-1.7,.85)),('-reverse',(-.85,1.65,.75))]
if axis==1:
    views=[('',(1.7,-1.1,.85)),('-reverse',(-1.65,.85,.75))]
def render(stage):
    for suffix,direction in views:
        aim(cam,center+Vector(direction).normalized()*size*3.2,center)
        scene.render.filepath=str(folder/(stage+suffix+'.png'))
        bpy.ops.render.render(write_still=True)
render('before')

pbr=bpy.data.materials.new('Minigun')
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

def round_cluster(obj,src):
    """Interpolate original face UVs around the spinning part in its local frame."""
    points=[Vector(v) for v in src['positions']]
    assert len(points)==256
    faces=[]
    coords=[]
    vertices=[]
    def face(ids,uv):
        faces.append(ids)
        coords.append(uv)
    # Retain the source rear collar, fastener and the painted rear faces.
    keep={}
    for f in src['faces']:
        if all(i<16 or i>=208 or any(k+12<=i<k+24 for k in (16,136,160,184)) for i,t in f):
            for i,t in f:
                if i not in keep:
                    keep[i]=len(vertices)
                    vertices.append(points[i])
            face([keep[i] for i,t in f],[src['uv'][t] for i,t in f])
    # A raised lip and recessed dark face give each opening a visible edge.
    # Radii are relative to each original ring, including the narrower rear band.
    for first,n in [(k,8) for k in range(40,136,16)]+[(k,12) for k in (16,136,160,184)]:
        top=points[first:first+n]
        bottom=points[first+n:first+2*n]
        c=sum(top,Vector())/n
        length=c.z-bottom[0].z
        r=(top[0]-c).length
        theta=atan2(top[0].y-c.y,top[0].x-c.x)
        steps=n*4
        profile=([(1,.998),(.054,.998),(.045,.96),(.036,.96),(.029,1),
                  (.009,1),(0,.96),(0,.79),(.005,.73),(.034,.72),(.035,.01)]
                 if n==8 else [(1,.966),(.93,1),(.8,1),(.76,.99),(.24,.99),
                               (.2,1),(.07,1),(0,.966),(0,.937),(.07,.931),(.96,.931),(1,.966)])
        uv_edges=[]
        for i in range(n):
            a=first+i
            b=first+(i+1)%n
            corners={v:Vector(src['uv'][t]) for f in src['faces']
                     if all(v in (a,b,a+n,b+n) for v,t in f) for v,t in f}
            uv_edges.append([corners[v] for v in (a,b,a+n,b+n)])
        def sample(i,h):
            a,b,d,e=uv_edges[(i//4)%n]
            t=i%4/4
            return a.lerp(b,t).lerp(d.lerp(e,t),h)
        rows=[]
        for j,(h,rad) in enumerate(profile):
            row=[]
            for i in range(steps):
                a=theta-i*2*pi/steps
                row.append(len(vertices))
                vertices.append(c+Vector((r*rad*cos(a),r*rad*sin(a),-length*h)))
            if rows:
                for i in range(steps):
                    k=(i+1)%steps
                    f=[row[i],row[k],rows[-1][k],rows[-1][i]]
                    a,b,d,e=uv_edges[i//4]
                    t=(i%4+1)/4
                    def end(y):
                        return a.lerp(b,t).lerp(d.lerp(e,t),y)
                    uv=[sample(i,h),end(h),end(prev),sample(i,prev)]
                    if n==8 and j>=6:
                        key=[1,2,1,0,0][j-6]
                        uv=[((64+key*96+x)/512,(557+y)/512) for x,y in [(0,0),(24,0),(24,48),(0,48)]]
                    face(f,uv)
            rows.append(row)
            prev=h
    mesh=bpy.data.meshes.new('RoundedCluster')
    mesh.from_pydata([initial[obj.name]@p for p in vertices],[],faces)
    layer=mesh.uv_layers.new()
    for f,corners in zip(mesh.polygons,coords):
        for i,(u,v) in zip(f.loop_indices,corners):
            layer.data[i].uv=(u,1-v)
        f.use_smooth=True
    mesh.update()
    mesh.set_sharp_from_angle(angle=radians(52))
    assert not mesh.validate()
    obj.data=mesh


for obj,texture in objects:
    if obj.name=='obj3':
        round_cluster(obj,next(p for p in parts if p['name']==obj.name))
    # Remap only UV atlas locations. Retain original artwork and all source poses.
    for loop in obj.data.uv_layers.active.data:
        u,v=loop.uv
        loop.uv=(.75*u,1-.75*(1-v)) if texture==4 else (.75+.25*u,1-.5*(1-v))
    obj.data.materials.clear()
    obj.data.materials.append(pbr)
    if obj.name not in flex and obj.name!='obj3':
        # Cosmetic, bounded edge rounding of the existing mesh only.
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        dims=obj.dimensions
        width=max(.0001,min(size*.0023,max(dims)*.018))
        bevel=obj.modifiers.new('Visual edge rounding','BEVEL')
        bevel.width=width
        bevel.segments=3
        bevel.limit_method='ANGLE'
        bevel.angle_limit=radians(28)
        bevel.use_clamp_overlap=True
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        for p in obj.data.polygons:
            p.use_smooth=True
        obj.data.set_sharp_from_angle(angle=radians(55))
    else:
        for p in obj.data.polygons:p.use_smooth=True
    obj.data.update()
print('WR visual study triangles',sum(len(o.data.loop_triangles) for o,_ in objects))
render('after')
for obj in list(scene.objects):
    if obj.type!='MESH':bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
