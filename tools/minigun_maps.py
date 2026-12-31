"""Visual-only 4K atlas for the existing local Minigun78 game model."""
from pathlib import Path
import numpy as np

folder=Path(__file__).resolve().parents[1]/'build/minigun78'
rng=np.random.default_rng(78)
color,normal,orm=[np.empty((4096,4096,3),np.uint8) for _ in range(3)]
color[:]=[65,65,65]
normal[:]=[128,128,255]
orm[:]=[245,145,30]

def pack(a):
    return np.clip(a*255+.5,0,255).astype(np.uint8)

def paint(name,w,h,scale,left):
    src=np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(h,w,3)[::-1,:,::-1]/255.
    width,height=w*scale,h*scale
    x=(np.arange(width)[None,:]+.5)/scale-.5
    X=np.floor(x).astype(int)
    u=(x-X)[:,:,None]
    for i in range(0,height,128):
        j=min(height,i+128)
        y=(np.arange(i,j)[:,None]+.5)/scale-.5
        Y=np.floor(y).astype(int)
        v=(y-Y)[:,:,None]
        def sample(a,b):
            return src[(Y+a).clip(0,h-1),(X+b).clip(0,w-1)]
        rgb=(1-v)*((1-u)*sample(0,0)+u*sample(0,1))+v*((1-u)*sample(1,0)+u*sample(1,1))
        r,g,b=rgb.transpose(2,0,1)
        lum=rgb.mean(2)
        wood=(r>1.29*g)&(r>1.22*b)&(r>.18) if name=='minigun' else np.zeros(lum.shape,bool)
        grain=np.sin(y*4+np.sin(x*.11))+.35*np.sin(y*9+x*.19)
        brushed=np.sin(y*9+.4*np.sin(x*.24))
        grit=rng.normal(0,1,lum.shape)
        fleck=np.maximum(0,np.sin(4.3*x+1.2*y)+np.sin(.12*x-.04*y)-1.94)
        relief=np.where(wood,.045*grain,.015*brushed-.22*fleck)+.025*grit
        finish=np.where(wood[:,:,None],rgb+(.012*grain)[:,:,None],rgb*.99+.04+(.012*brushed+.14*fleck)[:,:,None])
        finish+=.008*grit[:,:,None]
        dy,dx=np.gradient(.35*lum+relief)
        vec=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
        area=np.s_[i:j,left:left+width]
        color[area]=pack(finish)
        normal[area]=pack(.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True))
        rough=np.where(wood,.58+.03*grain,.43+.07*brushed)
        metallic=np.where(wood,.015,.46)
        orm[area]=pack(np.stack([.91+.09*lum,np.clip(rough,0,1),metallic],axis=2))

paint('minigun',512,512,6,0)
paint('minigun_ammo',128,256,8,3072)
# Additional lip and recess islands in the unused lower atlas margin.
for i,(rgb,rough) in enumerate([((12,15,18),176),((69,76,82),107),((151,155,153),83)]):
    left=6*(56+i*96)
    color[3294:3690,left:left+240]=np.clip(rgb+rng.normal(0,2,(396,240,1)),0,255)
    orm[3294:3690,left:left+240]=[235,rough,218]
for name,arr in [('Game',color),('Game_N',normal),('Game_ORM',orm)]:
    header=bytearray(18)
    header[2],header[13],header[15],header[16],header[17]=2,16,16,24,32
    (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
