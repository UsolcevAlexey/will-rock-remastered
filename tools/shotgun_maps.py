"""Generate local DirectX PBR maps for the original shotgun or machine gun UVs."""
from pathlib import Path
import sys
import numpy as np

machine = '--machine' in sys.argv
folder = Path(__file__).resolve().parents[1]/'build'/('machine75' if machine else 'shotgun74')
# Native BGR rows in the local bitmap are bottom-up and sRGB encoded.
src = np.fromfile(folder/'stock.bmp',np.uint8,offset=54).reshape(512,512,3)[::-1,:,::-1]/255.
rng = np.random.default_rng(74)
size = 4096
color,normal,orm = [np.empty((size,size,3),np.uint8) for _ in range(3)]
height = np.empty((size,size),np.float32)
x = (np.arange(size,dtype=np.float32)[None,:]+.5)/8-.5
X = np.floor(x).astype(int)
u = x-X
def pack(a):
    return np.clip(a*255+.5,0,255).astype(np.uint8)

for start in range(0,size,128):
    rows = slice(start,start+128)
    y = (np.arange(start,start+128,dtype=np.float32)[:,None]+.5)/8-.5
    Y = np.floor(y).astype(int)
    v = y-Y
    def sample(i,j):
        return src[(Y+j).clip(0,511),(X+i).clip(0,511)]
    a = sample(0,0)*(1-u[:,:,None])+sample(1,0)*u[:,:,None]
    b = sample(0,1)*(1-u[:,:,None])+sample(1,1)*u[:,:,None]
    rgb = a*(1-v[:,:,None])+b*v[:,:,None]
    lum = rgb.mean(axis=2)
    stock = (x<290)&(y<181)&(rgb[:,:,0]>rgb[:,:,2])
    fore = (x>293)&(x<365)&(y<218)
    wood = stock|fore
    blue = (x>=371)&(x<=504)&(y<420)
    if machine:
        stock = (x>331)&(y>394)&(x<483)&(rgb[:,:,0]>rgb[:,:,2])
        fore = (x>438)&(y>74)&(y<190)&(rgb[:,:,0]>rgb[:,:,2])
        wood = stock|fore
        blue = (x<160)&(y<398)
    # Follow the length of each board. Warp grain around the wrist of the stock.
    along = np.where(fore,y,x)
    across = np.where(fore,x,y+.21*x)
    phase = across+.82*np.sin(.039*along+.24*across)+1.8*np.sin(.045*across-.018*along)
    fiber = np.sin(phase*3.9)+.52*np.sin(phase*8.6+.25*np.cos(.38*along))
    grit = rng.standard_normal(lum.shape,dtype=np.float32)
    scratch = np.maximum(0,np.sin(x*.7+y*3.2)+np.sin(1.19*x+5.2*y)-1.95)
    # Fine bluing and sparse machining marks over the old finish.
    brush = np.where(blue,np.sin(x*10+y*.12),np.sin(y*11+x*.21))
    grain = .015*grit+.008*brush+.77*scratch
    pores = .023*fiber+.012*grit+.016*np.sin(.48*phase)
    # Worn side panels retain the original case colors. The tube's baked
    # highlight is subdued so actual lighting supplies the reflection.
    steel = rgb*np.where(blue,.42,.84)[:,:,None]+np.where(blue,.135,.043)[:,:,None]
    steel += grain[:,:,None]
    if machine:
        # Keep the worn gray jacket and blue magazine distinct.
        stripe = np.sin(.085*y+.65*np.sin(x*.31))*.014
        line = np.maximum(0,np.cos(.93*x+1.4*np.sin(y*.038))-.97)
        steel += np.where(blue,.047+stripe-line,.032)[:,:,None]*[.58,.81,1]
        steel += (np.maximum(0,grit-1.6)*.026)[:,:,None]
    walnut = rgb*[.93,.85,.80]+(.045+pores)[:,:,None]*[1,.77,.57]
    color[rows] = pack(np.where(wood[:,:,None],walnut,steel))
    height[rows] = np.where(wood,lum*2.4+pores*3,lum*1.6+grit*.026+.014*brush-2*scratch)
    orm[rows] = pack(np.stack([.85+.15*np.clip(lum*5,0,1),
        np.where(wood,.47-pores-.1*lum,np.where(blue,.27,.48-.23*lum)-grain),
        np.where(wood,.015,.82)],axis=2))
for i in range(0,size,128):
    rows = slice(i,i+128)
    dy,dx = np.gradient(height[max(0,i-1):i+129])
    mid = slice(int(i>0),int(i>0)+128)
    vec = np.stack([-dx[mid],-dy[mid],np.ones_like(dx[mid])],axis=2)
    normal[rows] = pack(.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True))
# Reserve unpainted areas below the barrel strip for fittings.
for k,t in enumerate((.042,.19,.34,.57,.69)):
    region = np.s_[3816:4032,3000+k*192:3160+k*192]
    if machine:
        region = np.s_[3752:3824,3336+k*144:3464+k*144]
    color[region] = pack(t+rng.normal(0,.014,(*color[region].shape[:2],1)))
    normal[region] = [128,128,255]
    orm[region] = [245,98 if k else 210,218 if k else 18]
for name,arr in [('Game',color),('Game_N',normal),('Game_ORM',orm)]:
    header = bytearray(18)
    header[2],header[13],header[15],header[16],header[17] = 2,16,16,24,32
    (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
