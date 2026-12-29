"""Compare paired material residency captures using Blender's PNG reader."""
from pathlib import Path
import re
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
folder = root/"engine/WillRock/Saved/Screenshots/WindowsEditor"
work = root/"build/residency65"


def run(mode):
    log = (work/(mode+".log")).read_text(errors="replace")
    pose = re.findall(r"WR outdoor frame=\d+ X=.*grounded=1",log)
    assert len(pose)==9 and "*** LumenScene Stats ***" in log
    rows = re.findall(r"WR texture frame=(\d+) game=(\d+) restored=(\d+) maps=(\d+)",log)
    assert len(rows)==6 and all(int(row[3])==93 for row in rows)
    return pose,{int(k): np.array([int(a),int(b)])/1048576 for k,a,b,_ in rows}


def pixels(mode,frame):
    path = folder/f"Texture{mode}{frame:04}.png"
    im = bpy.data.images.load(str(path),check_existing=False)
    assert tuple(im.size)==(1920,1080)
    im.colorspace_settings.name = "Non-Color"
    values = np.empty(1920*1080*4,dtype="f")
    im.pixels.foreach_get(values)
    bpy.data.images.remove(im)
    return values.reshape(-1,4)[:,:3]*255


a,full = run("Full")
b,stream = run("Stream")
assert a==b and full.keys()==stream.keys()
lines = ["frame,full_game_MiB,full_63_MiB,stream_game_MiB,stream_63_MiB,mean_RGB_delta,p99_RGB_delta"]
for frame in full:
    delta = np.abs(pixels("Full",frame)-pixels("Stream",frame))
    values = [*full[frame],*stream[frame],delta.mean(),np.percentile(delta,99)]
    lines.append(str(frame)+","+",".join(f"{n:.3f}" for n in values))
report = "\n".join(lines)+"\n"
(work/"comparison.csv").write_text(report)
print(report)
