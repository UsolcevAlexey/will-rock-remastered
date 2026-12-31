"""Verify saved local Bomb77 art assets in a new UE5 editor session."""
import unreal as u


def get(name, base='/Game/Reference/Bomb77'):
    asset = u.load_asset(f'{base}/{name}.{name}')
    assert asset, name
    return asset


material = get('M_FP')
mesh = get('SK_FP')
assert isinstance(mesh, u.SkeletalMesh)
expected = {
    'Bomb': material,
    'Sleeves': get('M_Arm', '/Game/Reference/FP53'),
}
slots = {
    str(slot.get_editor_property('material_slot_name')):
        slot.get_editor_property('material_interface')
    for slot in mesh.get_editor_property('materials')
}
assert slots == expected, slots

prop = get('SM_Thrown')
assert isinstance(prop, u.StaticMesh) and prop.get_material(0) == material

skeleton = mesh.get_editor_property('skeleton')
for name in ['IDLE', 'RUN', 'SHOOT', 'TAKE_OFF', 'PUT_ON', 'RECHARGE', 'TAKE_OFF_EMPTY']:
    clip = get('SK_FPArmature_' + name)
    assert isinstance(clip, u.AnimSequence)
    assert clip.get_editor_property('skeleton') == skeleton and clip.get_play_length() > 0, name
    # The two-pose empty action has one extra interval in the FBX export.
    frames = {'IDLE':60,'RUN':60,'SHOOT':67,'TAKE_OFF':37,'PUT_ON':37,'RECHARGE':37,'TAKE_OFF_EMPTY':2}
    assert abs(clip.get_play_length()*60-frames[name])<.001,name
    u.log(f'WR clip {name} {clip.get_play_length():.3f}s')

for name in ['shoot', 'fall', 'explode']:
    sound = get('wpn_bomb_' + name)
    assert isinstance(sound, u.SoundWave) and sound.get_editor_property('duration') > 0, name
    u.log(f'WR local sound effect {name}')

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world, 'Editor.AsyncTextureCompilationFinishAll')
for name in ['Game', 'Game_N', 'Game_ORM']:
    texture = get(name)
    assert isinstance(texture, u.Texture2D)
    assert texture.blueprint_get_size_x() == texture.blueprint_get_size_y() == 4096, name
    u.log(f'WR texture {name} 4096x4096')

u.log('WR Bomb77 saved assets verified')
