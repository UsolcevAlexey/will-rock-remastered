"""Verify saved Nuke83 visual assets in a fresh UE5 editor session."""
import unreal as u
from pathlib import Path
import json


def get(name, base='/Game/Reference/Nuke83'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
materials={'Nuke':get('M_FP'),'Sleeves':get('M_Hands'),'Tank':get('M_Tank')}
assert slots==materials,slots
expected={'IDLE':(60,2000),'RUN':(60,1000),'SHOOT':(49,1600),'RECHARGE':(82,2400),
          'TAKE_OFF':(22,500),'PUT_ON':(22,500),'IDLE_1':(60,1700)}
for name,(frames,ms) in expected.items():
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-frames)<.001,name
    seconds=clip.get_play_length()/clip.get_editor_property('rate_scale')
    assert abs(seconds-ms/1000)<.001,name
    u.log(f'WR clip {name} {seconds:.3f}s')
source=json.loads((Path(__file__).resolve().parents[1]/'build/nuke83/arms.json').read_text())
bones={b['name']:b for b in source['bones']}
options=u.AnimPoseEvaluationOptions()
pose_lib=u.AnimPoseExtensions
for action in source['clips']:
    clip=get('SK_FPArmature_'+action['name'])
    start,stop=action['start'],action['stop']
    for frame in range(abs(stop-start)+1):
        key=start+frame*(1 if stop>start else -1)
        pose=pose_lib.get_anim_pose_at_frame(clip,frame,options)
        if frame==0:
            names={str(b) for b in pose_lib.get_bone_names(pose)}
            assert {'flame_txt','obj8','obj4','ballon','obj2'}<=names,names
        def transform(name):
            return pose_lib.get_bone_pose(pose,name,u.AnimPoseSpaces.LOCAL)
        for part in ('ballon','obj2'):
            visible=bool(bones['ballon']['visible'][key][0])
            assert (abs(transform(part).scale3d.x)>.001)==visible,(part,frame)
        # Compare rotation relative to the moving receiver using the quaternion dot product.
        receiver=transform('flame_txt').rotation
        for part in ('obj8','obj4'):
            q=transform(part).rotation
            dot=sum(getattr(q,k)*getattr(receiver,k) for k in 'xyzw')
            assert abs(abs(dot)-abs(bones['obj8']['rot'][key][0]))<.001,(part,key,dot)
u.log('WR legacy lever motion and tank visibility verified')
for name,extent,names in [('SM_Pickup',45.58,['Nuke','Tank']),('SM_Ammo',8.95,['Tank'])]:
    prop=get(name)
    assert isinstance(prop,u.StaticMesh)
    assigned={prop.get_material(i) for i in range(len(prop.get_editor_property('static_materials')))}
    assert assigned=={materials[n] for n in names},(name,assigned)
    bounds=prop.get_bounds().box_extent
    u.log(f'WR static mesh {name} {bounds}')
    assert abs(max(bounds.x,bounds.y,bounds.z)-extent)<.25,(name,bounds)
for name in ['gun_shoot','gun_recharge']:
    sound=get('wpn_medusa_'+name)
    assert isinstance(sound,u.SoundWave) and sound.get_editor_property('duration')>0
    u.log(f'WR shared MDG cue {name}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Editor.AsyncTextureCompilationFinishAll')
for sheet in ['Game','Tank','Hands']:
    material=get('M_FP' if sheet=='Game' else 'M_'+sheet)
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
u.log('WR Nuke83 saved assets verified')
