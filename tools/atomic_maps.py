"""AMG painted steel, temper colors and lacquered ammunition markings."""
from pathlib import Path
import numpy as np
from acid_maps import cubic

folder=Path(__file__).resolve().parents[1]/'build/atomic82'
sheets={'atomicgun':('Game',512),'atomicgun_ammo':('Ammo',256),'atomicgun_item':('World',512)}
# A narrow rail to the right of each padded source painting supplies machined trim.
finishes=[((31,32,32),176,58),((74,76,69),121,170),((155,167,176),86,221),
          ((94,80,49),130,157),((137,38,19),95,28)]
size=3968

def generate(name,prefix,w):
    rng=np.random.default_rng(82)
    src=np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(w,w,3)[::-1,:,::-1].astype('f')/255
    x,indices,weights=cubic(w,size)
    row=np.einsum('ijkc,jk->ijc',src[:,indices],weights)
    atlas=[np.full((4096,4096,3),v,np.uint8) for v in [(44,43,35),(128,128,255),(255,145,0)]]
    grain=rng.standard_normal((size,size),dtype='f')
    scores=np.zeros_like(grain)
    v,u=np.mgrid[-32:33,-32:33]
    for _ in range(2150):
        i,j=rng.integers(size-65,size=2)
        angle=rng.uniform(0,np.pi)
        line=np.exp(-1.3*(u*np.cos(angle)+v*np.sin(angle))**2-(u*u+v*v)/360)
        scores[i:i+65,j:j+65]+=line*rng.uniform(.35,1)
    for i in range(0,size,128):
        j=min(i+128,size)
        start=max(0,i-8)
        block=slice(start,j+8)
        rgb=np.einsum('ijkc,ij->ikc',row[indices[block]],weights[block]).clip(0,1)
        r,g,b=rgb.transpose(2,0,1)
        y=x[block,None]
        lum=rgb.mean(2)
        blur=sum(np.roll(lum,d,axis=k) for d in (-5,5) for k in (0,1))*.25
        edge=(lum-blur).clip(-.11,.11)
        noise=grain[block]
        scratch=scores[block].clip(0,1)
        brush=np.sin(9*x+.7*np.sin(2*x+.12*y))*.5+np.sin(5.6*x+.12*y)*.5
        mottling=np.sin(.34*x+.29*y)*np.sin(.24*x-.38*y)
        # Retain the stencil, red lettering, radiation symbols and painted tip.
        ink=((r>1.45*g)&(r>.22))|((r>1.6*b)&(g>1.6*b)&(g>.41))
        if prefix=='Ammo':
            ink|=((y>152)&(x>124)&(lum>.56))|((x<121)&(y<146)&(r>1.7*g))
        if prefix=='World':
            ink|=((x>280)&(x<350)&(y<129)&(y>82))|((x>179)&(x<263)&(y>265)&(y<361))
        # The warm panels are painted. Cool steel, fasteners and bare rails catch light.
        steel=np.clip((b-r+.026)*8+(lum-.32)*2.1,0,1)
        steel=np.where(ink,0,steel)
        recess=np.clip((.094-lum)*10,0,1)
        wear=np.clip(3*edge+.53*scratch,0,1)*(~ink)
        base=rgb*.92+.044+(.48*edge+.012*noise+.018*mottling*(1-steel)
                            +.011*brush*steel+.14*wear)[:,:,None]
        base=np.where(ink[:,:,None],rgb,base)
        metallic=np.where(ink,.02,.17+.68*steel+.28*wear)
        roughness=np.where(ink,.46,.55-.24*steel+.07*recess+.041*noise+.043*mottling-.14*wear)
        relief=.45*lum+.76*edge+.023*noise+.018*brush*steel-.24*scratch+.027*ink
        dy,dx=np.gradient(relief)
        n=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
        n=.5+.5*n/np.linalg.norm(n,axis=2,keepdims=True)
        orm=np.stack([.93-.18*recess+.07*lum,roughness,metallic],axis=2)
        for out,img in zip(atlas,(base,n,orm)):
            out[i:j,:size]=np.clip(img[i-start:j-start]*255+.5,0,255)
    for i,(rgb,rough,metal) in enumerate(finishes):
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
    for name,(prefix,w) in sheets.items():generate(name,prefix,w)
