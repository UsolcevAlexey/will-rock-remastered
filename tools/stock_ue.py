"""Import local reference assets into a dedicated UE package."""
import json
import os
from pathlib import Path
import unreal as u

game = os.getenv("WR_PISTOL_DETAIL") == "GAME"
pbr = game or os.getenv("WR_PISTOL_DETAIL") == "PBR"
detail = pbr or os.getenv("WR_PISTOL_DETAIL") == "1"
folder = Path(__file__).resolve().parents[1] / ("build/pistol45" if detail else "build/pistol34")
base = "/Game/Reference/PistolDetail" if detail else "/Game/Reference/Pistol"
if game:
    folder = folder.with_name("pistol49")
    base = "/Game/Reference/PistolOptimized"
elif pbr:
    folder = folder.with_name("pistol47")
    base = "/Game/Reference/PistolPBR4K"
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)


def load(filename):
    path = base + "/" + Path(filename).stem
    if not assets.does_asset_exist(path):
        task = u.AssetImportTask()
        task.filename = str(folder / filename)
        task.destination_path = base
        task.automated = True
        task.save = True
        if filename.endswith(".fbx"):
            options = u.FbxImportUI()
            options.import_materials = False
            options.import_textures = False
            options.static_mesh_import_data.combine_meshes = True
            options.static_mesh_import_data.auto_generate_collision = False
            options.static_mesh_import_data.generate_lightmap_u_vs = False
            task.options = options
        tools.import_asset_tasks([task])
        u.log("WR imported " + str(task.imported_object_paths))
    obj = assets.load_asset(path)
    if not obj:
        raise RuntimeError(path)
    return obj


variant = "Game" if game else "Finish" if pbr else "Detail" if detail else "Stock"
mesh = load("SM_" + variant + ".fbx")
bounds = mesh.get_bounding_box()
u.log(f"WR bounds {bounds.min} {bounds.max}")
if pbr:
    textures = [load(variant + ".tga")]
    maps = [load(variant + "_N.tga"), load(variant + "_ORM.tga")]
    for tex, mode in zip(maps, [u.TextureCompressionSettings.TC_NORMALMAP, u.TextureCompressionSettings.TC_MASKS]):
        tex.set_editor_property("compression_settings", mode)
        tex.set_editor_property("srgb", False)
else:
    textures = [load("Detail.bmp")] if detail else [load(name + ".bmp") for name in ("Stock", "Restored")]
    maps = []
for texture in textures + maps:
    mip = u.TextureMipGenSettings
    texture.set_editor_property("mip_gen_settings", mip.TMGS_FROM_TEXTURE_GROUP if game else mip.TMGS_NO_MIPMAPS)
    if game:
        # Bound first-person residency and avoid blurry startup mips.
        texture.set_editor_property("max_texture_size", 2048)
    texture.set_editor_property("never_stream", True)
    assets.save_loaded_asset(texture, False)
    u.log(f"WR {texture.get_name()} {texture.blueprint_get_size_x()}")
    if pbr:
        assert texture.blueprint_get_size_x() == texture.blueprint_get_size_y()
        assert texture.blueprint_get_size_x() in ((2048, 4096) if game else (4096,))
data = json.loads((folder / "pistol.json").read_text())
vertices = [(z, x, y) for part in data["parts"] for x, y, z in part["positions"]]
for fn, bound in [(min, bounds.min), (max, bounds.max)]:
    expected = u.Vector(*[fn(row) for row in zip(*vertices)])
    assert (expected - bound).length() < (.25 if pbr else .16 if detail else .001)
for name, marker in data["markers"].items():
    x, y, z = marker["origin"]
    position = u.Vector(z, x, y)
    axes = [u.Vector(c, a, b) for a, b, c in marker["axes"]]
    rotation = u.MathLibrary.make_rot_from_xy(axes[2], axes[0])
    socket = mesh.find_socket(name)
    if not socket:
        socket = u.new_object(u.StaticMeshSocket, outer=mesh)
        socket.set_editor_property("socket_name", name)
        socket.set_editor_property("relative_location", position)
        socket.set_editor_property("relative_rotation", rotation)
        mesh.add_socket(socket)
    assert (mesh.find_socket(name).get_editor_property("relative_location") - position).length() < .001
    actual = socket.get_editor_property("relative_rotation")
    assert (u.MathLibrary.get_forward_vector(actual) - axes[2].normal()).length() < .001
    assert (u.MathLibrary.get_right_vector(actual) - axes[0].normal()).length() < .001
    u.log(f"WR socket {name} {position}")
assets.save_loaded_asset(mesh, False)

matlib = u.MaterialEditingLibrary


def material(texture, finish=""):
    name = "M_" + texture.get_name() + finish
    path = base + "/" + name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    mat = tools.create_asset(name, base, u.Material, u.MaterialFactoryNew())
    sample = matlib.create_material_expression(mat, u.MaterialExpressionTextureSample, -500, 0)
    sample.set_editor_property("texture", texture)
    assert matlib.connect_material_property(sample, "RGB", u.MaterialProperty.MP_BASE_COLOR)
    if pbr:
        for i, (tex, sampler, links) in enumerate([
            (maps[0], u.MaterialSamplerType.SAMPLERTYPE_NORMAL, [("RGB", "NORMAL")]),
            (maps[1], u.MaterialSamplerType.SAMPLERTYPE_MASKS,
             [("R", "AMBIENT_OCCLUSION"), ("G", "ROUGHNESS"), ("B", "METALLIC")])
        ]):
            node = matlib.create_material_expression(mat, u.MaterialExpressionTextureSample, -500, 330*(i+1))
            node.set_editor_property("texture", tex)
            node.set_editor_property("sampler_type", sampler)
            for channel, prop in links:
                assert matlib.connect_material_property(node, channel, getattr(u.MaterialProperty, "MP_" + prop))
    elif finish:
        metal, rough = {"Steel": (.35, .37), "Grip": (0., .64)}[finish]
        for y, value, prop in [(290, metal, u.MaterialProperty.MP_METALLIC),
                               (420, rough, u.MaterialProperty.MP_ROUGHNESS)]:
            node = matlib.create_material_expression(mat, u.MaterialExpressionConstant, -350, y)
            node.set_editor_property("r", value)
            assert matlib.connect_material_property(node, "", prop)
    matlib.recompile_material(mat)
    assets.save_loaded_asset(mat, False)
    return mat


def spawn(cls, loc):
    return actors.spawn_actor_from_class(cls, u.Vector(*loc))


def backdrop():
    path = base + "/M_Backdrop"
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
    else:
        mat = tools.create_asset("M_Backdrop", base, u.Material, u.MaterialFactoryNew())
        mat.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        color = matlib.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -300, 0)
        color.set_editor_property("constant", u.LinearColor(.055, .074, .1, 1))
        assert matlib.connect_material_property(color, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
        matlib.recompile_material(mat)
        assets.save_loaded_asset(mat, False)
    wall = actors.spawn_actor_from_object(assets.load_asset("/Engine/BasicShapes/Cube"), u.Vector(0, 60, 0))
    wall.set_actor_scale3d(u.Vector(30, .01, 30))
    wall.static_mesh_component.set_cast_shadow(False)
    wall.static_mesh_component.set_material(0, mat)


def studio(texture, view, location, fov, reference=False):
    variant = "Before" if reference else texture.get_name()
    path = base + "/" + view + variant
    if assets.does_asset_exist(path):
        return
    model = mesh
    if reference:
        model = assets.load_asset("/Game/Reference/Pistol/SM_Stock")
        mats = [assets.load_asset("/Game/Reference/Pistol/M_Restored")]
        assert model and mats[0]
    elif pbr:
        assert len(mesh.get_editor_property("static_materials")) == 1
        mats = [material(texture)]
    elif detail:
        finishes = [str(m.get_editor_property("material_slot_name"))
                    for m in mesh.get_editor_property("static_materials")]
        assert set(finishes) == {"Steel", "Grip"}
        mats = [material(texture, finish) for finish in finishes]
    else:
        mats = [material(texture)]
    assert levels.new_level(path)
    backdrop()
    gun = actors.spawn_actor_from_object(model, u.Vector(0, 0, 0))
    for index, mat in enumerate(mats):
        gun.static_mesh_component.set_material(index, mat)
    camera = spawn(u.CameraActor, location)
    target = u.Vector(0, 1.8, 1) if view == "Grip" else u.Vector(11, 1.8, 3)
    if view == "Mark":
        target = u.Vector(21, -.5, 8.9)
    aim = u.MathLibrary.find_look_at_rotation(u.Vector(*location), target)
    camera.set_actor_rotation(aim, False)
    camera.set_editor_property("auto_activate_for_player", u.AutoReceiveInput.PLAYER0)
    camera.camera_component.set_field_of_view(fov)
    settings = camera.camera_component.get_editor_property("post_process_settings")
    for key, value in [("auto_exposure_min_brightness", 1.0), ("auto_exposure_max_brightness", 1.0),
                       ("auto_exposure_bias", 0.0), ("vignette_intensity", .35)]:
        settings.set_editor_property("override_" + key, True)
        settings.set_editor_property(key, value)
    camera.camera_component.set_editor_property("post_process_settings", settings)
    spawn(u.PlayerStart, (-300, -300, -300))
    lights = [
        (-45, 70, 5, (255, 242, 222)), (-25, -100, 4, (177, 210, 255)),
        (20, 15, 2, (220, 227, 255))]
    if detail:
        lights.append((38, 135, 2.4, (196, 221, 255)))
    for pitch, yaw, intensity, color in lights:
        light = spawn(u.DirectionalLight, (0, 0, 100))
        light.set_actor_rotation(u.Rotator(pitch=pitch, yaw=yaw, roll=0), False)
        component = light.get_component_by_class(u.DirectionalLightComponent)
        component.set_mobility(u.ComponentMobility.MOVABLE)
        component.set_editor_property("intensity", float(intensity))
        component.set_editor_property("light_color", u.Color(*color, 255))
    assert levels.save_current_level()
    u.log("WR saved " + path)


if game:
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    options = u.StaticMeshReductionOptions()
    options.auto_compute_lod_screen_size = False
    options.reduction_settings = [
        u.StaticMeshReductionSettings(percent_triangles=ratio, screen_size=screen)
        for ratio, screen in [(1., 1.), (.45, .32), (.15, .12)]]
    editor.set_lods(mesh, options)
    assert editor.get_lod_count(mesh) == 3
    u.log("WR LOD vertices " + str([editor.get_number_verts(mesh, i) for i in range(3)]))
    mesh.set_material(0, material(textures[0]))
    assets.save_loaded_asset(mesh, False)

for texture in textures:
    if detail:
        studio(texture, "Mark", (14, -30, 12), 32)
        for reference in ((False,) if pbr else (True, False)):
            studio(texture, "Profile", (-23, -78, 20), 32, reference)
            studio(texture, "Angle", (-62, -42, 19), 39, reference)
            studio(texture, "Grip", (-24, -31, 8), 32, reference)
    else:
        studio(texture, "Side", (-23, -78, 20), 32)
        studio(texture, "Oblique", (-62, -42, 19), 39)
