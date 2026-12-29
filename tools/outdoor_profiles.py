"""Bounded surface refinements in centimetres, evaluated on source triangles."""
import numpy as np

# Tangent projection blend and maximum deviation, in cm. Keep hard breaks
# on carved fragments. Broad natural surfaces tolerate a larger roll-off.
profiles = {
    "stone": (.85, 24), "mount": (.82, 42), "skaly": (.68, 65),
    "stones_oblom": (.58, 4), "stat_oblom": (.56, 2.2),
    "discobol_01a": (.86, 3.8), "discobol_02a": (.92, 4.2),
    "statuya": (.91, 6), "leo1": (.82, 3.4), "kap_001": (.48, 2.8),
    "kol_008": (.62, 4), "kolo_at2": (.72, 6)
}


def rounded(mat,src,bary):
    # Weld only for computing tangent planes. The original UV seams stay split.
    p = src[:,:,:3]
    unique,ids = np.unique(p.reshape(-1,3).round(3),axis=0,return_inverse=True)
    ids = ids.reshape(-1,3)
    normals = np.zeros_like(unique)
    a = np.roll(p,-1,axis=1)-p
    b = np.roll(p,1,axis=1)-p
    cross = np.cross(a,b)
    length = np.linalg.norm(cross,axis=2)
    angles = np.arctan2(length,(a*b).sum(2))
    np.add.at(normals,ids,cross*(angles/np.maximum(length,1e-8))[:,:,None])
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
    edges = np.sort(np.stack([ids,np.roll(ids,1,axis=1)],2).reshape(-1,2),axis=1)
    edges,count = np.unique(edges,axis=0,return_counts=True)
    normals[edges[count!=2].ravel()] = 0
    value,limit = profiles[mat]
    linear = bary@p
    delta = np.zeros_like(linear)
    for j in range(3):
        n = normals[ids[:,j],None]
        dist = ((linear-p[:,j,None])*n).sum(2)
        delta -= n*(dist*bary[:,j])[:,:,None]
    # A smooth bound avoids flat shelves at the displacement limit.
    delta *= value/np.sqrt(1+(delta**2).sum(2,keepdims=True)/limit**2)
    assert np.max(np.linalg.norm(delta,axis=2)) <= limit
    return delta


def relief(lum,u,v):
    # Smooth the stone grain while preserving the silhouettes of the figures.
    for r in (1,2,3):
        lum = (4*lum+sum(np.roll(lum,i*r,j) for i in (-1,1) for j in (0,1)))/8
    y,x = (v*512).astype(int)%512,(u*512).astype(int)%512
    h = np.clip((lum[y,x]-104)/88,0,1)
    return 4.6*h*h*(3-2*h)


def pediment(src):
    # Follow the three existing edges of the triangular tympanum, rolling
    # a pair of stone fillets inward without changing the outer silhouette.
    p = src[0,:,:3]
    normal = np.cross(p[1]-p[0],p[2]-p[0])
    normal /= np.linalg.norm(normal)
    edge = np.linalg.norm(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0),axis=1)
    center = (edge@p)/edge.sum()
    radius = np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))/edge.sum()
    rings = []
    for inset,depth in [(0,0),(3,4),(6,6),(11,6),(14,4),(16,2),(21,2),
                        (24,4),(27,4.8),(30,4),(33,1),(36,0)]:
        rings.extend(p+(center-p)*inset/radius+normal*depth)
    faces = []
    for k in range(0,len(rings)-3,3):
        for j in range(3):
            a,b = k+j,k+(j+1)%3
            faces.extend([(a,b,b+3),(a,b+3,a+3)])
    uv = [[j/3,k/36] for k in range(12) for j in range(3)]
    return np.column_stack((rings,uv)),np.asarray(faces)
