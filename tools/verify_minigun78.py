"""Verify saved Minigun78 visual assets in a fresh UE5 editor session."""
import unreal as u


def get(name, base='/Game/Reference/Minigun78'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
assert slots=={'Minigun':get('M_FP'),'Sleeves':get('M_Arm','/Game/Reference/FP53')},slots
expected={'IDLE':59,'RUN':59,'START_SHOOT':49,'SHOOT':3,'STOP_SHOOT':25,
              'RECHARGE':86,'TAKE_OFF':29,'PUT_ON':29,'SHELLS_FINISHED':5,'FORCE_RECHARGE':86}
for name in expected:
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-expected[name])<.001,name
    u.log(f'WR clip {name} {clip.get_play_length():.3f}s')
for name in ['force_recharge','recharge','shell','shoot','start_shoot',
             'stop_shoot_1','stop_shoot_2','stop_shoot']:
    sound=get('wpn_minigun_'+name)
    assert isinstance(sound,u.SoundWave) and sound.get_editor_property('duration')>0
    u.log(f'WR local sound effect {name}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Editor.AsyncTextureCompilationFinishAll')
for name in ['Game','Game_N','Game_ORM']:
    tex=get(name)
    assert isinstance(tex,u.Texture2D)
    assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==4096,name
    u.log(f'WR texture {name} 4096x4096')
u.log('WR Minigun78 saved assets verified')
