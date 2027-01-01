"""Local Atomic gun art pass. All coordinates remain in the original per-node frames."""
import bpy
import json
import sys
from math import cos,sin,pi
from mathutils import Vector,Matrix
sys.path.insert(0,str(folder.parents[1]/'tools'))
from atomic_maps import sheets,size
from weapon_studio import setup,pbr_material,finish,render_study

assets=json.loads((folder/'model.json').read_text())
regions=sheets
scene,original,body=setup(folder,regions,'Atomic')
materials={'Game':body}
for prefix in ('Ammo','World'):
    materials[prefix]=pbr_material(folder,prefix,prefix)

hidden={b['name'] for b in data['bones'] if 'visible' in b and not b['visible'][0][0]}
heads={'rocket01','rocket02','rocket03','rocket04','pCylinder67','head'}
housing=Vector((.052,.583,0))

def surface(name,idx,coords):
    # Isolate revolved surfaces. Do not smooth the four-way cartridge or the fins.
    lo,hi=min(idx),max(idx)
    if name=='polySurface5' and hi<20:return housing,4
    if name in heads:return Vector(),4
    if name in ('pCylinder32','pCylinder59','pCylinderShape60','pCylinderShape71',
                'pCylinder61','pCylinder62','pCylinder52','pCylinder54','pCylinder55'):
        return Vector(),5 if name=='pCylinder32' else 3
    if name.startswith('pCylinderShape8') or name in ('body','pCylinderShape51'):
        return Vector(),4
    if name=='Atomicgun_item&lod':
        if 154<=lo<=hi<166:return Vector((.03,1.60,0)),6
        if 166<=lo<=hi<184:return Vector((0,1.77,0)),6
        for tip in (277,321,365,409):
            if tip-15<=lo<=hi<=tip:return coords[tip],6
    if name=='ammo1&lod':
        for tip in (94,143,192,241):
            if tip-30<=lo<=hi<=tip:return coords[tip],3
    return None

def tessellate(profile,points,uv,emit):
    # Recover circular sections in the plane perpendicular to the original axis.
    center,n=profile
    axis=Vector((0,.532,.847)).normalized() if center.z>.7 else Vector((0,0,1))
    def radial(p):
        d=p-center
        return d-axis*d.dot(axis)
    radii=Vector([radial(v).length for v in points])
    directions=[radial(v).normalized() for v in points if radial(v).length>.012]
    if any(a.dot(b)<.25 for a in directions for b in directions):
        emit(points,uv)
        return
    for i in range(n+1):
        row=[]
        for j in range(n-i+1):
            w=Vector((n-i-j,i,j))/n
            p=sum((points[k]*w[k] for k in range(3)),Vector())
            st=sum((uv[k]*w[k] for k in range(3)),Vector((0,0)))
            r=radial(p)
            if r.length>.00001:p+=r.normalized()*(radii.dot(w)-r.length)
            row.append((p,st))
        if i:
            for k in range(len(row)):
                emit(*zip(last[k],row[k],last[k+1]))
                if k:emit(*zip(last[k],row[k-1],row[k]))
        last=row

def swatch(id,u,v):
    return ((3990+82*v)/4096,1-(70+id*800+630*u)/4096)

def turned(center,profile,emit,n=36,axis=2):
    def point(a,z,r):
        x,y=cos(a*2*pi/n)*r,sin(a*2*pi/n)*r
        return center+Vector((x,y,z) if axis==2 else (z,x,y))
    for j,(z,r,k) in enumerate(profile):
        if not j:continue
        for i in range(n):
            corners=[(i,0),(i+1,0),(i+1,1),(i,1)]
            emit([point(a,*profile[j-1+t][:2]) for a,t in corners],
                 [swatch(k,a/n,t) for a,t in corners])

def detail_mesh(name,emit):
    def ridge(c,z,r,width,metal=1,n=48,axis=2):
        section=[(-.5,-.35,0),(-.49,.03,0),(-.37,.19,metal),(-.27,.23,2),
                 (.24,.23,metal),(.37,.19,2),(.46,.045,1),(.48,-.35,0)]
        turned(c,[(z+h*width,r+dr*width,k) for h,dr,k in section],emit,n,axis)
    c=Vector()
    if name=='pCylinder32':
        # Rolled lips on the outside and visible inner liner of the forward housing.
        for z,w in [(-1.12,.10),(-.94,.049),(.88,.056),(1.10,.11)]:
            ridge(c,z,.886,w,1,56)
        for z in (-1.105,1.105):
            turned(c,[(z-.04,.741,0),(z-.02,.713,1),(z+.02,.713,2),(z+.04,.741,0)],emit,56)
    if name=='polySurface5':
        for z in (-1.91,-.54):ridge(housing,z,.384,.084)
    if name=='pCylinderShape60':
        for z in (-.79,.76):ridge(c,z,.287,.067,2)
    if name=='pCylinder59':
        ridge(c,.18,.406,.093,1)
        ridge(c,-.02,.404,.037,2)
    if name in heads:
        shift=-.893 if name=='head' else 0
        for z,r,w,k in [(-.042,.273,.022,2),(.19,.273,.021,1),(.534,.122,.027,1)]:
            ridge(c,z+shift,r,w,k,28)
    if name in ('clip','pCube27'):
        for sign in (-1,1):
            for i in range(4):
                a=i*pi/2
                pos=Vector((.418*cos(a),.418*sin(a),0))
                profile=[(.246,.068,0),(.266,.062,1),(.278,.05,2),(.279,.024,1),(.264,.016,0),(.264,.002,0)]
                turned(pos,[(z*sign,r,k) for z,r,k in profile[::sign]],emit,16)
    if name=='Atomicgun_item&lod':
        for z in (-8.34,-6.20):ridge(Vector((0,1.77,0)),z,.92,.097)

def panel_details(part,coords,emit):
    # Reproject the painted fasteners and vent from the source UVs to their own
    # moving plates. A reused island may carry hardware on more than one face.
    name=part['name']
    marks={'pCubeShape5':[(25,486),(70,487),(280,487),(350,483),(370,500)],
           'pCubeShape6':[(25,486),(70,487),(280,487)],
           'pCube21':[(23,451),(248,453)],'pCube10':[(396,200),(421,161),(422,171)],
           'polySurface5':[(10,19),(10,69)],'cube1':[(271,87),(271,143)]}
    for key in ('pCube14','pCube15','pCube20'):marks[key]=[(6,355),(43,355)]
    if name not in marks and name!='pCube19':return
    for f in part['faces']:
        idx,uv=zip(*f['corners'])
        a,b,c=[coords[i] for i in idx]
        normal=(b-a).cross(c-a).normalized()
        origin,s,t=[512*Vector(part['uv'][i]) for i in uv]
        mat=Matrix((s-origin,t-origin)).transposed()
        if abs(mat.determinant())<1:continue
        inv=mat.inverted()
        def point(u,v,h=0):
            x,y=inv@(Vector((u,v))-origin)
            return a+(b-a)*x+(c-a)*y+normal*h
        if name=='pCube19' and idx==(10,9,8):
            def slat(u0,v0,u1,v1,h):
                profile=[(-.018,0,0),(.004,0,0),(h,.46,1),(h,.84,2)]
                last=None
                for z,d,k in profile:
                    rim=[point(u,v,z) for u,v in [(u0+d,v0+d),(u1-d,v0+d),(u1-d,v1-d),(u0+d,v1-d)]]
                    if (rim[1]-rim[0]).cross(rim[2]-rim[0]).dot(normal)<0:rim.reverse()
                    st=[swatch(k,u,v) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
                    if last:
                        for j in range(4):
                            emit([last[j-1],last[j],rim[j],rim[j-1]],st)
                    last=rim
                emit(rim,[swatch(1,u,v) for u,v in [(0,0),(1,0),(1,1),(0,1)]])
            for y in (398,403,408,413):slat(177,y,243,y+2.4,.032)
            for x in (191,227):slat(x,397,x+2.4,416,.047)
        for u,v in marks.get(name,[]):
            x,y=inv@(Vector((u,v))-origin)
            if min(x,y,1-x-y)<0:continue
            pos=point(u,v)
            r=min(.088,max(.025,4*(point(u+1,v)-pos).length))
            orient=normal.to_track_quat('Z','Y')
            profile=[(-.37,1,0),(.05,1,0),(.16,.91,2),(.20,.72,1),
                     (.36,.62,2),(.36,.35,1),(.13,.32,0),(.12,.02,0)]
            turned(Vector(),[(z*r,rho*r,k) for z,rho,k in profile],
                   lambda pts,st:emit([pos+orient@p for p in pts],st),16)

def create(p,transform,detail):
    name=p['name']
    coords=[Vector(v) for v in p['positions']]
    verts,faces,uvs,slots,mats=[],[],[],[],[]
    def add(points,st,material):
        if material not in mats:mats.append(material)
        slots.append(mats.index(material))
        faces.append(list(range(len(verts),len(verts)+len(points))))
        verts.extend(points)
        uvs.append(st)
    for f in p['faces']:
        tex=f['tex']
        prefix,_=regions[tex]
        idx,t=zip(*f['corners'])
        points=[coords[i] for i in idx]
        raw=[p['uv'][i] for i in t]
        if detail:
            st=[Vector(((8+u*(size-16))/4096,1-(8+v*(size-16))/4096)) for u,v in raw]
            profile=surface(name,idx,coords)
            if profile:
                tessellate(profile,points,st,lambda v,t:add(v,t,materials[prefix]))
            else:add(points,st,materials[prefix])
        else:add(points,[(u,1-v) for u,v in raw],original[tex])
    if detail:
        trim=materials['World'] if name=='Atomicgun_item&lod' else mats[0]
        detail_mesh(name,lambda points,uv:add(points,uv,trim))
        panel_details(p,coords,lambda points,uv:add(points,uv,trim))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([transform@v for v in verts],[],faces)
    layer=mesh.uv_layers.new()
    for mat in mats:mesh.materials.append(mat)
    for face,uv,slot in zip(mesh.polygons,uvs,slots):
        face.material_index=slot
        for i,st in zip(face.loop_indices,uv):layer.data[i].uv=st
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.hide_render=name in hidden
    if detail:
        width=.0012 if '&lod' in name else .0024 if name in heads else .004
        finish(obj,width=width,angle=40)
    return obj

def study(group,transforms,export=None):
    render_study(group,transforms,export,folder=folder,create=create,assets=assets,
                 focus=initial['clip'].translation.lerp(initial['polySurface5'].translation,.45),zoom=.48,reverse=True)

if '--quick' in sys.argv:
    scene.render.resolution_percentage=42
    scene.cycles.samples=4
if '--world-only' not in sys.argv:study('fp',initial)
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
if '--fp-only' not in sys.argv:
    basis=Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))
    units=initial['polySurface5'].to_scale().x
    for group in ('pickup','ammo','projectile','clip'):
        study(group,{p['name']:basis@Matrix.Scale(units,4) for p in assets[group]},'SM_'+group.title())
