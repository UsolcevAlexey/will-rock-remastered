"""Local Blender 4.5 close-up review of the animated Colt parts."""
import bpy
from pathlib import Path
from mathutils import Vector
from math import pi, sin, cos

root = Path(__file__).resolve().parents[1]
folder = root/'build/weapon72'
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'build/pistol53/Parts.blend'),load_ui=False)
scene = bpy.context.scene
parts = [o for o in scene.objects if o.type=='MESH']
mat = parts[0].data.materials[0]
nodes = mat.node_tree.nodes
links = mat.node_tree.links
shader = nodes.get("Principled BSDF")
def texture(key):
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(root/('build/pistol49/Game'+key+'.tga')))
    if key:
        node.image.colorspace_settings.name = 'Non-Color'
    return node.outputs[0]
links.new(texture(''),shader.inputs['Base Color'])
split = nodes.new("ShaderNodeSeparateColor")
links.new(texture('_ORM'),split.inputs[0])
links.new(split.outputs[1],shader.inputs['Roughness'])
links.new(split.outputs[2],shader.inputs['Metallic'])
normal = nodes.new("ShaderNodeNormalMap")
links.new(texture('_N'),normal.inputs[1])
links.new(normal.outputs[0],shader.inputs['Normal'])
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=960
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Slate")
scene.world.color=(.075,.095,.13)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def place(o,point,focus):
    o.location=point
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat('-Z','Y').to_euler()
for point,power,size in [((18,-26,40),22000,24),((15,18,24),16500,16),((36,12,4),6800,12)]:
    bpy.ops.object.light_add(type='AREA')
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.size=size
    place(lamp,point,(17,-2,9))
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.lens=64
place(cam,(50,22,17),(24,1.5,10.5))

def refine(obj):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    world = obj.matrix_world
    inv = world.inverted()
    uv = bm.loops.layers.uv.active
    # Both original end caps belong to the fixed frame. Trim inside the slide.
    plane = inv @ Vector((28.50,0,0))
    axis = world.to_3x3().transposed() @ Vector((1,0,0))
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                           plane_co=plane,plane_no=axis,clear_outer=True,dist=.0001)
    # Sample metal swatches on the existing Game atlas, retaining the FP material slot.
    swatches = [(251,75),(86,193),(145,53),(194,114),(184,148),(89,238)]
    def ring(y,z,n,profile):
        prev = []
        for x,r,tone in profile:
            row = [bm.verts.new(inv @ Vector((x,y+r*cos(2*pi*i/n),z+r*sin(2*pi*i/n))))
                   for i in range(n)] if r else [bm.verts.new(inv @ Vector((x,y,z)))]
            if prev:
                for i in range(n):
                    j = (i+1)%n
                    face = bm.faces.new([prev[i],prev[j]]+([row[j],row[i]] if r else row))
                    face.smooth = bool(r)
                    u,v = swatches[tone]
                    for loop,(du,dv) in zip(face.loops,[(0,0),(1,0),(1,1),(0,1)]):
                        loop[uv].uv = ((u*16+du)/4096,1-(v*16+dv)/4096)
            prev = row
    ring(-1.295,11.50,56,[
        (28.46,1.35,0),(28.62,1.35,1),(28.65,1.33,4),(28.66,1.26,2),
        (28.69,1.24,1),(29.02,1.24,3),(29.08,1.22,4),(29.12,1.17,5),
        (29.12,1.08,3),(29.10,1.06,2),(29.10,1.03,1),(29.12,1.01,4),
        (29.12,.85,3),(29.08,.80,5),(29.01,.77,2),(28.68,.77,0),(28.65,0,0)])
    ring(-1.39,8.37,40,[
        (28.46,.86,0),(28.65,.86,1),(28.69,.83,4),(28.70,.77,2),
        (29.02,.77,3),(29.09,.74,4),(29.12,.68,5),(29.12,.56,3),
        (29.08,.52,1),(29.08,.48,1),(29.10,.45,4),(29.10,0,2)])
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    assert len(obj.data.uv_layers)==1 and len(obj.data.materials)==1

def render(name):
    # The first-person exporter mirrors Y. Use that handedness in both views.
    from mathutils import Matrix
    mirror = Matrix.Diagonal((1,-1,1,1))
    original = [o.matrix_world.copy() for o in parts]
    for o,m in zip(parts,original):
        o.matrix_world = mirror @ m
    scene.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    for o,m in zip(parts,original):
        o.matrix_world=m
    bpy.context.view_layer.update()

render('before')
refine(scene.objects['obj19'])
render('after')
print("Triangles",sum(len(o.data.loop_triangles) for o in parts))
for o in list(scene.objects):
    if o.type in ('LIGHT','CAMERA'):
        bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
