"""Verify saved Atomic82 visual assets in a fresh UE5 editor session."""
import unreal as u
import json
from math import dist
from pathlib import Path


def get(name, base='/Game/Reference/Atomic82'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
materials={'Atomic':get('M_FP'),'Sleeves':get('M_Arm','/Game/Reference/FP53')}
materials['Ammo']=get('M_Ammo')
assert slots==materials,slots
source=json.loads((Path(__file__).resolve().parents[1]/'build/atomic82/arms.json').read_text())
visibility={b['name']:b['visible'] for b in source['bones'] if 'visible' in b and not b['name'].startswith('RUKA')}
assert len(visibility)==20 and len(source['clips'])==11
options=u.AnimPoseEvaluationOptions()
pose_lib=u.AnimPoseExtensions
shroud=next(b['pos'] for b in source['bones'] if b['name']=='pCylinder32')
travel=[]
for action in source['clips']:
    name,ms=action['name'],action['ms']
    frames=abs(action['stop']-action['start'])
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-frames)<.001,name
    seconds=clip.get_play_length()/clip.get_editor_property('rate_scale')
    assert abs(seconds-ms/1000)<.001,name
    u.log(f'WR clip {name} {seconds:.3f}s')
    for frame in range(frames+1):
        pose=pose_lib.get_anim_pose_at_frame(clip,frame,options)
        if frame==0:
            assert visibility.keys()<={str(b) for b in pose_lib.get_bone_names(pose)}
        key=action['start']+frame*(1 if action['stop']>action['start'] else -1)
        # Both bones were baked in the frame-zero mesh basis and have identical
        # rotation. Subtract the receiver motion to isolate the sliding shroud.
        def location(bone):
            t=pose_lib.get_bone_pose(pose,bone,u.AnimPoseSpaces.LOCAL).translation
            return t.x,t.y,t.z
        displacement=dist(location('pCylinder32'),location('polySurface5'))
        travel.append(displacement)
        assert abs(displacement-10.74*dist(shroud[0],shroud[key]))<.06,(name,frame,displacement)
        for bone,keys in visibility.items():
            transform=pose_lib.get_bone_pose(pose,bone,u.AnimPoseSpaces.LOCAL)
            assert (abs(transform.scale3d.x)>.001)==bool(keys[key][0]),(name,frame,bone,transform)
u.log(f'WR verified shroud travel {max(travel):.3f} cm and rocket visibility on all imported actions')
for name,extent,names in [('SM_Pickup',89.33,['World','Ammo']),('SM_Clip',6.51,['Ammo']),
                          ('SM_Ammo',15.91,['Ammo']),('SM_Projectile',13.01,['Ammo'])]:
    prop=get(name)
    assert isinstance(prop,u.StaticMesh)
    assigned={prop.get_material(i) for i in range(len(prop.get_editor_property('static_materials')))}
    assert assigned=={get('M_'+n) for n in names},(name,assigned)
    bounds=prop.get_bounds().box_extent
    u.log(f'WR static mesh {name} {bounds}')
    assert abs(max(bounds.x,bounds.y,bounds.z)-extent)<.25,(name,bounds)
for name in ['shoot','force_recharge','recharge_1','recharge_2','explode']:
    sound=get('wpn_atomicgun_'+name)
    assert isinstance(sound,u.SoundWave) and sound.get_editor_property('duration')>0
    u.log(f'WR local sound effect {name}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Editor.AsyncTextureCompilationFinishAll')
for sheet in ['Game','Ammo','World']:
    material=get('M_FP' if sheet=='Game' else 'M_'+sheet)
    if sheet!='World':
        assert material.get_editor_property('used_with_skeletal_mesh')
    textures=u.MaterialEditingLibrary.get_material_used_textures(material)
    for suffix in ['','_N','_ORM']:
        name=sheet+suffix
        tex=get(name)
        assert isinstance(tex,u.Texture2D) and tex in textures,name
        assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==4096,name
        assert tex.get_editor_property('srgb')==(suffix=='')
        if suffix:
            kind=u.TextureCompressionSettings
            assert tex.get_editor_property('compression_settings')==(kind.TC_NORMALMAP if suffix=='_N' else kind.TC_MASKS)
        u.log(f'WR texture {name} 4096x4096')
u.log('WR Atomic82 saved assets verified')
