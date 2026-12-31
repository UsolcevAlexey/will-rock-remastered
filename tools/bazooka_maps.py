"""Build a padded local atlas for the five original BSK texture regions."""
from pathlib import Path
import numpy as np

folder=Path(__file__).resolve().parents[1]/'build/bazooka79'
# Coordinates in top-left pixels. Each island has an eight pixel gutter.
tiles={'w_gran_t':(0,0,2048),'w_gran2':(2048,0,2048),
       'lr_baz_1':(0,2048,1024),'lr_baz_2':(1024,2048,1024),'g_rok01':(2048,2048,1024)}
# Dark wells, blued steel, rubbed edges, olive enamel and shadowed seams.
finishes=[((16,19,18),179,38),((66,73,78),101,210),((166,165,146),82,226),
          ((73,83,40),120,42),((39,47,23),150,45)]

def pack(a):
    return np.clip(255*a+.5,0,255).astype(np.uint8)

def paint(name,atlas,rng):
    left,top,size=tiles[name]
    w=size//4
    src=np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(w,w,3)[::-1,:,::-1]/255.
    # Cubic interpolation retains the painted edges, lettering and small fasteners.
    x=(np.arange(size)-7.5)*w/(size-16)-.5
    i=np.floor(x).astype(int)
    t=x-i
    weights=np.stack([-.5*t*(1-t)**2,1-2.5*t*t+1.5*t**3,
                      .5*t+2*t*t-1.5*t**3,-.5*t*t*(1-t)],axis=1)
    idx=(i[:,None]+np.arange(-1,3)).clip(0,w-1)
    horizontal=np.einsum('ijkc,jk->ijc',src[:,idx],weights)
    rgb=np.einsum('ijkc,ij->ikc',horizontal[idx],weights)
    r,g,b=rgb.transpose(2,0,1)
    lum=rgb.mean(2)
    wood=(r>1.28*g)&(g>1.25*b)&(r>.15) if name in ('w_gran_t','lr_baz_2') else np.zeros_like(r,bool)
    y=x[:,None]
    if name=='w_gran_t':
        wood|=(x>195)&(x<248)&(y>277)&(y<388)
    enamel=(g>b*1.18)&(g>r*.98)&(g>.05)&~wood
    stripe=(r>1.35*g)&~wood
    grain=np.sin(x*3+np.sin(y*.19)+np.sin(y*.061+x*.31))
    brushed=np.sin(y*8+np.sin(x*.09))*.5+np.sin(y*4.3+x*.017)*.3
    noise=rng.standard_normal(lum.shape)
    # Sparse fine scratches with varying directions and tapered ends.
    scuff=np.zeros_like(lum)
    for _ in range(w*2):
        a,b0=rng.integers(0,size-48,2)
        t0=rng.uniform(-1.5,1.5)
        yy,xx=np.mgrid[-24:24,-24:24]
        line=np.exp(-((xx*np.sin(t0)+yy*np.cos(t0))**2)-(xx**2+yy**2)/200)
        scuff[a:a+48,b0:b0+48]+=line*rng.uniform(.15,1)
    relief=np.where(wood,.065*grain,.013*brushed)-.105*scuff+.013*noise
    dy,dx=np.gradient(.55*lum+relief)
    vec=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
    rough=np.where(wood,.61+.05*grain,np.where(enamel,.48,.34+.045*brushed))
    wear=np.clip(scuff+np.maximum(lum-.69,0)*1.8,0,1)
    metal=np.where(wood,.005,np.where(enamel|stripe,.07+.73*wear,.62))
    orm=np.stack([.86+.14*lum,rough+.09*(1-lum)+.035*noise-.11*wear,metal],axis=2)
    # Keep the wood warm as the source highlight crosses the cylindrical grip.
    if name=='w_gran_t':
        rgb[wood]*=[1.0,.94,.9]
    tint=.006*noise+.09*scuff+np.where(wood,.023*grain,.009*brushed)
    maps=(rgb*.95+.026+tint[:,:,None],.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True),orm)
    for target,values in zip(atlas,maps):
        target[top:top+size,left:left+size]=pack(values)

if __name__=='__main__':
    rng=np.random.default_rng(79)
    atlas=[np.full((4096,4096,3),v,np.uint8) for v in [(45,48,43),(128,128,255),(255,150,0)]]
    for name in tiles:
        paint(name,atlas,rng)
    for i,(rgb,rough,metal) in enumerate(finishes):
        area=np.s_[3220:3988,i*800:i*800+768]
        noise=rng.standard_normal((768,768))
        atlas[0][area]=np.clip(rgb+noise[:,:,None]*2,0,255)
        atlas[2][area]=np.stack([239+noise,rough+noise*6,metal+noise*2],axis=2)
    for name,arr in zip(('Game','Game_N','Game_ORM'),atlas):
        header=bytearray(18)
        header[2],header[13],header[15],header[16],header[17]=2,16,16,24,32
        (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
