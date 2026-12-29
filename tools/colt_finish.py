"""Second Colt pass using the separate #72 local source."""
import bpy, bmesh
from mathutils import Vector
from pathlib import Path
from math import sin, cos, pi, radians
root = Path(__file__).resolve().parents[1]
folder = root/'build/colt87'
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'build/weapon72/Parts.blend'),load_ui=False)
scene = bpy.context.scene
parts = [o for o in scene.objects if o.type=='MESH']


def island(seed):
    group = {seed}
    queue = [seed]
    while queue:
        for edge in queue.pop().link_edges:
            for v in edge.verts:
                if v not in group:
                    group.add(v)
                    queue.append(v)
    return group


# Existing atlas samples, from blackened steel to polished highlights.
palette = [(251,75),(86,193),(145,53),(194,114),(184,148),(89,238)]


def face(points, tone, smooth=False):
    f = bm.faces.new(points)
    f.smooth = smooth
    u,v = palette[tone]
    for loop,(du,dv) in zip(f.loops,[(0,0),(1,0),(1,1),(0,1)]):
        loop[uv].uv = ((u*16+du)/4096,1-(v*16+dv)/4096)


def bead(path, half_width, tone):
    # Corner cutting in the side plane. The cross section retains a flat
    # bearing surface and rolled edges through the bend.
    p = list(map(Vector,path))
    for _ in range(3):
        p = [p[0]]+[a.lerp(b,t) for a,b in zip(p,p[1:]) for t in (.25,.75)]+[p[-1]]
    last = []
    for i,(x,z,r) in enumerate(p):
        d = p[min(i+1,len(p)-1)]-p[max(i-1,0)]
        normal = Vector((-d.y,0,d.x)).normalized()
        row = []
        for j in range(16):
            a = 2*pi*j/16
            def signed(t):
                return (1 if t>=0 else -1)*abs(t)**.45
            co = Vector((x,-1.67+half_width*signed(cos(a)),z))+normal*r*signed(sin(a))
            row.append(bm.verts.new(co))
        if last:
            for j in range(16):
                face([last[j-1],last[j],row[j],row[j-1]],tone,True)
        else:
            face(list(reversed(row)),tone)
        last = row
    face(last,tone)


def panel(x,z,y,w,h,side,lean,depth,tone):
    # Chamfered lozenge following the stock tilt of the milled panels.
    prev = []
    for dy,inset in [(-.045,0),(depth*.65,0),(depth,.042)]:
        row = []
        for sx,sz in [(-1,-1),(-1,1),(1,1),(1,-1)]:
            dz = sz*(h/2-inset)
            row.append(bm.verts.new((x+sx*(w/2-inset)+dz*lean,y+side*dy,z+dz)))
        if prev:
            for j in range(4):
                face([prev[j-1],prev[j],row[j],row[j-1]][::side],1 if not inset else tone+1)
        prev = row
    face(row[::side],tone)


def pin(x,y,z,r,side):
    prev = []
    for scale,dy,tone in [(1,-.12,1),(1,.028,1),(.89,.065,4),(.74,.065,3),(.70,.045,1),(.66,.076,4),(.51,.095,3)]:
        row = [bm.verts.new((x+r*scale*cos(i*pi/16),y+side*dy,z+r*scale*sin(i*pi/16))) for i in range(32)]
        if prev:
            for i in range(32):
                face([prev[i-1],prev[i],row[i],row[i-1]][::-side],tone,True)
        prev = row
    face(row[::-side],3)


def counterpart(seed, center):
    # Reuse the stock release silhouettes where only a dark imprint remains.
    verts = island(seed)
    faces = {f for v in verts for f in v.link_faces}
    mapped = {v:bm.verts.new((v.co.x,2*center-v.co.y,v.co.z)) for v in verts}
    for f in faces:
        face([mapped[v] for v in reversed(list(f.verts))],3 if abs(f.normal.y)>.94 else 2,f.smooth)


def refine(obj):
    global bm,uv
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    uv = bm.loops.layers.uv.active
    if obj.name=='obj19':
        # These indices refer exclusively to the #72 separated parts.
        guard,trigger = island(bm.verts[858]),island(bm.verts[773])
        assert (len(guard),len(trigger))==(137,85)
        counterpart(bm.verts[51],-1.72)
        bmesh.ops.delete(bm,geom=list(guard|trigger),context='VERTS')
        bead([(3.55,1.63,.24),(7.7,1.48,.22),(9.49,2.38,.29),
              (9.63,4.78,.32),(9.26,5.48,.55),(9.07,5.98,.93)],.69,3)
        bead([(5.55,5.98,.62),(5.59,4.32,.42),(6.16,3.32,.34),
              (7.02,2.72,.23),(7.34,2.61,.09)],.51,4)
        for side,y in [(1,.04),(-1,-3.50)]:
            pin(6.54,y,7.53,.39,side)
            panel(10.35,8.94,y,5.91,.20,side,.22,.11,3)
    if obj.name=='obj15':
        counterpart(bm.verts[386],-1.794)
        for start,y,length in [(1.86,.143,6.68),(16.08,.371,6.68)]:
            for j in range(9):
                panel(start+.29+(j+.5)*length/9,10.45,y,.48,1.76,1,.29,.135,3)
    if obj.name=='obj20_nospec':
        # Slight crown through the palm. Keep the two screw seats fixed.
        for v in bm.verts:
            x,y,z = v.co
            u = x-.295*z
            fade = max(0,1-(u/3.15)**2)*max(0,1-((z-1.25)/7.6)**2)
            v.co.y += (.115 if y>-1.7 else -.115)*fade
        bm.normal_update()
        for f in bm.faces:
            f.smooth = True
        for edge in bm.edges:
            edge.smooth = edge.is_manifold and edge.calc_face_angle(0)<radians(52)
    bm.normal_update()
    bm.transform(obj.matrix_world.inverted())
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    assert len(obj.data.uv_layers)==len(obj.data.materials)==1


def materials():
    import numpy as np
    # Keep atlas alignment and the original marks. TGA stores BGR, top origin.
    images = {}
    for suffix in ('','_ORM','_N'):
        raw = (root/('build/pistol49/Game'+suffix+'.tga')).read_bytes()
        assert raw[2]==2 and raw[16:18]==bytes([24,32])
        images[suffix] = np.frombuffer(raw,np.uint8,offset=18).reshape(4096,4096,3).copy()
    x = np.arange(4096,dtype=np.float32)[None,:]/4
    for start in range(0,4096,128):
        span = slice(start,start+128)
        y = np.arange(start,start+128,dtype=np.float32)[:,None]/4
        c,m,n = [a[span] for a in images.values()]
        wood = (y>665)&(x>784)&(x-.305*(y-760)>797)
        inlay = wood & (c[:,:,2]>129)
        blue = (x>650)&(y<366)
        def byte(t):
            return np.clip(t,0,255).astype('uint8')
        vein = np.sin(x*.71-y*.22+.87*np.sin(y*.08+x*.15))
        for i in range(3):
            tint = np.where(inlay,(.81,1.02,1.13)[i],(.82,.93,1.04)[i]+.052*vein)
            c[:,:,i] = byte(c[:,:,i]*np.where(wood,tint,np.where(blue,.89,.93)))
        m[:,:,0] = byte(np.where(wood,np.where(inlay,155,m[:,:,0]),m[:,:,0]*1.17))
        m[:,:,1] = byte(m[:,:,1]*np.where(wood,.91,np.where(blue,1.12,.93)))
        xy = (n[:,:,1:].astype(np.float32)-127.5)*np.where(wood,1.38,1.03)[:,:,None]
        length = np.sqrt(1+(xy**2).sum(2)/(127**2))
        n[:,:,1:] = byte(128+xy/length[:,:,None])
        n[:,:,0] = byte(128+127/length)
    # Flat tangent normals at shared metal swatches avoid repeating a
    # one-pixel scratch at every segment of the rounded guard.
    for u,v in palette:
        images['_N'][v*16-1:v*16+2,u*16-1:u*16+2] = (255,128,128)
    for suffix,a in images.items():
        name = 'Game'+suffix+'.tga'
        path = folder/name
        path.write_bytes(raw[:18]+a.tobytes())
        for node in parts[0].data.materials[0].node_tree.nodes:
            if node.type=='TEX_IMAGE' and Path(node.image.filepath).name==name:
                node.image.filepath=str(path)
                node.image.reload()


scene.render.resolution_x=1200
scene.render.resolution_y=800
scene.cycles.samples=24
scene.world.color=(.045,.060,.086)
def place(o,point,focus):
    o.location=point
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat('-Z','Y').to_euler()
for point,power,size in [((8,-24,36),17500,20),((-12,16,24),11500,15),((33,11,7),6100,14),((2,12,-14),1800,14)]:
    bpy.ops.object.light_add(type='AREA')
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.size=size
    place(lamp,point,(10,0,5))
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.lens=64
def render(name):
    place(cam,(42,70,21),(12.8,-1.7,3.8))
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    place(cam,(14,47,7),(3,-1.65,1.55))
    scene.render.filepath=str(folder/(name+'-grip.png'))
    bpy.ops.render.render(write_still=True)


render('before')
for obj in parts:
    if obj.name in ('obj15','obj19','obj20_nospec'):
        refine(obj)
materials()
render('after')
print("Triangles",sum(len(o.data.loop_triangles) for o in parts))
for o in list(scene.objects):
    if o.type in ('LIGHT','CAMERA'):
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
