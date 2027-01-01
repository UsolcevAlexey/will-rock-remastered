"""Generate local UE5 particle masks and vertex-driven materials for #18."""
from pathlib import Path
import math
import struct
import unreal as u

base = '/Game/Reference/WeaponFX18'
folder = Path(__file__).resolve().parents[1]/'build/arsenal18'
folder.mkdir(parents=True, exist_ok=True)
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary


def mask(tile, x, y):
    # One tile per billboard type, matching WRWeaponFX.cpp. Leave transparent
    # borders for bilinear filtering and a variable amount of soft feathering.
    sin, cos, exp = math.sin, math.cos, math.exp
    radius = math.hypot(x, y)
    fade = min(1., max(0., (1-radius)*6))
    if tile < 4:
        # Curl the noise field around the rising smoke's axis.
        a = 2.3*radius + tile*1.8
        s, t = x*cos(a)-y*sin(a), y*cos(a)+x*sin(a)
        s += .12*sin(7*t+tile)
        t += .16*sin(5*s-2*tile)
        n = .45 + .16*sin(8*s+5*t) + .11*cos(17*t+3*s)
        n += .09*sin(23*s+8*t) + .05*sin(44*t-13*s) + .03*cos(78*s)
        return fade*n*max(0, 1-radius**1.6)
    if tile == 4:  # hot flash
        a = math.atan2(y, x)
        return fade*exp(-radius*(5.5+1.8*cos(7*a)+1.7*sin(5*a)))*1.8
    if tile == 5:  # soft light
        return fade*exp(-7*radius*radius)
    if tile == 6:  # spark
        return fade*exp(-20*y*y-2*x*x)
    if tile == 7:  # impact wave
        return fade*exp(-380*(radius-.76)**2)
    if tile == 8:  # liquid bead with glint
        return fade*min(1., .5+exp(-80*((x-.3)**2+(y+.45)**2)))
    if tile == 9:  # narrow filament
        return fade*exp(-44*(y-.085*sin(8*x))**2)
    if tile == 10:  # stone splinter
        return float(abs(x)+1.3*abs(y+.12*x) < .79)
    return 0.


def atlas():
    name = 'T_Bursts'
    path = base+'/'+name
    file = folder/(name+'.tga')
    n = 128
    if not assets.does_asset_exist(path):
        data = bytearray(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,4*n,4*n,24,32))
        for j in range(4*n):
            for i in range(4*n):
                v = mask(j//n*4+i//n, (i%n+.5)*2/n-1, (j%n+.5)*2/n-1)
                data.extend([int(255*max(0.,min(1.,v)))]*3)
        file.write_bytes(data)
        task = u.AssetImportTask()
        task.filename = str(file)
        task.destination_path = base
        task.automated = task.save = True
        tools.import_asset_tasks([task])
    tex = assets.load_asset(path)
    assert tex
    tex.set_editor_property('srgb',False)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property('never_stream',True)
    tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assets.save_loaded_asset(tex,False)
    return tex


def material(name, texture, mode):
    path = base+'/'+name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    m = tools.create_asset(name,base,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('two_sided',True)
    m.set_editor_property('blend_mode',mode)

    def node(cls,x,y,**kwargs):
        exp = lib.create_material_expression(m,cls,x,y)
        for attr,value in kwargs.items():
            exp.set_editor_property(attr,value)
        return exp

    def link(src,channel,dst,pin):
        assert lib.connect_material_expressions(src,channel,dst,pin),pin

    def out(src,prop):
        assert lib.connect_material_property(src,'',prop),prop

    p = u.MaterialProperty
    tint = node(u.MaterialExpressionVertexColor,-850,0)
    if mode == u.BlendMode.BLEND_OPAQUE:
        out(tint,p.MP_BASE_COLOR)
        out(node(u.MaterialExpressionConstant,-300,200,r=.64),p.MP_METALLIC)
        out(node(u.MaterialExpressionConstant,-300,400,r=.29),p.MP_ROUGHNESS)
    else:
        m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
        glow = mode == u.BlendMode.BLEND_ADDITIVE
        tex = node(u.MaterialExpressionTextureSample,-850,370,texture=texture,
                   sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        color = node(u.MaterialExpressionMultiply,-300,0,const_b=9. if glow else .7)
        link(tint,'',color,'A')
        out(color,p.MP_EMISSIVE_COLOR)
        opacity = node(u.MaterialExpressionMultiply,-510,290)
        link(tint,'A',opacity,'A')
        link(tex,'R',opacity,'B')
        fade = node(u.MaterialExpressionDepthFade,-260,290,fade_distance_default=1.5 if glow else 8.)
        link(opacity,'',fade,'Opacity')
        out(fade,p.MP_OPACITY)
    lib.recompile_material(m)
    assets.save_loaded_asset(m,False)
    return m


texture = atlas()
for label,mode in [('M_Smoke',u.BlendMode.BLEND_TRANSLUCENT),('M_Fire',u.BlendMode.BLEND_ADDITIVE),
                   ('M_Case',u.BlendMode.BLEND_OPAQUE)]:
    result = material(label,texture,mode)
    assert result.get_editor_property('blend_mode') == mode
    if mode != u.BlendMode.BLEND_OPAQUE:
        assert texture in lib.get_material_used_textures(result)
    u.log('WR #18 FX ready '+label)

# The earlier range imported the shot and reload only.
wave = folder.parent/'wrtest/dg/sounds/wpn_colt_drop_shell.wav'
if not assets.does_asset_exist('/Game/Range55/'+wave.stem):
    task = u.AssetImportTask()
    task.filename = str(wave)
    task.destination_path = '/Game/Range55'
    task.automated = task.save = True
    tools.import_asset_tasks([task])
assert assets.does_asset_exist('/Game/Range55/'+wave.stem)
