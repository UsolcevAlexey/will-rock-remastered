"""ACD studio and FBX source. Retain source pivot names and bind-space tube weights."""
from math import pi, sin, cos
import json
import sys
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(folder.parents[1]/'tools'))
from acid_maps import tiles
from weapon_studio import setup, finish, render_study

assets=json.loads((folder/'model.json').read_text())
scene,original,metal=setup(folder,tiles,'Acid')
scene.cycles.transparent_max_bounces=24
hose=data['limbs'][0]
tank='pCylinder20_&trb_163'
planes=[p['name'] for p in assets['fp'] if p['name'].startswith('bubbles_')]

def solution(name,color,alpha,glow,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Alpha'].default_value=alpha
    shader.inputs['Emission Color'].default_value=(*color,1)
    shader.inputs['Emission Strength'].default_value=glow
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['IOR'].default_value=1.46
    return m

glass=solution('Glass',(.1,.24,.14),.12,0,.085)
liquid=solution('Liquid',(.006,.36,.001),.64,.52,.18)
tubing=solution('Tubing',(.024,.37,.008),.79,.34,.14)
source=original['acid_rifle1'].copy()
source.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.64

def bubbles(name,speed):
    mat=solution(name,(.41,1,.17),1,1.9,.16)
    tree=mat.node_tree
    sample=tree.nodes.new('ShaderNodeTexImage')
    sample.image=bpy.data.images.load(str(folder/'pwp_acd_bubbles.bmp'),check_existing=True)
    uv=tree.nodes.new('ShaderNodeTexCoord')
    offset=tree.nodes.new('ShaderNodeVectorMath')
    offset.operation='ADD'
    offset.inputs[1].driver_add('default_value',1).driver.expression=f'frame*{speed}/60'
    tree.links.new(uv.outputs['UV'],offset.inputs[0])
    tree.links.new(offset.outputs[0],sample.inputs[0])
    gain=tree.nodes.new('ShaderNodeMath')
    gain.operation='MULTIPLY'
    gain.inputs[1].default_value=10.
    tree.links.new(sample.outputs[0],gain.inputs[0])
    tree.links.new(gain.outputs[0],tree.nodes['Principled BSDF'].inputs['Alpha'])
    return mat

foam=[bubbles('BubblesSlow',-.43),bubbles('BubblesFast',-.89)]

def mapped(tex,u,v):
    if tex=='pwp_acd_bubbles':return (u,1-v)
    left,top,size=tiles[tex]
    return ((left+8+(size-16)*u)/4096,1-(top+8+(size-16)*v)/4096)

def swatch(k,s,t):
    return ((64+k*800+640*s)/4096,1-(3264+640*t)/4096)

# Local axes of the original shells. Keep the capsule clips' offset centers.
def axis_for(name):
    if name in ('pCylinder43','pCylinder47','pCylinder45','pCylinderShape44'):
        return 2,Vector((0,.145,0))
    if name in ('pCylinder23&nospec','pCylinder22',tank,'pCylinder35','pCylinder21&nospec','pCylinderShape33'):
        return 1,Vector()
    if name=='obj58&ds&lod':return 2,Vector((-.002,.897,0))
    if name in ('clip','tank1&lod','pCylinder31','pCylinder36','pCylinder46&ds_&nospec',
                'pCylinder48','pCylinder50','pCylinder49'):
        return 2,Vector()
    return None

def arc(points,uv,axis,emit):
    # Follow each original arc without interpolating UVs across islands.
    d,center=axis
    def radial(v):
        r=v-center
        r[d]=0
        return r
    vectors=[radial(p) for p in points]
    radii=[v.length for v in vectors]
    angles=[v.normalized() for v in vectors if v.length>.001]
    if any(a.dot(b)<.68 for a in angles for b in angles):
        # A flat disk fan may span the entire diameter. Fill its outer arcs.
        emit(points,uv)
        for k in range(3):
            j=(k+1)%3
            if not .68<vectors[k].normalized().dot(vectors[j].normalized())<.985:continue
            if abs(radii[k]-radii[j])>.001:continue
            prev=points[k]
            for step in range(1,5):
                t=step/4
                p=points[k].lerp(points[j],t)
                r=radial(p)
                p+=r.normalized()*(radii[k]-r.length)
                if step>1:
                    emit([points[k],prev,p],[uv[k],uv[k].lerp(uv[j],t-.25),uv[k].lerp(uv[j],t)])
                prev=p
        return
    n=4
    for i in range(n+1):
        row=[]
        for j in range(n-i+1):
            w=Vector((n-i-j,i,j))/n
            p=sum((points[k]*w[k] for k in range(3)),Vector())
            t=sum((uv[k]*w[k] for k in range(3)),Vector((0,0)))
            r=radial(p)
            if r.length>1.e-6:p+=r.normalized()*(w.dot(Vector(radii))-r.length)
            row.append((p,t))
        if i:
            for k in range(len(row)):
                emit(*zip(last[k],row[k],last[k+1]))
                if k:emit(*zip(last[k],row[k-1],row[k]))
        last=row

def fittings(name,emit):
    # Stepped profiles give the original seals and the metal ends separate highlights.
    def rim(axis,z,r,width,base=1,segments=48):
        def point(i,h,scale):
            a=i*2*pi/segments
            x,y=r*scale*cos(a),r*scale*sin(a)
            return Vector((x,y,z+h*width) if axis==2 else (x,z+h*width,-y))
        profile=[(-.5,.978,0),(-.5,1.012,0),(-.39,1.044,2),(-.31,1.052,base),
                 (.27,1.052,base),(.33,1.046,2),(.42,1.01,0),(.42,.975,0)]
        for j,(h,s,k) in enumerate(profile):
            if j:
                for i in range(segments):
                    corners=[(i,0),(i+1,0),(i+1,1),(i,1)]
                    emit([point(a,*(profile[j-1+t][:2])) for a,t in corners],
                         [swatch(k,a/segments,t) for a,t in corners])
    def band(z,r,h,finish):
        # The small glass-retaining lip and ferrules have their own bevels.
        rim(2,z,r,h,finish,40)
    if name=='pCylinder52':
        for x in (-.017,.017):
            for i in range(24):
                def pt(j,end):
                    a=j*pi/12
                    radius=.033 if end else .030
                    return Vector((x+end*.005,radius*cos(a),radius*sin(a)))
                strip=[(i,0),(i+1,0),(i+1,1),(i,1)]
                emit([pt(j,t) for j,t in strip],[swatch(2,j/24,t) for j,t in strip])
    if name=='pCylinderShape33':
        rim(1,-.028,.131,.022)
        rim(1,.03,.131,.018,0)
    if name=='pCylinder22':rim(1,.004,.1415,.024)
    if name=='pCylinder21&nospec':rim(1,-.001,.1415,.018)
    if name=='pCylinder23&nospec':
        for h in (-.107,.089):rim(1,h,.163,.024)
    if name in ('clip','tank1&lod'):
        for h in (-.31,.338):rim(2,h,.138,.034,0)
    if name=='pCylinder31':
        for h in (-1.44,-1.318,.80,1.48):rim(2,h,.072,.054,1,32)
    if name=='pCylinder50':
        band(.033,.078,.014,2)
        band(-.03,.078,.01,1)
        # Bezel and recessed inner edge around the painted pressure scale.
        for j,(z,r,k) in enumerate([(.034,.079,1),(.041,.078,2),(.042,.073,1),
                                    (.041,.068,2),(.037,.067,0)]):
            if j:
                for i in range(48):
                    strip=[(i,0),(i+1,0),(i+1,1),(i,1)]
                    emit([Vector((cos(a*pi/24)*rad,sin(a*pi/24)*rad,h))
                          for a,t in strip for h,rad in [((pz,pr),(z,r))[t]]],
                         [swatch(k,a/48,t) for a,t in strip])
            pz,pr=z,r
    if name=='pCylinder46&ds_&nospec':
        for h in (-.364,.364):rim(2,h,.296,.05)
        # Follow the angled markings of the stamped jacket in cylindrical UV space.
        for i in range(10):
            for y in (456,478,500):
                angle=2*pi*(1+(322-18-32*i)/32)/10
                z=(y-435)*.791/89-.3955
                def point(j,t):
                    a=pi*(j%6)/5+pi*(j//6)-pi/2
                    s,radius=[(1,.294),(1,.301),(.83,.303),(.73,.298)][t]
                    u=(.038*cos(a)+(.034 if j<6 else -.034))*s
                    v=.038*sin(a)*s
                    phi=angle+(u-v)*.707/.296
                    return Vector((radius*cos(phi),radius*sin(phi),z+(u+v)*.707))
                for j in range(12):
                    nxt=(j+1)%12
                    for t,k in enumerate((1,2,0)):
                        emit([point(j,t),point(nxt,t),point(nxt,t+1),point(j,t+1)],
                             [swatch(k,x,y0) for x,y0 in ((0,0),(1,0),(1,1),(0,1))])
    if name=='pCylinder49':
        for h in (-.395,.39):rim(2,h,.0543,.042,0,32)

def create(p,transform,detail):
    name=p['name']
    flex=name==hose['name']
    plane=name in planes
    materials=[]
    points=[]
    faces=[]
    slots=[]
    texcoords=[]
    def emit(vertices,uv,mat=metal):
        if mat not in materials:materials.append(mat)
        slots.append(materials.index(mat))
        faces.append(list(range(len(points),len(points)+len(vertices))))
        points.extend(vertices)
        texcoords.append(uv)
    if flex:
        src=[sum((initial[names[i]]@Vector(v)*w for i,w,v in influences),Vector())
             for influences in hose['vertices']]
        transform=Matrix.Identity(4)
    else:src=[Vector(v) for v in p['positions']]
    for face in p['faces']:
        tex=face['tex']
        idx,t=zip(*face['corners'])
        raw=[p['uv'][j] for j in t]
        uv=[Vector(mapped(tex,u,v) if detail else (u,1-v)) for u,v in raw]
        verts=[src[i] for i in idx]
        if plane:
            mat=foam[planes.index(name)]
        elif name==tank or flex:
            mat=(tubing if flex else liquid) if detail else source
        else:
            mat=metal if detail else original[tex]
        if detail and axis_for(name):
            arc(verts,uv,axis_for(name),lambda v,t:emit(v,t,mat))
            if name==tank:
                outer=[Vector((v.x*1.025,v.y,v.z*1.025)) for v in verts]
                arc(outer,uv,axis_for(name),lambda v,t:emit(v,t,glass))
        else:emit(verts,uv,mat)
    if detail:fittings(name,emit)
    if flex:
        points=src
        faces=[[i for i,t in f['corners']] for f in p['faces']]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([transform@v for v in points],[],faces)
    layer=mesh.uv_layers.new()
    for m in materials:mesh.materials.append(m)
    for poly,corners,slot in zip(mesh.polygons,texcoords,slots):
        poly.material_index=slot
        for i,co in zip(poly.loop_indices,corners):layer.data[i].uv=co
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    if flex:
        for i,influences in enumerate(hose['vertices']):
            for j,w,_ in influences:
                if w<=.00001:continue
                group='hose_'+names[j]
                g=obj.vertex_groups.get(group) or obj.vertex_groups.new(name=group)
                g.add([i],w,'REPLACE')
        if detail:
            bpy.context.view_layer.objects.active=obj
            sub=obj.modifiers.new('Soft tubing','SUBSURF')
            sub.levels=2
            sub.uv_smooth='NONE'
            bpy.ops.object.modifier_apply(modifier=sub.name)
            bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
            bpy.ops.object.vertex_group_normalize_all(lock_active=False)
            for poly in mesh.polygons:poly.use_smooth=True
    elif detail and not plane:
        finish(obj,width=.002 if axis_for(name) else .009,angle=46 if axis_for(name) else 31)
    return obj

def study(group,transforms,export=None):
    render_study(group,transforms,export,create=create,assets=assets,folder=folder,
                 focus=initial['pCylinder20_&trb_163']@Vector((0,.145,0))+Vector((-.8,-.5,2)),
                 zoom=.455,reverse=True)

if '--world-only' not in sys.argv:study('fp',initial)
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
basis=Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))
study('pickup',{p['name']:basis@Matrix.Scale(10.74,4) for p in assets['pickup']},'SM_Pickup')
study('ammo',{'tank1&lod':basis@Matrix.Scale(10.74,4)},'SM_Ammo')
