"""One local 4K atlas for the bow, magazine, projectiles and machined details."""
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parents[1]/'build/crossbow76'
rng = np.random.default_rng(76)
color, normal, orm = [np.zeros((4096,4096,3),np.uint8) for i in range(3)]
normal[:] = (128,128,255)
orm[:] = (245,135,0)


def pack(a):
    return np.clip(a*255+.5,0,255).astype(np.uint8)


def paint(name,n,scale,left):
    src = np.fromfile(folder/(name+'.bmp'),np.uint8,offset=54).reshape(n,n,3)[::-1,:,::-1]/255.
    width = n*scale
    x = (np.arange(width)[None,:]+.5)/scale-.5
    X = np.floor(x).astype(int)
    u = (x-X)[:,:,None]
    for i in range(0,width,128):
        y = (np.arange(i,i+128)[:,None]+.5)/scale-.5
        Y = np.floor(y).astype(int)
        v = (y-Y)[:,:,None]

        def sample(a,b):
            return src[(Y+a).clip(0,n-1),(X+b).clip(0,n-1)]

        rgb = (1-v)*((1-u)*sample(0,0)+u*sample(0,1))+v*((1-u)*sample(1,0)+u*sample(1,1))
        r,g,b = rgb.transpose(2,0,1)
        lum = rgb.mean(2)
        wood = (y>355)&(y<492)&(r>1.38*g)&(r>.12)
        lens = (x-357)**2+(y-238)**2<21**2
        cord = (y>=492)&(x>120)
        if left:
            wood = (y>217)&(x<182)
            cord = (y>119)&(y<176)&(abs(b-r)>.055)
            lens = np.zeros_like(wood)
        grit = rng.normal(0,1,lum.shape)
        grain = np.sin(y*5+.72*np.sin(x*.038+y*.53)+.6*np.cos(y*.25))
        grain += .47*np.sin(10*y+2*np.sin(x*.063)+.3*grit)
        scratch = np.maximum(0,np.sin(6*x+1.6*y)+np.sin(.12*x-.02*y)-1.96)
        brush = np.sin(11*y+.35*np.sin(x*.19))
        relief = np.where(wood,.12*grain,np.where(cord,.14*np.sin(5*x+3*y),.015*brush+.025*grit-2*scratch))
        steel = rgb*.77+.068+(.014*grit+.011*brush+.45*scratch)[:,:,None]
        timber = rgb*[1.02,.92,.84]+(.047+.028*grain+.01*grit)[:,:,None]*[1,.76,.53]
        finish = np.where(wood[:,:,None],timber,steel)
        finish = np.where((lens|cord)[:,:,None],rgb*.88+.045,finish)
        rough = np.where(wood,.43+.033*grain,np.where(cord,.72,.49-.28*lum+.028*grit))
        metal = np.where(wood|cord,.02,.83)
        dy,dx = np.gradient(np.where(lens,0,1.05*lum+relief))
        vec = np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
        area = np.s_[i:i+128,left:left+width]
        normal[area] = pack(.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True))
        color[area] = pack(finish)
        orm[area] = pack(np.stack([.87+.13*np.clip(5*lum,0,1),np.where(lens,.12,rough),
                                   np.where(lens,.24,metal)],axis=2))


paint('crossbow',512,6,0)
paint('crossbow_ammo',256,4,3072)
# Dedicated UV islands for new details, centered at (256 + 512*i, 3584).
for i,(rgb,rough,metal) in enumerate([
    ((28,32,35),150,175),((71,77,78),102,218),((149,156,154),86,232),
    ((134,99,57),95,209),((77,68,71),176,10),((43,46,39),120,205),
    ((11,16,19),190,9),((19,50,82),34,78)]):
    area = np.s_[3072:,i*512:i*512+512]
    y,x = np.indices((1024,512))
    fleck = rng.normal(0,1.8,x.shape)+np.sin(y*.95)*1.5
    if i==4:
        fleck += 12*np.sin(.22*x+.55*y)
    color[area] = np.clip(rgb+fleck[:,:,None],0,255)
    orm[area] = [248,rough,metal]
for name,arr in [('Game',color),('Game_N',normal),('Game_ORM',orm)]:
    header = bytearray(18)
    header[2],header[13],header[15],header[16],header[17] = 2,16,16,24,32
    (folder/(name+'.tga')).write_bytes(header+arr[:,:,::-1].tobytes())
