"""Translucent surface materials for the local ACD preview."""
import unreal as u

# These names match the source template's separate velocity tags.
rates={'BubblesSlow':-.43,'BubblesFast':-.89}
surfaces={'Glass':((.1,.24,.14),.12,0.,.085),
          'Liquid':((.006,.36,.001),.64,.52,.18),
          'Tubing':((.024,.37,.008),.79,.34,.14)}

def materials(base,assets,tools,load):
    lib=u.MaterialEditingLibrary
    prop=u.MaterialProperty
    bubble_tex=load('pwp_acd_bubbles.bmp')
    result={}
    for name in [*surfaces,*rates]:
        label='M_'+name
        path=base+'/'+label
        if assets.does_asset_exist(path):
            result[name]=assets.load_asset(path)
            continue
        m=tools.create_asset(label,base,u.Material,u.MaterialFactoryNew())
        m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property('used_with_skeletal_mesh',True)
        m.set_editor_property('two_sided',name!='Glass')
        if name in rates:
            m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
        else:
            m.set_editor_property('translucency_lighting_mode',
                                  u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)

        def node(cls,x,y,**attrs):
            exp=lib.create_material_expression(m,cls,x,y)
            for key,value in attrs.items():exp.set_editor_property(key,value)
            return exp

        def link(src,dst,pin,channel=''):
            assert lib.connect_material_expressions(src,channel,dst,pin),pin

        def out(src,target):
            assert lib.connect_material_property(src,'',target),target

        def tint(rgb,x,y):
            return node(u.MaterialExpressionConstant3Vector,x,y,constant=u.LinearColor(*rgb,1.))

        if name in rates:
            scroll=node(u.MaterialExpressionPanner,-1120,0,speed_y=rates[name])
            tex=node(u.MaterialExpressionTextureSample,-880,0,texture=bubble_tex)
            link(scroll,tex,'UVs')
            gain=node(u.MaterialExpressionMultiply,-520,0,const_b=5.)
            link(tex,gain,'A','G')
            out(gain,prop.MP_OPACITY)
            out(tint((.78,1.9,.32),-510,290),prop.MP_EMISSIVE_COLOR)
        else:
            rgb,alpha,glow,rough=surfaces[name]
            out(tint(rgb,-500,0),prop.MP_BASE_COLOR)
            out(node(u.MaterialExpressionConstant,-500,220,r=rough),prop.MP_ROUGHNESS)
            if glow:out(tint(tuple(v*glow for v in rgb),-500,360),prop.MP_EMISSIVE_COLOR)
            if name=='Glass':
                opacity=node(u.MaterialExpressionFresnel,-500,550,
                             exponent=4.,base_reflect_fraction=alpha)
            else:
                opacity=node(u.MaterialExpressionConstant,-500,550,r=alpha)
            out(opacity,prop.MP_OPACITY)
        lib.recompile_material(m)
        assets.save_loaded_asset(m,False)
        result[name]=m
        u.log('WR ACD material '+name)
    return result
