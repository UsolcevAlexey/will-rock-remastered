"""Generate the local playable level from the original outdoor mesh."""
from pathlib import Path
import unreal as u

folder = Path(__file__).resolve().parents[1]/"build/level57"
base = "/Game/Outdoor57"
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
lib = u.MaterialEditingLibrary
tasks = []
for file in [folder/"Outdoor.fbx",*folder.glob("T_*.bmp")]:
    if assets.does_asset_exist(base+"/"+file.stem):
        continue
    task = u.AssetImportTask()
    task.filename = str(file)
    task.destination_path = base
    task.automated = task.save = True
    if file.suffix==".fbx":
        options = u.FbxImportUI()
        options.import_materials = options.import_textures = False
        options.static_mesh_import_data.combine_meshes = True
        options.static_mesh_import_data.auto_generate_collision = False
        options.static_mesh_import_data.generate_lightmap_u_vs = False
        task.options = options
    tasks.append(task)
if tasks:
    tools.import_asset_tasks(tasks)
mesh = assets.load_asset(base+"/Outdoor")
u.log("WR outdoor "+str(mesh.get_bounding_box()))
body = mesh.get_editor_property("body_setup")
body.set_editor_property("collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
for i,slot in enumerate(mesh.get_editor_property("static_materials")):
    name = str(slot.get_editor_property("material_slot_name"))
    if not assets.does_asset_exist(base+"/"+name):
        tex = assets.load_asset(base+"/T_"+name[2:])
        assert tex,name
        mat = tools.create_asset(name,base,u.Material,u.MaterialFactoryNew())
        node = lib.create_material_expression(mat,u.MaterialExpressionTextureSample,-350,0)
        node.set_editor_property("texture",tex)
        assert lib.connect_material_property(node,"RGB",u.MaterialProperty.MP_BASE_COLOR)
        lib.recompile_material(mat)
        assets.save_loaded_asset(mat,False)
    mesh.set_material(i,assets.load_asset(base+"/"+name))
assets.save_loaded_asset(mesh,False)
path = "/Game/Maps/OutdoorStart"
if not assets.does_asset_exist(path):
    assert levels.new_level_from_template(path,"/Engine/Maps/Templates/Template_Default")
    for actor in actors.get_all_level_actors():
        if isinstance(actor,(u.PlayerStart,u.StaticMeshActor)):
            actors.destroy_actor(actor)
    terrain = actors.spawn_actor_from_object(mesh,u.Vector(0,0,0))
    terrain.set_actor_scale3d(u.Vector(1,-1,1))
    actors.spawn_actor_from_class(u.PlayerStart,u.Vector(0,0,-118))
    assert levels.save_current_level()
    u.log("WR outdoor saved")
