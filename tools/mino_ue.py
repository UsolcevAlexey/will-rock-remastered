"""Import local Minotaur textures and effects into the uncooked editor project."""
from pathlib import Path
import unreal as u
root = Path(__file__).resolve().parents[1]
folder = root/"build/mino69"
base = "/Game/Mino69"
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary
files = list(folder.glob("*.bmp"))+list((root/"build/wrtest/dg/sounds").glob("mino_*.wav"))
assert len(files)==21
for file in files:
    if not assets.does_asset_exist(base+"/"+file.stem):
        task = u.AssetImportTask()
        task.filename = str(file)
        task.destination_path = base
        task.automated = task.save = True
        tools.import_asset_tasks([task])
    tex = assets.load_asset(base+"/"+file.stem)
    assert tex,file
    if file.suffix!=".bmp":
        continue
    name = "M_"+file.stem
    if assets.does_asset_exist(base+"/"+name):
        continue
    mat = tools.create_asset(name,base,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property("two_sided",True)
    node = lib.create_material_expression(mat,u.MaterialExpressionTextureSample,-350,0)
    node.set_editor_property("texture",tex)
    assert lib.connect_material_property(node,"RGB",u.MaterialProperty.MP_BASE_COLOR)
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat,False)
u.log("WR mino materials and sounds ready")
