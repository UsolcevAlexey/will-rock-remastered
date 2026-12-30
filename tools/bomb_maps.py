"""Local 4K PBR reconstruction of the original bomb atlas."""
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parents[1]/'build/bomb77'
src = np.fromfile(folder/'stock.bmp',np.uint8,offset=54).reshape(512,512,3)[::-1,:,::-1]/255.
rng = np.random.default_rng(77)
size = 4096
color,normal,orm = [np.empty((size,size,3),np.uint8) for i in range(3)]
height = np.empty((size,size),np.float32)
x = (np.arange(size)[None,:]+.5)/8-.5
X = np.floor(x).astype(int)
u = (x-X)[:,:,None]


def pack(a):
    return np.clip(a*255+.5,0,255).astype(np.uint8)


for i in range(0,size,128):
    y = (np.arange(i,i+128)[:,None]+.5)/8-.5
    Y = np.floor(y).astype(int)
    v = (y-Y)[:,:,None]

    def sample(a,b):
        return src[(Y+a).clip(0,511),(X+b).clip(0,511)]

    rgb = (1-v)*((1-u)*sample(0,0)+u*sample(0,1))+v*((1-u)*sample(1,0)+u*sample(1,1))
    r,g,b = rgb.transpose(2,0,1)
    lum = rgb.mean(2)
    plug = ((x-80)**2+(y-124)**2)<65**2
    bronze = (x>160)&(x<356)&(y>51)&(y<197)
    stripe = ((y>346)&(y<372)&(x>86))|((x>70)&(x<87)&(y>=205))
    # Preserve the worn stencil and serial numbers. Separate paint from chips.
    ink = np.clip((r-.31)*3.2,0,1)
    enamel = rgb*[.78,.82,.83]+[.096,.103,.071]
    marked = rgb*[1.04,1.02,.93]+[.038,.033,.024]
    finish = enamel+(marked-enamel)*ink[:,:,None]
    finish = np.where(plug[:,:,None],rgb*.67+[.091,.102,.107],finish)
    finish = np.where(bronze[:,:,None],rgb*.5+[.32,.194,.073],finish)
    micro = rng.normal(0,1,lum.shape)
    mottling = np.sin(.38*x+.19*y)*np.cos(.081*y-.17*x)+np.cos(.053*y-.091*x)
    scratch = np.maximum(0,np.cos(3.21*x+.63*y+.45*np.sin(.043*x))-.982)*np.maximum(0,np.sin(.41*y-1.6*x))
    chip = np.clip((.058-lum)*9+.105*mottling+9*scratch-.29,0,1)
    chip = np.where(plug|bronze,0,chip)
    patina = .009*micro+.005*mottling+1.1*scratch
    finish += patina[:,:,None]+chip[:,:,None]*[.21,.19,.16]
    rough = np.where(plug|bronze,.33,.53-.09*ink)+.026*micro+.031*mottling-.19*chip
    metal = np.where(plug|bronze,.87,.13+.75*chip)
    rows = slice(i,i+128)
    color[rows] = pack(finish)
    height[rows] = .033*micro+.028*mottling+.15*ink+.56*lum-.33*chip-6*scratch+.04*stripe
    orm[rows] = pack(np.stack([.87+.13*np.clip(6*lum,0,1),rough,metal],axis=2))
for i in range(0,size,128):
    dy,dx = np.gradient(height[max(0,i-1):i+129])
    mid = slice(int(i>0),int(i>0)+128)
    vec = np.stack([-dx[mid],-dy[mid],np.ones_like(dx[mid])],axis=2)
    normal[i:i+128] = pack(.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True))

# Use the blank strip between the source painting and the upper stencils.
for i,(rgb,rough,metal) in enumerate([
    ((22,22,18),168,65),((58,60,55),105,212),((145,143,127),89,224),
    ((109,72,37),108,215),((176,123,62),87,225),((61,60,33),134,56),
    ((48,44,32),146,117),((88,87,68),110,165)]):
    region = np.s_[1664:1856,800+400*i:1152+400*i]
    y,xs = np.indices((192,352))
    wear = rng.normal(0,2.4,xs.shape)+1.4*np.sin(y*.95)
    color[region] = np.clip(rgb+wear[:,:,None],0,255)
    orm[region] = [240,rough,metal]
    normal[region] = [128,128,255]
for name,arr in [('Game',color),('Game_N',normal),('Game_ORM',orm)]:
    header = bytearray(18)
    header[2],header[13],header[15],header[16],header[17] = 2,16,16,24,32
    (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
