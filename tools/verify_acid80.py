"""Verify saved Acid80 visual assets in a fresh UE5 editor session."""
import unreal as u


def get(name, base='/Game/Reference/Acid80'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
materials={'Acid':get('M_FP'),'Sleeves':get('M_Arm','/Game/Reference/FP53')}
for name in ['Glass','Liquid','Tubing','BubblesSlow','BubblesFast']:
    mat=get('M_'+name)
    assert mat.get_editor_property('blend_mode')==u.BlendMode.BLEND_TRANSLUCENT
    assert mat.get_editor_property('used_with_skeletal_mesh')
    materials[name]=mat
    if name.startswith('Bubbles'):
        assert get('pwp_acd_bubbles') in u.MaterialEditingLibrary.get_material_used_textures(mat)
    u.log('WR material '+name)
assert slots==materials,slots
expected={'IDLE':(60,2000),'RUN':(60,1000),'SHOOT':(17,560),
          'RECHARGE':(80,2660),'FORCE_RECHARGE':(80,2660),
          'TAKE_OFF':(28,930),'PUT_ON':(28,930),'TAKE_OFF_EMPTY':(28,930)}
for name,(frames,ms) in expected.items():
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-frames)<.001,name
    seconds=clip.get_play_length()/clip.get_editor_property('rate_scale')
    assert abs(seconds-ms/1000)<.001,name
    u.log(f'WR clip {name} {seconds:.3f}s')
for name in ['SM_Pickup','SM_Ammo']:
    prop=get(name)
    assert isinstance(prop,u.StaticMesh) and prop.get_material(0)==get('M_FP')
    bounds=prop.get_bounds().box_extent
    extent={'SM_Pickup':32.07,'SM_Ammo':4.57}[name]
    assert abs(max(bounds.x,bounds.y,bounds.z)-extent)<.25,(name,bounds)
    u.log(f'WR static mesh {name} {prop.get_bounds().box_extent}')
for name in ['force_recharge','hit_ground','recharge','shoot']:
    sound=get('wpn_acidgun_'+name)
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
u.log('WR Acid80 saved assets verified')
