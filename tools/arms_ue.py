"""Import local first-person animations and create matched preview maps."""
from pathlib import Path
import json
import os
import unreal as u

folder = Path(__file__).resolve().parents[1]/"build/pistol51"
base = "/Game/Reference/FP51"
detail = os.getenv("WR_HANDS_DETAIL") == "1"
crossbow = os.getenv("WR_CROSSBOW76") == "1"
machine = os.getenv("WR_MACHINE75") == "1" and not crossbow
shotgun = os.getenv("WR_SHOTGUN74") == "1" and not (crossbow or machine)
shovel = os.getenv("WR_SHOVEL73") == "1" and not (crossbow or machine or shotgun)
colt = os.getenv("WR_COLT87") == "1" and not (crossbow or machine or shovel or shotgun)
weapon = colt or shovel or shotgun or machine or crossbow
if crossbow:
    base = "/Game/Reference/Crossbow76"
    folder = folder.with_name("crossbow76")
    detail = True
elif machine:
    base = "/Game/Reference/Machine75"
    folder = folder.with_name("machine75")
    detail = True
elif shotgun:
    base = "/Game/Reference/Shotgun74"
    folder = folder.with_name("shotgun74")
    detail = True
elif shovel:
    base = "/Game/Reference/Shovel73"
    folder = folder.with_name("shovel73")
    detail = True
elif colt:
    base = "/Game/Reference/FP87"
    folder = folder.with_name("colt87")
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
            ui.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH
            ui.import_as_skeletal = True
            ui.import_animations = True
            ui.import_materials = False
            ui.import_textures = False
            ui.create_physics_asset = False
            ui.anim_sequence_import_data.set_editor_property("use_default_sample_rate", False)
            ui.anim_sequence_import_data.set_editor_property("custom_sample_rate", 60)
            task.options = ui
        tools.import_asset_tasks([task])
    return assets.load_asset(path)


mesh = load("SK_FP.fbx")
texture = load("Game.tga" if weapon else "Hands.tga" if detail else "Arm.png")
material_name = "M_FP" if weapon else "M_Arm"

texture.set_editor_property("never_stream", True)
assets.save_loaded_asset(texture, False)
lib = u.MaterialEditingLibrary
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
            tex = load(("Game" if weapon else "Hands")+suffix+".tga")
            tex.set_editor_property("compression_settings", mode)
            tex.set_editor_property("srgb",False)
            tex.set_editor_property("never_stream",True)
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
skin = assets.load_asset(base+"/"+material_name)
if not assets.does_asset_exist(base+"/M_FP"):
    assets.duplicate_asset("/Game/Reference/PistolOptimized/M_Game",base+"/M_FP")
metal = assets.load_asset(base+"/M_FP")
if weapon:
    skin = assets.load_asset("/Game/Reference/FP53/M_Arm")
assert metal and skin
for mat in ([metal] if weapon else [metal,skin]):
    mat.set_editor_property("used_with_skeletal_mesh",True)
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat,False)
weapon_slot = "Crossbow" if crossbow else "MachineGun" if machine else "Shotgun" if shotgun else "Shovel" if shovel else "Pistol"
slots = list(mesh.get_editor_property("materials"))
for slot in slots:
    name = str(slot.get_editor_property("material_slot_name"))
    slot.set_editor_property("material_interface",{weapon_slot:metal,"Sleeves":skin}[name])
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
    assert {str(slot.get_editor_property("material_slot_name")) for slot in slots} == {weapon_slot,"Sleeves"}
    if crossbow or machine or shotgun or shovel:
        prefix = "wpn_crossbow_" if crossbow else "wpn_machinegun_" if machine else "wpn_shotgun_" if shotgun else "wpn_shovel_"
        sounds = sorted((folder.parent/"wrtest/dg/sounds").glob(prefix+"*.wav"))
        assert len(sounds)==(8 if crossbow else 5 if machine else 7 if shotgun else 3)
        for sound in sounds:
            assert load(str(sound))
    u.log("WR Colt87 ready" if colt else "WR "+base.split("/")[-1]+" ready")
