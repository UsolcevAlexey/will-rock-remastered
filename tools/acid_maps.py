"""ACD surface atlas, retaining original painted motifs and separate bubble UVs."""
from pathlib import Path
import numpy as np

folder=Path(__file__).resolve().parents[1]/'build/acid80'
tiles={'acid_rifle1':(0,0,3072),'acid_ammo':(3072,0,1024)}
# Additional UV regions for the inset rims, ferrules and seals.
finishes=[((28,31,36),180,20),((80,87,96),100,202),((173,179,185),75,221),
          ((63,51,44),123,160),((32,53,35),133,25)]

def cubic(w,size):
    x=(np.arange(size)-7.5)*w/(size-16)-.5
    i=np.floor(x).astype(int)
    t=x-i
    weights=np.stack([-.5*t*(1-t)**2,1-2.5*t*t+1.5*t**3,
                      .5*t+2*t*t-1.5*t**3,-.5*t*t*(1-t)],axis=1)
    return x,(i[:,None]+np.arange(-1,3)).clip(0,w-1),weights.astype('f')

def paint(name,atlas,rng):
    left,top,size=tiles[name]
    w=1024 if name=='acid_rifle1' else 512
    src=np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(w,w,3)[::-1,:,::-1].astype('f')/255
    x,idx,c=cubic(w,size)
    horizontal=np.einsum('ijkc,jk->ijc',src[:,idx],c)
    # Use a continuous relief field with overlapping strips for gradients.
    grit=rng.standard_normal((size,size),dtype='f')
    wear=np.zeros_like(grit)
    yy,xx=np.mgrid[-24:24,-24:24]
    for _ in range(w*2):
        a,b=rng.integers(0,size-48,2)
        t=rng.uniform(-1.3,1.3)
        wear[a:a+48,b:b+48]+=np.exp(-(xx*np.sin(t)+yy*np.cos(t))**2-(xx**2+yy**2)/200)*rng.uniform(.12,1)
    for i in range(0,size,128):
        j=min(i+128,size)
        start=max(0,i-1)
        block=slice(start,j+1)
        rgb=np.einsum('ijkc,ij->ikc',horizontal[idx[block]],c[block]).clip(0,1)
        r,g,b=rgb.transpose(2,0,1)
        value=rgb.mean(axis=2)
        u,v=x/w,x[block,None]/w
        chemical=(g>r*1.45)&(g>b*1.35)&(g>.15)
        if w==1024:
            chrome=((u<.14)&(v<.41))|((u>.21)&(u<.79)&(v>.545)&(v<.67))|((v>.68)&(v<.81)&(u>.2)&(u<.47))
            dial=((u-.142)**2+(v-.76)**2<.0032)
            rubber=(value<.18)&(u>.58)&(v<.5)
        else:
            chrome=(v<.77)&(u>.1)&(u<.9)
            dial=chemical
            rubber=(v<.76)&~chrome
        brush=np.sin(x[block,None]*7.3+.5*np.sin(x*.21))*.6+np.sin(x[block,None]*4+x*.07)*.4
        micro=grit[block]
        scuff=wear[block].clip(0,1)
        patina=np.sin(x*.032+x[block,None]*.062)*np.sin(x*.017-x[block,None]*.037)
        # Reduce baked specular contrast on the original polished stripes.
        base=np.where(chrome[:,:,None],.58*rgb+.22,rgb*.97+.018)
        tint=.008*micro+.014*brush*chrome+.009*patina+.09*scuff
        color=np.where(chemical[:,:,None],rgb,base+tint[:,:,None])
        rough=np.where(chrome,.29+.04*brush,.465+.044*patina)
        metal=np.where(chrome,.84,.55+.18*value)
        rough=np.where(rubber,.74,np.where(chemical|dial,.22,rough))+.022*micro-.12*scuff
        metal=np.where(chemical|rubber|dial,.015,metal)
        height=.47*value+.017*micro+.014*brush*chrome-.16*scuff
        dy,dx=np.gradient(height)
        normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
        normal=.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
        orm=np.stack([.85+.15*value,rough,metal],axis=2)
        for target,image in zip(atlas,(color,normal,orm)):
            target[top+i:top+j,left:left+size]=np.clip(image[i-start:j-start]*255+.5,0,255)

if __name__=='__main__':
    rng=np.random.default_rng(80)
    atlas=[np.full((4096,4096,3),v,np.uint8) for v in [(45,48,43),(128,128,255),(255,150,0)]]
    for name in tiles:paint(name,atlas,rng)
    for i,(color,rough,metal) in enumerate(finishes):
        region=np.s_[3200:3968,i*800:i*800+768]
        noise=rng.standard_normal((768,768))
        atlas[0][region]=np.clip(color+noise[:,:,None]*2,0,255)
        atlas[2][region]=np.stack([240+noise,rough+noise*6,metal+noise*2],axis=2)
    for name,arr in zip(('Game','Game_N','Game_ORM'),atlas):
        header=bytearray(18)
        header[2],header[13],header[15],header[16],header[17]=2,16,16,24,32
        (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
