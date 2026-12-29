"""Import local art assets into a separate UE map. Keep the #57 collision."""
from pathlib import Path
import unreal as u
import os
import json

restore = os.getenv("WR_RESTORE")=="1"
refine = os.getenv("WR_SCULPT")=="1"
folder = Path(__file__).resolve().parents[1]/("build/sculpt61" if refine else "build/art59")
base = "/Game/Sculpt61" if refine else "/Game/Art59"
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
lib = u.MaterialEditingLibrary
if restore:
    folder = folder.with_name("material63")
    base = "/Game/Material63"
    palette = json.loads((folder/"palette.json").read_text())
    keys = {entry["name"] for entry in palette}
    names = []
    files = [folder/(prefix+"_"+k+".tga") for k in sorted(keys) for prefix in "CNR"]
    assert keys and all(p.exists() for p in files)
else:
    names = ["Architecture","Sand","Cliffs","Relief","Fragments","Columns"]
    if refine:
        names.remove("Sand")
        names.extend(["Figures","Capitals","Moulding"])
    files = [folder/(n+".fbx") for n in names]
    if not refine:
        files += sorted(folder.glob("*.tga"))
    assert len(files)==(8 if refine else 45) and all(p.exists() for p in files)
tasks = []
for file in files:
    if assets.does_asset_exist(base+"/"+file.stem):
        continue
    task = u.AssetImportTask()
    task.filename = str(file)
    task.destination_path = base
    task.automated = task.save = True
    if file.suffix==".fbx":
        options = u.FbxImportUI()
        options.import_materials = options.import_textures = False
        imp = options.static_mesh_import_data
        imp.combine_meshes = True
        imp.auto_generate_collision = imp.generate_lightmap_u_vs = False
        imp.set_editor_property("build_nanite",True)
        task.options = options
    tasks.append(task)
if tasks:
    tools.import_asset_tasks(tasks)


def material(name):
    if assets.does_asset_exist(base+"/M_"+name):
        return assets.load_asset(base+"/M_"+name)
    if not assets.does_asset_exist(base+"/C_"+name):
        return assets.duplicate_asset("/Game/Outdoor57/M_"+name,base+"/M_"+name)
    mat = tools.create_asset("M_"+name,base,u.Material,u.MaterialFactoryNew())
    for i,(key,links) in enumerate([("C",[("RGB","BASE_COLOR")]),("N",[("RGB","NORMAL")]),
                                    ("R",[("R","AMBIENT_OCCLUSION"),("G","ROUGHNESS")])]):
        texture = assets.load_asset(base+"/"+key+"_"+name)
        if key!="C":
            texture.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP
                                        if key=="N" else u.TextureCompressionSettings.TC_MASKS)
            texture.set_editor_property("srgb",False)
            assets.save_loaded_asset(texture,False)
        node = lib.create_material_expression(mat,u.MaterialExpressionTextureSample,-400,i*290)
        node.set_editor_property("texture",texture)
        if key!="C":
            node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_NORMAL
                                     if key=="N" else u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        for pin,prop in links:
            assert lib.connect_material_property(node,pin,getattr(u.MaterialProperty,"MP_"+prop))
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat,False)
    return mat


meshes = [assets.load_asset("/Game/Art59/Sand")] if refine else []
for name in names:
    mesh = assets.load_asset(base+"/"+name)
    for i,slot in enumerate(mesh.get_editor_property("static_materials")):
        key = str(slot.get_editor_property("material_slot_name"))[2:]
        if refine:
            mat = assets.load_asset("/Game/Art59/M_"+key)
        else:
            mat = material(key)
            mat.set_editor_property("used_with_nanite",True)
            lib.recompile_material(mat)
            assets.save_loaded_asset(mat,False)
        assert mat,key
        mesh.set_material(i,mat)
    assets.save_loaded_asset(mesh,False)
    u.log("WR art "+name+" Nanite "+str(mesh.get_editor_property("nanite_settings").get_editor_property("enabled")))
    meshes.append(mesh)
path = base+"/OutdoorArt"
if restore:
    # Override the components in a local copy, preserving all source mesh slots.
    materials = {}
    for key in sorted(keys):
        assert assets.does_asset_exist(base+"/C_"+key)
        mat = material(key)
        mat.set_editor_property("used_with_nanite",True)
        lib.recompile_material(mat)
        assets.save_loaded_asset(mat,False)
        materials[key] = mat
    if assets.does_asset_exist(path):
        assert levels.load_level(path)
    else:
        assert levels.new_level_from_template(path,"/Game/Sculpt61/OutdoorArt")
    applied = set()
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,u.StaticMeshActor):
            continue
        comp = actor.static_mesh_component
        mesh = comp.get_editor_property("static_mesh")
        if not mesh or mesh.get_path_name().startswith("/Game/Outdoor57/"):
            continue
        for i,slot in enumerate(mesh.get_editor_property("static_materials")):
            key = str(slot.get_editor_property("material_slot_name"))[2:]
            if key in materials:
                comp.set_material(i,materials[key])
                assert comp.get_material(i)==materials[key]
                applied.add(key)
    assert applied==keys,sorted(keys-applied)
    assert levels.save_current_level()
    u.log("WR art restored "+str(len(applied))+" material sets")
elif not assets.does_asset_exist(path):
    assert levels.new_level_from_template(path,"/Engine/Maps/Templates/Template_Default")
    for actor in actors.get_all_level_actors():
        if isinstance(actor,(u.PlayerStart,u.StaticMeshActor)):
            actors.destroy_actor(actor)
        elif isinstance(actor,u.DirectionalLight):
            actor.set_actor_rotation(u.Rotator(pitch=-48,yaw=-34),False)
            light = actor.get_component_by_class(u.DirectionalLightComponent)
            light.set_mobility(u.ComponentMobility.MOVABLE)
            light.set_editor_property("intensity",8.0)
            light.set_editor_property("light_source_angle",2.2)
            light.set_editor_property("use_temperature",True)
            light.set_editor_property("temperature",5900.)
        elif isinstance(actor,u.SkyLight):
            sky = actor.get_component_by_class(u.SkyLightComponent)
            sky.set_mobility(u.ComponentMobility.MOVABLE)
            sky.set_editor_property("intensity",2.1)
    # Cool bounce from the open end of the canyon softens the basalt shadows.
    fill = actors.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,500))
    fill.set_actor_rotation(u.Rotator(pitch=-36,yaw=66),False)
    bounce = fill.get_component_by_class(u.DirectionalLightComponent)
    bounce.set_mobility(u.ComponentMobility.MOVABLE)
    bounce.set_cast_shadows(False)
    bounce.set_editor_property("atmosphere_sun_light",False)
    bounce.set_editor_property("intensity",1.55)
    bounce.set_editor_property("use_temperature",True)
    bounce.set_editor_property("temperature",10500.)
    for mesh in [assets.load_asset("/Game/Outdoor57/Outdoor"),*meshes]:
        actor = actors.spawn_actor_from_object(mesh,u.Vector(0,0,0))
        actor.set_actor_scale3d(u.Vector(1,-1,1))
        comp = actor.static_mesh_component
        if mesh in meshes:
            comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        else:
            comp.set_visibility(False)
            comp.set_cast_shadow(False)
            comp.set_editor_property("affect_distance_field_lighting",False)
    actors.spawn_actor_from_class(u.PlayerStart,u.Vector(0,0,-118))
    assert levels.save_current_level()
    u.log("WR art saved")
