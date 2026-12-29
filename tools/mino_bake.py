"""Bake bone-local template points into a local frame cache. No retargeting."""
import json
import struct
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion

folder = Path(__file__).resolve().parents[1]/"build/mino69"
data = json.loads((folder/"model.json").read_text())
bones = data["bones"]
parts = data["arms"]
tracks = {b["name"]:b for b in bones}
poses = np.zeros((807,105,4,4))
for frame in range(807):
    world = {}
    for b in bones:
        m = b["bind"]
        local = Matrix([m[i:i+4] for i in range(0,16,4)]).transposed()
        if "rot" in b:
            def key(attr):
                return b[attr][frame % len(b[attr])]
            local = Matrix.LocRotScale(Vector(key("pos")),Quaternion(key("rot")).conjugated(),Vector(key("scale")))
        world[b["name"]] = world.get(b.get("parent"),Matrix.Identity(4)) @ local
        poses[frame,b["id"]] = world[b["name"]]
with (folder/"mino.bin").open("wb") as file:
    for part in parts:
        verts = part["vertices"]
        points = np.zeros((807,len(verts),3))
        for i,links in enumerate(verts):
            for bone,weight,p in links:
                points[:,i] += weight*(poses[:,bone,:3] @ [*p,1])
        for frame in [27,46,87,134,591]:
            print(part["name"],frame,points[frame].min(0).round(2),points[frame].max(0).round(2))
        assert np.isfinite(points).all()
        file.write(struct.pack("<ii",len(verts),len(part["faces"])))
        for face,slot in zip(part["faces"],part["slots"]):
            file.write(struct.pack("<i",slot))
            for idx,u,v in face:
                file.write(struct.pack("<iff",idx,u,1-v))
        (points[:,:,[2,0,1]]*10).astype("<f").tofile(file)
    for name in ("a_22_3","Sekira_lod_01","SKIN_ROOT_&lod_1","koltzo1_2"):
        file.write(bytes(int(k[0]) for k in tracks[name]["visible"]))
