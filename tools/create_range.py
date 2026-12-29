"""Build the standalone local firing range from engine shapes and local audio."""
from pathlib import Path
import unreal as u

base = "/Game/Range55"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary
sounds = Path(__file__).resolve().parents[1]/"build/wrtest/dg/sounds"
for name in ("wpn_colt_shoot", "wpn_colt_recharge"):
    if not assets.does_asset_exist(base+"/"+name):
        task = u.AssetImportTask()
        task.filename = str(sounds/(name+".wav"))
        task.destination_path = base
        task.automated = task.save = True
        tools.import_asset_tasks([task])
        assert assets.does_asset_exist(base+"/"+name)


def paint(name, rgb):
    if not assets.does_asset_exist(base+"/"+name):
        mat = tools.create_asset(name,base,u.Material,u.MaterialFactoryNew())
        node = lib.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-300,0)
        node.set_editor_property("constant",u.LinearColor(*rgb,1))
        assert lib.connect_material_property(node,"",u.MaterialProperty.MP_BASE_COLOR)
        lib.recompile_material(mat)
        assets.save_loaded_asset(mat,False)
    return assets.load_asset(base+"/"+name)


stone = paint("Stone",(.62,.46,.29))
ivory = paint("Ivory",(.84,.72,.52))
blue = paint("Lapis",(.02,.07,.14))
gold = paint("Ochre",(.84,.36,.045))
red = paint("Vermilion",(.68,.026,.008))
cube = u.load_asset("/Engine/BasicShapes/Cube")
cylinder = u.load_asset("/Engine/BasicShapes/Cylinder")


def block(pos,size,mat,mesh=cube):
    obj = actors.spawn_actor_from_object(mesh,u.Vector(*pos))
    obj.set_actor_scale3d(u.Vector(*(v/100 for v in size)))
    obj.static_mesh_component.set_material(0,mat)
    return obj


def build():
    assert levels.new_level_from_template("/Game/Maps/Range55","/Engine/Maps/Templates/Template_Default")
    for actor in actors.get_all_level_actors():
        if isinstance(actor,(u.PlayerStart,u.StaticMeshActor)):
            actors.destroy_actor(actor)
    actors.spawn_actor_from_class(u.PlayerStart,u.Vector(0,0,100))
    block((500,0,-24),(3400,2500,40),blue)
    for i in range(-6,11):
        for j in range(-6,6):
            block((100+i*200,100+j*200,-2),(199,199,4),stone)
    for side in (-1,1):
        for y,w,mat in [(690,14,gold),(735,70,blue),(780,14,gold)]:
            block((500,side*y,1),(3400,w,2),mat)
        block((500,side*1180,200),(3400,60,400),stone)
        block((500,side*1000,45),(3400,360,90),ivory)
        for z,h,mat in [(700,70,ivory),(750,30,blue),(772,14,gold),(800,42,stone)]:
            block((500,side*960,z),(3400,208,h),mat)
    for x,y in ([(x,y) for x in range(-1000,2100,375) for y in (-960,960)]
                + [(x,y) for x in (-1070,2010) for y in range(-800,801,320)]):
        for z,d,h,mat in [(56,180,112,stone),(125,148,26,gold),(400,116,524,ivory),
                          (626,130,18,gold),(651,156,30,stone)]:
            block((x,y,z),(d,d,h),mat,cylinder)
    for x in (-1100,2050):
        block((x,0,280),(90,2300,560),stone)
        for z,h,mat in [(700,70,ivory),(750,30,blue),(772,14,gold),(800,42,stone)]:
            block((x,0,z),(210,1970,h),mat)
        for y in (-640,0,640):
            block((x-60,y,420),(12,170,462),blue)
            block((x-70,y,235),(10,170,18),gold)
            block((x-70,y,455),(10,82,82),gold).set_actor_rotation(u.Rotator(roll=45),False)
    for y in (-550,0,550):
        block((1410,y,35),(94,94,70),blue,cylinder)
        block((1410,y,75),(99,99,10),gold,cylinder)
        for x,d,mat in [(1408,164,blue),(1400,150,gold),(1392,138,red),(1384,104,ivory),(1376,78,red)]:
            obj = block((x,y,155),(d,d,9),mat,cylinder)
            obj.set_actor_rotation(u.Rotator(pitch=90),False)
            if d==78:
                obj.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
                obj.set_editor_property("tags",["Bull"])
    assert levels.save_current_level()
    u.log("WR range saved")


if not assets.does_asset_exist("/Game/Maps/Range55"):
    build()
