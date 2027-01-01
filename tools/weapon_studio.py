"""Shared material, mesh cleanup and matched Cycles comparisons for local weapon studies."""
import bpy
import bmesh
import sys
from math import radians
from mathutils import Vector

def setup(folder,tiles,slot):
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
    return scene,original,pbr_material(folder,slot)


def pbr_material(folder,slot,prefix='Game'):
    pbr=bpy.data.materials.new(slot)
    pbr.use_nodes=True
    tree=pbr.node_tree
    bs=tree.nodes.get('Principled BSDF')
    def tex(name):
        n=tree.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(str(folder/(prefix+name+'.tga')))
        if name:n.image.colorspace_settings.name='Non-Color'
        return n.outputs['Color']
    tree.links.new(tex(''),bs.inputs['Base Color'])
    orm=tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(tex('_ORM'),orm.inputs[0])
    tree.links.new(orm.outputs[1],bs.inputs['Roughness'])
    tree.links.new(orm.outputs[2],bs.inputs['Metallic'])
    split=tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(tex('_N'),split.inputs[0])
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
    return pbr

def finish(obj,width=.0016,angle=32):
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    scale=max(obj.dimensions)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=scale*.000002)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=scale*.000001)
    # Treat separate hard-edged facets independently of the new smooth arcs.
    edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>radians(angle)
           and e.calc_length()>scale*.004]
    if edges:
        bmesh.ops.bevel(bm,geom=edges,offset=scale*width,segments=3,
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

def render_study(group,transforms,export,*,create,assets,folder,focus,zoom=.445,reverse=False):
    scene=bpy.context.scene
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
        if reverse and group=='pickup':
            views=[('',(-.5,1.6,.65))]
        if reverse and group=='fp':
            views=[('',(-.67,1.65,.72)),('-reverse',(.56,-1.6,.52))]
        if group=='fp':

            aim(cam,focus+Vector((-.38,1.6,.48))*size,focus)
            cam.data.ortho_scale=size*zoom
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
        # A source "&lod" suffix otherwise triggers Unreal's LOD group detector.
        bpy.context.object.name=export
        bpy.context.object.data.name=export
        bpy.ops.export_scene.fbx(filepath=str(folder/(export+'.fbx')),object_types={'MESH'},
                                 mesh_smooth_type='FACE',use_tspace=True,bake_anim=False,path_mode='STRIP')
        for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Parts.blend'))
