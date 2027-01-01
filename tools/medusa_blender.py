"""Local Medusa gun art pass. All coordinates remain in the original per-node frames."""
import bpy
import json
import sys
from math import cos,sin,pi
from mathutils import Vector,Matrix
sys.path.insert(0,str(folder.parents[1]/'tools'))
from medusa_maps import sheets
from weapon_studio import setup,pbr_material,finish,render_study

assets=json.loads((folder/'model.json').read_text())
legacy=globals().get('legacy',False)
if legacy:sheets={k:sheets[k] for k in ('Game','Tank')}
regions={name:(prefix,*tile) for prefix,group in sheets.items() for name,tile in group.items()}
scene,original,body=setup(folder,regions,'Nuke' if legacy else 'Medusa')
materials={'Game':body}
for prefix in sheets:
    if prefix=='Game':continue
    materials[prefix]=pbr_material(folder,prefix,prefix)
body_axis=Vector((3.133,1.9,0))
canisters={'ballon':(26,Vector((0,-.3205,0))),
           'bak':(26,Vector((.0025,-.0475,-.762))),
           'bak1&lod':(24,Vector((1.322,12.42,.59)))}

if legacy:canisters['polySurface4']=canisters['ballon']

def swatch(id,u,v):
    return ((3990+82*v)/4096,1-(70+id*800+630*u)/4096)

def surface(name,idx):
    # Only round true circular features. Keep the angular action panel and grips.
    lo,hi=min(idx),max(idx)
    if legacy and name=='obj4':return 0,Vector(),9
    if name in canisters:
        start,center=canisters[name]
        if start<=lo and hi<start+50:return 2,center,5
    if name=='flame_txt':
        if hi<42 or 273<=lo<=hi<312:return 2,body_axis,6
        if 362<=lo<=hi<398:return 0,Vector((0,-1.9,15.02)),5
        if 60<=lo<=hi<76:return 2,Vector((3.133,.51,30.31)),5
    if name=='item1&lod' and (22<=lo<=hi<30 or 130<=lo<=hi<138 or 151<=lo<=hi<159):
        return 2,Vector((-1.164,9.326,0)),5
    return None

def tessellate(profile,points,uv,emit):
    # Evaluate each corner in its original UV island. Project interpolated
    # radii back onto the curved surface, also for triangular end fans.
    axis,center,n=profile
    def radial(p):
        r=p-center
        if center.z>30:r.y+=.296*r.z  # Canted lower rail.
        r[axis]=0
        return r
    radii=Vector([radial(v).length for v in points])
    directions=[radial(v).normalized() for v in points if radial(v).length>.012]
    limit=-.01 if center.length==0 else .56
    if any(a.dot(b)<limit for a in directions for b in directions):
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

def turned(center,profile,emit,n=48,axis=2):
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
    if name in canisters:
        # Raised seams register to the bands in meduza02, leaving the emblem clear.
        center=canisters[name][1]
        for z in (-.48,6.45):ridge(center,z,2.252,.245,2)
        ridge(center,-6.99,.63,.24,1,32)
        ridge(center,-7.42,.9,.16,2,32)
    if legacy and name=='obj4':
        # The legacy handle has only four vertices around each of five sections.
        for x,r,w in [(-5.60,.895,.077),(-5.2,.56,.14),(-1,.56,.14),(-.60,.895,.077)]:
            ridge(Vector(),x,r,w,3,36,0)
        for i in range(-4,5):
            ridge(Vector(),-3.1+.36*i,.896-.16*abs(.36*i),.054,1,32,0)
    if name!='flame_txt':return
    for z,r,w in [(-44.85,5.48,.89),(-37.45,5.14,.36),(-16.15,4.105,.48),
                  (-14.52,4.02,.66),(-6.07,1,.69),(1.6,1,.53),(31.21,1,.68),
                  (41.89,1,.35)]:
        ridge(body_axis,z,r,w)
    turned(body_axis,[(-44.93,5.35,0),(-45.42,5.39,1),(-45.57,5.42,2),
                      (-45.63,5.49,2),(-45.56,5.54,1),(-45.35,5.54,1),
                      (-45.28,5.45,2)],emit,64)
    for x in (1.35,4.9):
        ridge(Vector((0,-1.9,15.02)),x,1.688,.19,1,40,0)
    # Follow the three recessed strips in the painted shroud.
    for u in (327.5,338,349):
        theta=pi/2+(u-332)*2*pi/114
        def slot(i,level):
            a=pi*(i%9)/8+pi*(i//9)
            span,h=[(.49,-.045),(.465,.065),(.39,.085),(.315,.045),(.292,.012)][level]
            z=-24.7+(3.87 if i<9 else -3.87)+sin(a)*span
            r=4+(-14.08-z)/21+h
            t=theta+cos(a)*span/r
            return body_axis+Vector((cos(t)*r,sin(t)*r,z))
        for i in range(18):
            j=(i+1)%18
            for k,finish_id in enumerate((1,2,1,0)):
                emit([slot(i,k),slot(j,k),slot(j,k+1),slot(i,k+1)],
                     [swatch(finish_id,s,v) for s,v in [(0,0),(1,0),(1,1),(0,1)]])
    # Domed fasteners on the original straps.
    for z in (16.97,22.68):
        for x,y,nx,ny in [(3.54,6.33,-.81,.59),(3.019,4.25,-.98,-.21)]:
            center=Vector((x,y,z))
            axis=Vector((nx,ny,0)).normalized()
            tangent=Vector((-axis.y,axis.x,0))
            section=[(-.27,.29,0),(.03,.29,0),(.105,.252,2),(.13,.21,1),
                     (.13,.13,1),(.081,.095,0),(.08,.001,0)]
            def stud(a,k):
                h,r,_=section[k]
                return center+h*axis+r*(cos(a)*tangent+Vector((0,0,sin(a))))
            for k in range(1,len(section)):
                for j in range(20):
                    patch=[(j,k-1),(j+1,k-1),(j+1,k),(j,k)]
                    emit([stud(i*pi/10,t) for i,t in patch],
                         [swatch(section[k][2],i/20,t-k+1) for i,t in patch])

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
        prefix,x,y,size,_=regions[tex]
        idx,t=zip(*f['corners'])
        points=[coords[i] for i in idx]
        raw=[p['uv'][i] for i in t]
        if detail:
            st=[Vector(((x+8+u*(size-16))/4096,1-(y+8+v*(size-16))/4096)) for u,v in raw]
            profile=surface(name,idx)
            if profile:
                tessellate(profile,points,st,lambda v,t:add(v,t,materials[prefix]))
            else:add(points,st,materials[prefix])
        else:add(points,[(u,1-v) for u,v in raw],original[tex])
    if detail:detail_mesh(name,lambda points,uv:add(points,uv,mats[0]))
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
    if detail:
        width=.0013 if name=='flame_txt' or '&lod' in name else .003 if name in canisters else .009
        if legacy and name=="obj8":width=.024
        finish(obj,width=width,angle=40)
    return obj

def study(group,transforms,export=None):
    render_study(group,transforms,export,folder=folder,create=create,assets=assets,
                 focus=initial['ballon']@Vector((-2,-1,.6)),zoom=.37 if legacy else .45,reverse=True)

if '--quick' in sys.argv:
    scene.render.resolution_percentage=42
    scene.cycles.samples=4
if '--world-only' not in sys.argv:study('fp',initial)
for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
basis=Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))
if legacy and '--fp-only' not in sys.argv:
    for group,nodes in json.loads((folder/'bind.json').read_text()).items():
        transforms={}
        for name,node in nodes.items():
            local=Matrix([node['bind'][i:i+4] for i in range(0,16,4)]).transposed()
            transforms[name]=transforms.get(node.get('parent'),basis)@local
        # Both exports carry the same quarter-scale parent. Match the FP model units.
        scale=transforms[assets[group][0]['name']].to_scale().x
        study(group,{name:Matrix.Scale(1/scale,4)@t for name,t in transforms.items()},'SM_'+group.title())
elif '--fp-only' not in sys.argv:
    study('pickup',{p['name']:basis for p in assets['pickup']},'SM_Pickup')
    study('clip',{'bak':basis},'SM_Clip')
    study('ammo',{'ammo1&lod':basis@Matrix.Scale(10,4)},'SM_Ammo')
