"""Compare source animation channels and skinning invariants of the two exports."""
from pathlib import Path
import bpy
import sys
import numpy as np


def inspect(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "FP.blend"),load_ui=False)
    obj = bpy.data.objects["ViewModel"]
    print(folder.name,max(len(v.groups) for v in obj.data.vertices))
    limit = len(obj.vertex_groups) if folder.name == "pistol51" else 4
    assert all(1 <= len(v.groups) <= limit and abs(sum(g.weight for g in v.groups)-1)<.001 for v in obj.data.vertices)
    actions = {}
    for action in bpy.data.actions:
        for curve in action.fcurves:
            values = np.empty(2*len(curve.keyframe_points),dtype=np.float32)
            curve.keyframe_points.foreach_get("co",values)
            actions[action.name,curve.data_path,curve.array_index] = values
    return actions


base = Path(sys.argv[-1]).resolve()
if "--finish" in sys.argv:
    before, after = inspect(base/"weapon72"), inspect(base/"colt87")
elif "--colt" in sys.argv:
    before, after = inspect(base/"pistol53"), inspect(base/"weapon72")
else:
    before, after = inspect(base/"pistol51"), inspect(base/"pistol53")
assert before.keys() == after.keys()
assert len(set(name for name,_,_ in before)) == 8
for key,values in before.items():
    np.testing.assert_array_equal(values,after[key])
print("Identical channels",len(before),"keys",sum(v.size//2 for v in before.values()))
