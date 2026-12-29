"""Build local PBR sets from #57 albedo with registered UVs and palette checks."""
import hashlib
import json
import struct
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]/"build"
out = root/"material63"
out.mkdir(exist_ok=True)

# Longest side, reference roughness, relief response and surface family.
groups = [
    (4096,.84,1.05,"sand","grav_002"),
    (4096,.72,1.45,"rock","stone mount skaly"),
    (2048,.54,.88,"marble","statuya discobol_01a discobol_02a leo1 stat_oblom"),
    (2048,.62,.78,"carving","baza_bar fronton_01 kap_001 kan_01 kan_02 friz_01 barel_04"),
    (2048,.68,1.1,"block","wall_10 wall_04 wall_11 kladka_004"),
    (2048,.6,.72,"shaft","kolo_at2 kol_008"),
    (1024,.69,.94,"block","stones_oblom baza_tile baza_002 baza_top base plint_02 plint_03 niz_02 ion_col_01"),
]


def source(name):
    raw = (root/"level57"/("T_"+name+".bmp")).read_bytes()
    w,h = struct.unpack_from("<II",raw,18)
    assert w*h*3+54==len(raw)
    return np.frombuffer(raw,"B",offset=54).reshape(h,w,3)[::-1,:,::-1].astype("f")/255


def save(name,data):
    h,w = data.shape[:2]
    header = struct.pack("<BBBHHBHHHHBB",0,0,2,0,0,0,0,0,w,h,24,32)
    raw = np.clip(data*255+.5,0,255).astype("B")
    (out/(name+".tga")).write_bytes(header+raw[:,:,::-1].tobytes())
    return raw


def resize(a,shape,wrap=False):
    # Sample texel centres. Clamp atlas edges so neighbouring islands do not wrap.
    for axis,n in enumerate(shape):
        p = (np.arange(n,dtype="f")+.5)*(a.shape[axis]/n)-.5
        i = np.floor(p).astype(int)
        t = (p-i).astype("f").reshape([n if k==axis else 1 for k in range(a.ndim)])
        def fetch(j):
            return a.take(i+j,axis=axis,mode="wrap" if wrap else "clip")
        # Cubic Hermite interpolation with a local overshoot limit.
        lo,hi = fetch(0),fetch(1)
        a = np.clip(lo+(hi-lo)*t*t*(3-2*t)+t*(1-t)*.5*((1-t)*(hi-fetch(-1))-t*(fetch(2)-lo)),
                    np.minimum(lo,hi),np.maximum(lo,hi))
    return a


def blur(a,r=1):
    for axis in (0,1):
        a = .25*(np.roll(a,r,axis)+2*a+np.roll(a,-r,axis))
    return a


def restore(name,size,rough,power,family):
    base = source(name)
    h,w = base.shape[:2]
    scale = size//max(h,w)
    shape = h*scale,w*scale
    rng = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8],16))
    def field(step):
        return resize(rng.standard_normal(tuple(max(2,n//step) for n in shape),dtype="f"),shape,True)
    src = base.mean(2)
    tile = family in ("rock","sand","block","shaft")
    # The base layer carries all figurative content. Preserve its UV landmarks.
    y = resize(src,shape,tile)
    broad = resize(blur(blur(src,3),7),shape,tile)
    detail = y-resize(blur(src),shape,tile)
    edge = np.clip(np.abs(detail)*9,0,1)
    grain = rng.standard_normal(shape,dtype="f")
    pores = field(3)
    pattern = field(26)+field(9)*.48+pores*.18
    pits = np.clip(-pores-1.05,0,1)
    variation = .024*grain+.035*pores+.017*pattern
    height = (y-broad)*1.25+.55*detail
    if family=="rock":
        # Thin mineral bands and exfoliated edges follow the source fractures.
        vein = np.exp(-14*np.abs(field(115)+.26*pattern))
        cracks = np.clip((broad-y)*5,0,1)
        height += pattern*.085+vein*.12-cracks*.34-pits*.12
        variation += vein*.11-cracks*.09-.14*pits
    elif family=="sand":
        # Rounded grains, ochre sand and the larger pebbles already in the tile.
        chips = np.clip(field(7)+.25*pores-.4,0,1)
        height += chips*.32+pores*.092+pattern*.032
        variation += chips*.13-pits*.17
    elif family=="marble":
        # Subdued veining in the flat stone. Protect eyes, lips and robe folds.
        vein = np.exp(-7*np.abs(field(145)+.12*pattern))*(1-edge)
        height = height*.66+pores*.027-pits*.06
        variation = (variation*.75-.095*vein-.09*pits)*(1-.72*edge)
    elif family=="carving":
        # Separate recessed carving from painted highlights and mottling.
        height = blur(blur(height,2),1)*.78+pores*.035
        variation = (variation-.085*pits)*(1-.65*edge)
    elif family=="shaft":
        height = blur(height,2)*.55+pores*.046
        variation -= .12*pits
    else:
        mortar = np.clip((broad-y)*6,0,1)
        height += .06*pattern-.31*mortar-.12*pits
        variation -= .14*pits+.06*mortar
    height += .014*grain
    # Negative height gradient in image coordinates for DirectX tangent normals.
    x,z = [(np.roll(height,1,k)-np.roll(height,-1,k))*power for k in (1,0)]
    normal = np.stack((x,z,np.ones_like(x)),2)
    normal /= np.sqrt((normal**2).sum(2,keepdims=True))
    save("N_"+name,normal*.5+.5)
    del normal,x,z
    occlusion = np.clip(1-(blur(height,5)-height)*.54,.58,1)
    gloss = np.clip(rough-.23*height+pores*.065+pattern*.035,.32,.98)
    save("R_"+name,np.stack((occlusion,gloss,np.zeros_like(gloss)),2))
    del occlusion,gloss,height
    colour = resize(base,shape,tile)
    contrast = .35 if family in ("carving","marble") else .22
    colour += (detail*contrast)[:,:,None]
    colour *= (1+variation)[:,:,None]
    # Preserve local RGB means over 4x4 source texels. No per-material tint.
    def pool(a,s):
        return a.reshape(h//4,4*s,w//4,4*s,3).mean((1,3),dtype=np.float64)
    target = pool(base,1)
    for _ in range(2):
        offset = (target-pool(colour,scale)).astype("f")
        colour += resize(offset,shape,tile)
        np.clip(colour,0,1,out=colour)
    encoded = save("C_"+name,colour)
    diff = (pool(encoded,scale)-target*255)
    drift = float(np.abs(diff.mean((0,1))).max())
    mae = float(np.abs(diff).mean())
    corr = float(np.corrcoef(src.ravel(),encoded.mean(2).reshape(h,scale,w,scale).mean((1,3)).ravel())[0,1])
    print(name,shape,round(drift,3),round(mae,3),round(corr,4),flush=True)
    assert drift<1 and mae<4 and corr>.94,name
    return dict(name=name,shape=shape,channel_drift=drift,local_mae=mae,correlation=corr)


if __name__=="__main__":
    report = [restore(key,n,r,p,f) for n,r,p,f,keys in groups for key in keys.split()]
    (out/"palette.json").write_text(json.dumps(report,indent=2))
