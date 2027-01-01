"""High-resolution PBR sets for the three source MDG paintings and the world variants."""
from pathlib import Path
import numpy as np
from acid_maps import cubic

folder=Path(__file__).resolve().parents[1]/'build/medusa81'
# Keep the original three sheets independent. Reserve an edge strip for new bevels.
sheets={'Game':{'meduza01':(0,0,3968,512)},
        'Tank':{'meduza02':(0,0,3968,512)},
        'Control':{'meduza03':(0,0,3968,512)},
        'World':{'itemmedu01':(0,0,2048,512),'itemmedu01a':(2048,0,1920,256),
                 'meduza02it':(2048,1920,1920,256)}}
finishes=[((26,25,32),181,31),((63,70,83),116,188),((165,177,185),79,227),
          ((96,65,41),109,181),((102,18,18),106,48)]

def paint(name,layout,atlas,rng,folder):
    left,top,size,w=layout
    src=np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(w,w,3)[::-1,:,::-1].astype('f')/255
    x,idx,c=cubic(w,size)
    horizontal=np.einsum('ijkc,jk->ijc',src[:,idx],c)
    # Sparse worn edges, nickel scuffs and granular hammering in the old enamel.
    fine=rng.standard_normal((size,size),dtype='f')
    marks=np.zeros_like(fine)
    yy,xx=np.mgrid[-23:23,-23:23]
    for _ in range(size//3):
        a,b=rng.integers(0,size-46,2)
        theta=rng.uniform(-1.5,1.5)
        line=np.exp(-(xx*np.sin(theta)+yy*np.cos(theta))**2-(xx*xx+yy*yy)/190)
        marks[a:a+46,b:b+46]+=line*rng.uniform(.25,1)
    for i in range(0,size,128):
        j=min(i+128,size)
        start=max(0,i-3)
        block=slice(start,j+3)
        rgb=np.einsum('ijkc,ij->ikc',horizontal[idx[block]],c[block]).clip(0,1)
        r,g,b=rgb.transpose(2,0,1)
        y=x[block,None]
        lum=rgb.mean(2)
        # Recessed highlights from the original artwork remain registered to its UVs.
        blur=sum(np.roll(lum,d,axis=k) for d in (-2,2) for k in (0,1))*.25
        edge=(lum-blur).clip(-.12,.12)
        scuff=marks[block].clip(0,1)
        noise=fine[block]
        grain=np.sin(x*11+np.sin(.12*y))*.65+np.sin(x*6.7+.05*y)*.35
        flake=np.sin(.45*x+.13*y)*np.sin(.34*y-.1*x)
        copper=(r>1.3*g)&(g>1.25*b)&(r>.25)
        red=(r>1.6*g)&(r>1.45*b)&(r>.18)
        if name in ('meduza02','meduza02it'):
            emblem=(x/w>.222)&(x/w<.38)&(y/w>.42)&(y/w<.64)&(lum<.29)
            polished=~emblem
            # Preserve the skull and its yellow diamond, temper the baked white band.
            dye=(x/w>.22)&(x/w<.38)&(y/w>.415)&(y/w<.64)&(b<.8*r)
            color=np.where((emblem|dye)[:,:,None],rgb,.64*rgb+.155)
            metal=np.where(emblem|dye,.02,.78)
            rough=np.where(emblem,.62,.35+.045*flake)
            height=.24*lum-.035*emblem+.023*noise+.022*flake
        elif name=='newhand01':
            # The legacy skin has its own cloth island and no metallic paint.
            cloth=(x<174)&(y<284)&(b>r)
            weave=np.sin(x*16)*np.cos(y*16)
            rough=np.where(cloth,.77,.56-.08*lum)
            height=.32*lum+np.where(cloth,.036*weave+.013*noise,.016*noise)
            color=rgb
            metal=np.zeros_like(lum)
            polished=False
            scuff=np.zeros_like(lum)
        else:
            polished=(lum>.53)|copper
            color=rgb*.89+.04
            metal=np.where(red,.04,np.where(polished,.8,.44+.32*lum))
            rough=np.where(red,.31,np.where(polished,.29,.49+.04*flake))
            height=.57*lum+.028*noise+.023*flake
        relief=height+.43*edge+.02*grain*polished-.16*scuff
        dy,dx=np.gradient(relief)
        normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
        normal=.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
        color=color+(.5*edge+.009*noise+.008*grain*polished+.082*scuff)[:,:,None]
        orm=np.stack([.865+.135*lum,rough+.032*noise-.09*scuff,metal],axis=2)
        for out,img in zip(atlas,(color,normal,orm)):
            out[top+i:top+j,left:left+size]=np.clip(img[i-start:j-start]*255+.5,0,255)

def generate(prefix,regions,folder=folder):
    rng=np.random.default_rng(81)
    atlas=[np.full((4096,4096,3),v,np.uint8) for v in [(40,40,44),(128,128,255),(255,145,0)]]
    for name,layout in regions.items():paint(name,layout,atlas,rng,folder)
    for i,(rgb,rough,metal) in enumerate(finishes if prefix!="Hands" else ()):
        area=np.s_[i*800+32:i*800+736,3984:4080]
        noise=rng.standard_normal((704,96))
        atlas[0][area]=np.clip(rgb+noise[:,:,None]*2,0,255)
        atlas[2][area]=np.stack([243+noise,rough+noise*5,metal+noise*2],axis=2)
    for suffix,arr in zip(('','_N','_ORM'),atlas):
        header=bytearray(18)
        header[2],header[13],header[15],header[16],header[17]=2,16,16,24,32
        (folder/(prefix+suffix+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
    print('WR generated',prefix,flush=True)

if __name__=='__main__':
    for prefix,regions in sheets.items():generate(prefix,regions)
