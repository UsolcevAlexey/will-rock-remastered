"""Build the local scale test once, using only installed Unreal Engine assets."""
import unreal

target = "/Game/Maps/ScaleTest"
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
if assets.does_asset_exist(target):
    unreal.log("ScaleTest exists. Keeping local edits.")
else:
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not levels.new_level_from_template(target, "/Engine/Maps/Templates/Template_Default"):
        raise RuntimeError("Could not initialize ScaleTest")

    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    cylinder = unreal.load_asset("/Engine/BasicShapes/Cylinder")

    def place(label, mesh, location, scale):
        actor = actors.spawn_actor_from_object(mesh, unreal.Vector(*location))
        actor.set_actor_label(label)
        actor.set_actor_scale3d(unreal.Vector(*scale))

    for actor in actors.get_all_level_actors():
        if isinstance(actor, unreal.PlayerStart):
            actors.destroy_actor(actor)
    actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-400, 0, 130))
    place("Test floor", cube, (0, 0, -9), (24, 16, .2))
    for x in (-200, 200, 600):
        for y in (-250, 250):
            place("Column base", cube, (x, y, 16), (1.4, 1.4, .3))
            place("Column shaft", cylinder, (x, y, 231), (1, 1, 4))
            place("Column capital", cube, (x, y, 446), (1.4, 1.4, .3))
    for y in (-250, 250):
        place("Lintel", cube, (200, y, 486), (10, 1.4, .5))
    if not levels.save_current_level():
        raise RuntimeError("ScaleTest save failed")
    unreal.log("WR ScaleTest saved")
