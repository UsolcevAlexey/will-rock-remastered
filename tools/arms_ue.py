"""Import local first-person animations and create matched preview maps."""
from pathlib import Path
import json
import os
import unreal as u

folder = Path(__file__).resolve().parents[1]/"build/pistol51"
base = "/Game/Reference/FP51"
detail = os.getenv("WR_HANDS_DETAIL") == "1"
# Environment selector, local folder, UE folder, material slot, sound prefix and count.
profiles = [
    ("WR_NUKE83","nuke83","Nuke83","Nuke","nuke",2),
    ("WR_ATOMIC82","atomic82","Atomic82","Atomic","atomicgun",5),
    ("WR_MEDUSA81","medusa81","Medusa81","Medusa","medusa",3),
    ("WR_ACID80","acid80","Acid80","Acid","acidgun",4),
    ("WR_BAZOOKA79","bazooka79","Bazooka79","Bazooka","basooka",5),
    ("WR_MINIGUN78","minigun78","Minigun78","Minigun","minigun",8),
    ("WR_BOMB77","bomb77","Bomb77","Bomb","bomb",3),
    ("WR_CROSSBOW76","crossbow76","Crossbow76","Crossbow","crossbow",8),
    ("WR_MACHINE75","machine75","Machine75","MachineGun","machinegun",5),
    ("WR_SHOTGUN74","shotgun74","Shotgun74","Shotgun","shotgun",7),
    ("WR_SHOVEL73","shovel73","Shovel73","Shovel","shovel",3),
    ("WR_COLT87","colt87","FP87","Pistol",None,0),
]
profile = next((p for p in profiles if os.getenv(p[0])=="1"),None)
weapon = profile is not None
weapon_slot = "Pistol"
if weapon:
    _,local,destination,weapon_slot,prefix,sound_count = profile
    base = "/Game/Reference/"+destination
    folder = folder.with_name(local)
    detail = True
elif detail:
    base = "/Game/Reference/FP53"
    folder = folder.with_name("pistol53")
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)


def load(file):
    path = base+"/"+Path(file).stem
    if not assets.does_asset_exist(path):
        task = u.AssetImportTask()
        task.filename = str(folder/file)
        task.destination_path = base
        task.automated = True
        task.save = True
        if file.endswith(".fbx"):
            ui = u.FbxImportUI()
            ui.automated_import_should_detect_type = False
            skeletal = file.startswith("SK_")
            ui.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH if skeletal else u.FBXImportType.FBXIT_STATIC_MESH
            ui.import_as_skeletal = skeletal
            ui.import_animations = skeletal
            ui.import_materials = False
            ui.import_textures = False
            ui.create_physics_asset = False
            if skeletal:
                ui.anim_sequence_import_data.set_editor_property("use_default_sample_rate",False)
                ui.anim_sequence_import_data.set_editor_property("custom_sample_rate",60)
            else:
                ui.static_mesh_import_data.set_editor_property("auto_generate_collision",False)
                if weapon and prefix in ("basooka","acidgun","medusa","atomicgun","nuke"):
                    ui.static_mesh_import_data.set_editor_property(
                        "normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
            task.options = ui
        tools.import_asset_tasks([task])
    return assets.load_asset(path)


mesh = load("SK_FP.fbx")
lib = u.MaterialEditingLibrary


def surface_material(sheet,material_name):
    texture = load(sheet+".tga" if detail else "Arm.png")
    pinned = not (weapon and prefix in ("medusa","atomicgun") and sheet=="World")
    texture.set_editor_property("never_stream",pinned)
    assets.save_loaded_asset(texture, False)
    if not assets.does_asset_exist(base+"/"+material_name):
        skin = tools.create_asset(material_name,base,u.Material,u.MaterialFactoryNew())
        node = lib.create_material_expression(skin,u.MaterialExpressionTextureSample,-400,0)
        node.set_editor_property("texture",texture)
        assert lib.connect_material_property(node,"RGB",u.MaterialProperty.MP_BASE_COLOR)
        if detail:
            for y, suffix, mode, sampler, links in [
                (320, "_N", u.TextureCompressionSettings.TC_NORMALMAP,
                 u.MaterialSamplerType.SAMPLERTYPE_NORMAL, [("RGB","NORMAL")]),
                (650, "_ORM", u.TextureCompressionSettings.TC_MASKS,
                 u.MaterialSamplerType.SAMPLERTYPE_MASKS, [("G","ROUGHNESS"),("R","AMBIENT_OCCLUSION")])]:
                tex = load(sheet+suffix+".tga")
                tex.set_editor_property("compression_settings", mode)
                tex.set_editor_property("srgb",False)
                tex.set_editor_property("never_stream",pinned)
                assets.save_loaded_asset(tex,False)
                sample = lib.create_material_expression(skin,u.MaterialExpressionTextureSample,-400,y)
                sample.set_editor_property("texture",tex)
                sample.set_editor_property("sampler_type",sampler)
                if weapon and suffix == "_ORM":
                    links.append(("B","METALLIC"))
                for pin, prop in links:
                    assert lib.connect_material_property(sample,pin,getattr(u.MaterialProperty,"MP_"+prop))
        lib.recompile_material(skin)
        assets.save_loaded_asset(skin,False)
    return assets.load_asset(base+"/"+material_name)


skin = surface_material("Game" if weapon else "Hands","M_FP" if weapon else "M_Arm")
if not assets.does_asset_exist(base+"/M_FP"):
    assets.duplicate_asset("/Game/Reference/PistolOptimized/M_Game",base+"/M_FP")
metal = assets.load_asset(base+"/M_FP")
legacy = weapon and prefix=="nuke"
if legacy:
    skin = surface_material("Hands","M_Hands")
elif weapon:
    skin = assets.load_asset("/Game/Reference/FP53/M_Arm")
assert metal and skin
for mat in ([metal] if weapon and not legacy else [metal,skin]):
    mat.set_editor_property("used_with_skeletal_mesh",True)
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat,False)
assignments = {weapon_slot:metal,"Sleeves":skin}
if weapon and prefix=="acidgun":
    import runpy
    acid = runpy.run_path(str(Path(__file__).with_name("acid_materials_ue.py")))
    assignments.update(acid["materials"](base,assets,tools,load))
extra_sheets = {"atomicgun":("Ammo",),"medusa":("Tank","Control"),"nuke":("Tank",)}
if weapon:
    for sheet in extra_sheets.get(prefix,()):
        mat = surface_material(sheet,"M_"+sheet)
        mat.set_editor_property("used_with_skeletal_mesh",True)
        lib.recompile_material(mat)
        assets.save_loaded_asset(mat,False)
        assignments[sheet] = mat
slots = list(mesh.get_editor_property("materials"))
for slot in slots:
    name = str(slot.get_editor_property("material_slot_name"))
    slot.set_editor_property("material_interface",assignments[name])
mesh.set_editor_property("materials",slots)
assets.save_loaded_asset(mesh,False)


def spawn(cls,location):
    return actors.spawn_actor_from_class(cls,u.Vector(*location))


def preview(clip):
    name = clip["name"]
    sequence = assets.load_asset(base+"/SK_FPArmature_"+name)
    assert sequence.get_editor_property("skeleton")==mesh.get_editor_property("skeleton")
    seconds = sequence.get_play_length()
    rate = seconds*1000/clip["ms"]
    u.log(f"WR {name} {seconds} rate {rate}")
    assert seconds > 0
    if weapon and prefix in ("basooka","acidgun","medusa","atomicgun","nuke"):
        sequence.set_editor_property("rate_scale",rate)
        assets.save_loaded_asset(sequence,False)
    if weapon:
        return
    path = base+"/View_"+name
    if assets.does_asset_exist(path):
        return
    assert levels.new_level(path)
    player = actors.spawn_actor_from_object(mesh,u.Vector(0,0,0))
    comp = player.get_component_by_class(u.SkeletalMeshComponent)
    for i,slot in enumerate(slots):
        comp.set_material(i,slot.get_editor_property("material_interface"))
    comp.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    play = u.SingleAnimationPlayData()
    for prop,value in [("anim_to_play",sequence),("saved_looping",True),("saved_playing",True),("saved_play_rate",rate)]:
        play.set_editor_property(prop,value)
    comp.set_editor_property("animation_data",play)
    camera = spawn(u.CameraActor,(-44.874,-22.201,19.832))
    camera.set_actor_rotation(u.Rotator(pitch=-1.377,yaw=3,roll=0),False)
    camera.set_editor_property("auto_activate_for_player",u.AutoReceiveInput.PLAYER0)
    camera.camera_component.set_field_of_view(90)
    spawn(u.PlayerStart,(-300,-300,-300))
    wall = actors.spawn_actor_from_object(assets.load_asset("/Engine/BasicShapes/Cube"),u.Vector(250,0,0))
    wall.set_actor_scale3d(u.Vector(.01,30,30))
    wall.static_mesh_component.set_cast_shadow(False)
    wall.static_mesh_component.set_material(0,assets.load_asset("/Game/Reference/PistolOptimized/M_Backdrop"))
    for pitch,yaw,lux in [(-48,50,4),(-30,-110,3),(26,140,1.5)]:
        light = spawn(u.DirectionalLight,(0,0,100))
        light.set_actor_rotation(u.Rotator(pitch=pitch,yaw=yaw,roll=0),False)
        comp = light.get_component_by_class(u.DirectionalLightComponent)
        comp.set_mobility(u.ComponentMobility.MOVABLE)
        comp.set_editor_property("intensity",float(lux))
    assert levels.save_current_level()


for clip in json.loads((folder/"arms.json").read_text())["clips"]:
    preview(clip)

if weapon:
    assert {str(slot.get_editor_property("material_slot_name")) for slot in slots} == set(assignments)
    if prefix in ("basooka","acidgun","medusa","atomicgun","nuke"):
        props = ["SM_Pickup","SM_Ammo"]
        if prefix in ("basooka","atomicgun"):
            props.append("SM_Projectile")
        world_materials = {"Nuke":metal,"Tank":assignments["Tank"]} if legacy else {}
        if prefix in ("medusa","atomicgun"):
            props.append("SM_Clip")
            shared = "Ammo" if prefix=="atomicgun" else "Tank"
            world_materials = {shared:assignments[shared],"World":surface_material("World","M_World")}
        for name in props:
            prop = load(name+".fbx")
            assert isinstance(prop,u.StaticMesh)
            if world_materials:
                for index,slot in enumerate(prop.get_editor_property("static_materials")):
                    label = str(slot.get_editor_property("material_slot_name"))
                    prop.set_material(index,world_materials[label])
            else:
                prop.set_material(0,metal)
            assets.save_loaded_asset(prop,False)
    if prefix=="bomb":
        flight = load("SM_Thrown.fbx")
        assert isinstance(flight,u.StaticMesh)
        flight.set_material(0,metal)
        assets.save_loaded_asset(flight,False)
        u.log("WR flight bounds "+str(flight.get_bounds().box_extent))
    if prefix:
        # No Nuke recordings are present. Only the opt-in preview borrows MDG cues.
        source = "medusa_gun" if legacy else prefix
        sounds = sorted((folder.parent/"wrtest/dg/sounds").glob(f"wpn_{source}_*.wav"))
        assert len(sounds)==sound_count
        for sound in sounds:
            assert load(str(sound))
    u.log("WR "+("Colt87" if destination=="FP87" else destination)+" ready")
