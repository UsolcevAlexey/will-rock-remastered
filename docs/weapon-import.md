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

## Optimized first-person shovel

Run tools/shovel_pbr.py in Blender after the art pass. The original bitmap
provides the markings. Procedural grain and wear augment the source in a
4096-square color map, DirectX normal map and packed ORM. The optimized
Parts.blend and pbr-* comparison renders share the original camera setup.
Copy Arm.dds from build/pistol53 to build/shovel73. Use Blender with
--python tools/arms_blender.py -- --detail --shovel build/shovel73.
The camera basis uses build/pistol53/arms.json. The five template clips
include a reversed PUT_ON range. The importer requires the FP53 sleeve
material. Set WR_SHOVEL73=1 for tools/arms_ue.py in the editor process.
Use a fresh /Game/Reference/Shovel73 destination as imports skip existing assets.

In WRRangeMode select the shovel with 1 and Colt with 2. Left mouse swings.
The clip durations follow the source. Contact at 0.35 seconds, 185 cm reach
and one Colt-equivalent damage event are provisional. Check timing, contact
and grip in play when requested. World pickup and distance LODs remain open.
Keep all local assets and renders outside Git.
