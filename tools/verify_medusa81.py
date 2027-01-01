"""Verify saved Medusa81 visual assets in a fresh UE5 editor session."""
import unreal as u


def get(name, base='/Game/Reference/Medusa81'):
    asset=u.load_asset(f'{base}/{name}.{name}')
    assert asset,name
    return asset


mesh=get('SK_FP')
assert isinstance(mesh,u.SkeletalMesh)
slots={str(s.get_editor_property('material_slot_name')):
       s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
materials={'Medusa':get('M_FP'),'Sleeves':get('M_Arm','/Game/Reference/FP53')}
for name in ['Tank','Control']:
    materials[name]=get('M_'+name)
assert slots==materials,slots
expected={'IDLE':(60,2000),'RUN':(60,1000),'SHOOT':(28,1600),'RECHARGE':(82,2400),
          'TAKE_OFF':(22,500),'PUT_ON':(22,500),'IDLE_1':(60,1700)}
for name,(frames,ms) in expected.items():
    clip=get('SK_FPArmature_'+name)
    assert isinstance(clip,u.AnimSequence)
    assert clip.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
    assert abs(60*clip.get_play_length()-frames)<.001,name
    seconds=clip.get_play_length()/clip.get_editor_property('rate_scale')
    assert abs(seconds-ms/1000)<.001,name
    u.log(f'WR clip {name} {seconds:.3f}s')
# Check the imported tracks on either side of the reload visibility keys.
reload_clip=get('SK_FPArmature_RECHARGE')
options=u.AnimPoseEvaluationOptions()
pose_lib=u.AnimPoseExtensions
for frame in (0,4,5,31,32,40,41,65,66,82):
    pose=pose_lib.get_anim_pose_at_frame(reload_clip,frame,options)
    names={str(b) for b in pose_lib.get_bone_names(pose)}
    right=[n for n in names if n.startswith('right_')]
    assert right and {'ballon','obj2'}<=names,names
    for bone in [*right,'ballon','obj2']:
        transform=pose_lib.get_bone_pose(pose,bone,u.AnimPoseSpaces.LOCAL)
        visible=5<=frame<66 if bone in right else not 32<=frame<41
        assert (abs(transform.scale3d.x)>.001)==visible,(frame,bone,transform)
u.log('WR reload visibility verified on imported tracks')
for name,extent,names in [('SM_Pickup',31.665,['World']),('SM_Clip',8.946,['World']),
                          ('SM_Ammo',15.85,['World','Tank'])]:
    prop=get(name)
    assert isinstance(prop,u.StaticMesh)
    assigned={prop.get_material(i) for i in range(len(prop.get_editor_property('static_materials')))}
    assert assigned=={get('M_'+n) for n in names},(name,assigned)
    bounds=prop.get_bounds().box_extent
    u.log(f'WR static mesh {name} {bounds}')
    assert abs(max(bounds.x,bounds.y,bounds.z)-extent)<.25,(name,bounds)
for name in ['gun_shoot','gun_recharge','opp_break']:
    sound=get('wpn_medusa_'+name)
    assert isinstance(sound,u.SoundWave) and sound.get_editor_property('duration')>0
    u.log(f'WR local sound effect {name}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Editor.AsyncTextureCompilationFinishAll')
for sheet in ['Game','Tank','Control','World']:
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
u.log('WR Medusa81 saved assets verified')
