"""Derive seamless microdetail and DirectX PBR maps from the local base colours."""
from pathlib import Path
import struct
import numpy as np

root = Path(__file__).resolve().parents[1]/"build"
out = root/"art59"
out.mkdir(exist_ok=True)
rng = np.random.default_rng(5901)


def load(name):
    raw = (root/"level57"/("T_"+name+".bmp")).read_bytes()
    w,h = struct.unpack_from("<II",raw,18)
    return np.frombuffer(raw,np.uint8,offset=54).reshape(h,w,3)[::-1,:,::-1].astype("f")/255


def save(name,rgb):
    h,w = rgb.shape[:2]
    header = struct.pack("<BBBHHBHHHHBB",0,0,2,0,0,0,0,0,w,h,24,32)
    (out/(name+".tga")).write_bytes(header+np.clip(rgb[:,:,::-1]*255,0,255).astype("B").tobytes())


def upscale(a,n):
    # Periodic interpolation keeps the original tiling and UV islands.
    for axis in (0,1):
        p = np.arange(n,dtype="f")*(a.shape[axis]/n)
        idx = p.astype(int)
        t = (p-idx).astype("f").reshape([n if k==axis else 1 for k in range(a.ndim)])
        a = a.take(idx,axis)*(1-t)+a.take(idx+1,axis,mode="wrap")*t
    return a


def soften(a,r):
    return (a*4+sum(np.roll(a,s*r,axis) for s in (-1,1) for axis in (0,1)))/8


def gravel(n):
    # Irregular flattened stones in a jittered periodic grid, with sandy gaps.
    cells = 115
    seeds = rng.random((cells,cells,5),dtype="f")
    pos = np.arange(n,dtype="f")*cells/n
    index = pos.astype(int)
    frac = (pos-index).astype("f")
    bed = np.zeros((n,n),"f")
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            a,b,c,d,e = seeds[(index[:,None]+dy)%cells,(index+dx)%cells].transpose(2,0,1)
            x = frac-dx-a
            y = frac[:,None]-dy-b
            r = ((x+(e-.5)*y)**2+(y*(1+c))**2)/(.065+.39*d)**2
            bed = np.maximum(bed,np.sqrt(np.maximum(0,1-r))*d)
    return bed


def surface(name):
    ground = name=="grav_002"
    rock = name in ("mount","stone","skaly")
    n = 4096 if ground or rock else 2048
    base = load(name)
    src = base.mean(2)
    lum = upscale(src,n)
    grain = rng.standard_normal((n,n),dtype="f")
    def noise(k):
        return upscale(rng.standard_normal((k,k),dtype="f"),n)
    weather = noise(16)*.5+noise(69)*.3+noise(160)*.2
    fine = noise(n//4)*.55+grain*.45
    height = (lum-upscale(soften(soften(src,3),8),n))*2
    variation = weather*.045+fine*.042
    rough = .76 if rock else .86 if ground else .61
    if ground:
        chips = gravel(n)
        height += chips*.88+weather*.12
        variation += chips*.22-(soften(chips,5)-chips)*.36
    elif rock:
        fissures = np.exp(-15*np.abs(weather+noise(400)*.048))
        height += weather*.48-fissures*.36
        variation -= fissures*.21
    else:
        pores = np.maximum(0,fine-1.25)
        height += weather*.045-pores*.18
        variation -= pores*.27
        if name=="kolo_at2":
            height *= .36
    height = soften(height,1)+fine*.033
    strength = 1.35 if ground else 1.1 if rock else .85
    x,y = [(np.roll(height,1,a)-np.roll(height,-1,a))*strength for a in (1,0)]
    normal = np.stack((x,y,np.ones_like(x)),2)
    normal /= np.sqrt((normal**2).sum(2,keepdims=True))
    save("N_"+name,normal*.5+.5)
    del normal,x,y
    ao = np.clip(1-(soften(height,6)-height)*.36,.62,1)
    save("R_"+name,np.stack((ao,rough+fine*.06-weather*.047-height*.12,np.zeros_like(ao)),2))
    rgb = upscale(base,n)
    if ground:
        rgb *= [1.055,.945,.85]
    rgb *= (1+variation+(lum-soften(lum,4))*.4)[:,:,None]
    save("C_"+name,rgb)
    print(name,n,flush=True)


if __name__=="__main__":
    for key in ("grav_002","mount","stone","skaly","kolo_at2","kap_001","baza_bar",
                "baza_002","discobol_01a","discobol_02a","stat_oblom","stones_oblom","statuya"):
        surface(key)
