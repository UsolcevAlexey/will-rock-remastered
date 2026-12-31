"""Verify saved Bazooka79 visual assets in a fresh UE5 editor session."""
import unreal as u


def get(name, base='/Game/Reference/Bazooka79'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
assert slots=={'Bazooka':get('M_FP'),'Sleeves':get('M_Arm','/Game/Reference/FP53')},slots
expected={'IDLE':(60,2000),'RUN':(60,1000),'SHOOT':(29,600),
          'TAKE_OFF':(15,500),'PUT_ON':(17,560)}
for name,(frames,ms) in expected.items():
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-frames)<.001,name
    seconds=clip.get_play_length()/clip.get_editor_property('rate_scale')
    assert abs(seconds-ms/1000)<.001,name
    u.log(f'WR clip {name} {seconds:.3f}s')
for name in ['SM_Pickup','SM_Ammo','SM_Projectile']:
    prop=get(name)
    assert isinstance(prop,u.StaticMesh) and prop.get_material(0)==get('M_FP')
    bounds=prop.get_bounds().box_extent
    extent={'SM_Pickup':66.70,'SM_Ammo':32.48,'SM_Projectile':26.33}[name]
    assert abs(max(bounds.x,bounds.y,bounds.z)-extent)<.25,(name,bounds)
    u.log(f'WR static mesh {name} {prop.get_bounds().box_extent}')
for name in ['fly','hit','hit_water','shoot','shoot_water']:
    sound=get('wpn_basooka_'+name)
    assert isinstance(sound,u.SoundWave) and sound.get_editor_property('duration')>0
    u.log(f'WR local sound effect {name}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Editor.AsyncTextureCompilationFinishAll')
for name in ['Game','Game_N','Game_ORM']:
    tex=get(name)
    assert isinstance(tex,u.Texture2D)
    assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==4096,name
    assert tex.get_editor_property('srgb')==(name=='Game')
    if name!='Game':
        kind=u.TextureCompressionSettings
        assert tex.get_editor_property('compression_settings')==(kind.TC_NORMALMAP if name=='Game_N' else kind.TC_MASKS)
    u.log(f'WR texture {name} 4096x4096')
u.log('WR Bazooka79 saved assets verified')
