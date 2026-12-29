"""Create local translucent particle materials and import non-musical game effects."""
from pathlib import Path
import math
import struct
import unreal as u

root = Path(__file__).resolve().parents[1]
folder = root/"build/air67"
folder.mkdir(parents=True,exist_ok=True)
base = "/Game/Air67"
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary


def load(file):
    path = base+"/"+file.stem
    if not assets.does_asset_exist(path):
        task = u.AssetImportTask()
        task.filename = str(file)
        task.destination_path = base
        task.automated = task.save = True
        tools.import_asset_tasks([task])
    obj = assets.load_asset(path)
    assert obj,path
    return obj


for name in ("ambient_draught_loop","ambient_draught","player_step_gravel_1","player_step_gravel_2"):
    wave = load(root/"build/wrtest/dg/sounds"/(name+".wav"))
    wave.set_editor_property("looping",name.endswith("_loop"))
    assets.save_loaded_asset(wave,False)


def sprite(name):
    file = folder/("T_"+name+".tga")
    n = 256
    data = bytearray(struct.pack("<BBBHHBHHHHBB",0,0,2,0,0,0,0,0,n,n,24,32))
    for j in range(n):
        for i in range(n):
            x,y = (i+.5)/128-1,(j+.5)/128-1
            r = max(0,1-x*x-y*y)
            if name=="Dust":
                a = r**3
            elif name=="Wisp":
                noise = math.sin(11*x+4*y)+math.cos(17*y-6*x)+math.sin(27*x+9*y)
                a = .145*r*r*(1+.21*noise)
            else:
                a = .155*max(0,1-y*y)**1.6*math.exp(-6*x*x)*(1+.17*math.sin(17*x)+.07*math.sin(39*x))
            data.extend(int(a*k) for k in (138,210,255))
    file.write_bytes(data)
    tex = load(file)
    tex.set_editor_property("srgb",False)
    tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_MASKS)
    assets.save_loaded_asset(tex,False)
    path = base+"/M_"+name
    if assets.does_asset_exist(path):
        return
    mat = tools.create_asset("M_"+name,base,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property("blend_mode",u.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model",u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided",True)
    mat.set_editor_property("used_with_instanced_static_meshes",True)
    node = lib.create_material_expression(mat,u.MaterialExpressionTextureSample,-350,0)
    node.set_editor_property("texture",tex)
    node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    assert lib.connect_material_property(node,"RGB",u.MaterialProperty.MP_EMISSIVE_COLOR)
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat,False)


for key in ("Dust","Wisp","Ray"):
    sprite(key)
u.log("WR air materials and sounds ready")
