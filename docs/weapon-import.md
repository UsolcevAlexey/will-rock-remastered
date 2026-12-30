# Local weapon art workflow

## Colt (#17)

Build the editor and prepare the local #53 hands and #87 FBX and maps
as described in colt-finish.md. Set WR_COLT87=1 in the editor process
environment and run tools/arms_ue.py with -ExecutePythonScript.
The script imports once into /Game/Reference/FP87, uses the existing
FP53 sleeve material and checks both slots and eight sequences. Look for
"WR Colt87 ready" in the log. WRRangePlayer selects FP87 when its mesh
package exists. Installations without the new package still select FP53.
Do not distribute partial imports. Check the grip in play when requested.

## Shovel (#73)

From the repository root run node tools/shovel.mjs against the separate
build/wrtest/dg copy, then run Blender 4.5 with -b --factory-startup
--python-exit-code 1 --python tools/shovel_blender.py.
The first-person template provides the three rigid parts in weapon-local
coordinates. Blender retains the source scale and grip axis. The generated
build/shovel73/Shovel.blend includes the embedded atlas and procedural
materials. The paired PNGs use the same studio rig for both versions.
The source comparison uses the diffuse texture in Blender studio light.

This is an editable art model. Material baking, LODs, pickup mesh and
first-person action integration remain separate work. Keep all local
templates, generated assets and renders outside Git.
