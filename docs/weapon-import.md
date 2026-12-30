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

## Shotgun (#74)

Use the same separate local source and FP53 dependencies. Run these steps from
the repository root. Blender steps use 4.5 in background mode with factory
settings and --python-exit-code 1.

1. Run node tools/shotgun.mjs. This validates the first-person model, pickup
   and ammunition templates. Only the first-person geometry is exported.
2. Run tools/shotgun_maps.py with NumPy and Python. It retains the markings of
   shotgun01 and builds 4096-square RGB, DirectX normal and packed ORM maps.
3. Run Blender with --python tools/shotgun_blender.py. The studio renders in
   build/shotgun74 compare the original diffuse mesh with the PBR version.
4. Copy build/pistol53/Arm.dds to build/shotgun74. Run Blender with
   --python tools/arms_blender.py -- --detail --shotgun build/shotgun74
   and then --python tools/check_shotgun.py. The latter checks all seven
   actions, weights, reversed draw poses and bounds on three static LOD
   candidates. They are separate FBX studies, not runtime LODs.
5. Build WillRockEditor and run tools/arms_ue.py with WR_SHOTGUN74=1 in
   the editor environment. Use a fresh /Game/Reference/Shotgun74 destination.
   Check for WR Shotgun74 ready. Keep local assets out of Git.

In WRRangeMode select 1 for shovel, 2 for Colt or 3 for shotgun. Left mouse
fires and R reloads. The template supplies action timing. Six shells, eight
traces, spread, damage, idle interval and shell sound timing are prototype
choices. Gameplay verification, pickup integration and runtime LODs remain
open. Verify switching, muzzle alignment, reload and contact in play on request.

## Machine gun (#75)

Use the separate local source tree and FP53 dependencies from the shotgun
workflow. This is pwp_mcg (slot 4), distinct from the minigun in slot 9.

1. Run `node tools/machine.mjs` to check the view model, item and ammo
   templates. The last two are checked for references only.
2. Run `python tools/shotgun_maps.py --machine` with NumPy. The 512-square
   w_pul_tx source provides the colors and markings. Procedural metal wear
   and wood grain extend them to 4096-square base color, DirectX normal and
   packed occlusion, roughness and metallic maps.
3. Run Blender with `--python tools/machine_blender.py` for three matching
   pairs of studio renders and Parts.blend in build/machine75. The original
   first-person mesh has open surfaces. The new jacket, pan and grip use
   reconstructed faces and UVs mapped to the corresponding atlas regions.
4. Copy build/pistol53/Arm.dds into build/machine75. Run Blender with
   `--python tools/arms_blender.py -- --detail --machine build/machine75`
   followed by `--python tools/check_shotgun.py -- --machine`. Check the
   five actions, weights, moving parts and three static LOD candidates.
5. Build WillRockEditor. Run tools/arms_ue.py with WR_MACHINE75=1 and a
   fresh /Game/Reference/Machine75 destination. Look for WR Machine75 ready.
   All generated content and original audio stay local.

In WRRangeMode select 4 and hold left mouse to fire. The template has a
100 ms shooting action and no separate reload. The test pool of 100 rounds,
shot interval based on clip duration, single hit damage, shell cue timing
and Water actor tag are prototype choices. Check transitions, effects and
audio in play on request. Pickup integration and runtime LODs remain open.

## Sniper crossbow (#76)

Reuse the separate source tree and the FP53 dependencies above. Keep the
local outputs under build/crossbow76 and /Game/Reference/Crossbow76.

1. Run `node tools/crossbow.mjs` to read the two hand skins, two flexible
   limbs, rigid parts, visibility keys and nine clips. The item, ammo, clip
   and projectile templates are checked separately for structure.
2. Run `python tools/crossbow_maps.py` with NumPy. Two source images occupy
   3072-square and 1024-square regions of one 4096-square atlas. The other
   islands supply finishes for new geometry. The three maps contain base
   color, DirectX normals and packed occlusion, roughness and metallic.
3. Copy build/pistol53/Arm.dds into build/crossbow76. Run Blender 4.5 in
   background mode with factory settings and --python-exit-code 1 for
   each command below, from the repository root.
   - `--python tools/arms_blender.py -- --crossbow --study build/crossbow76`
     creates Parts.blend and three matched studio pairs. Hidden stock and
     housing surfaces and the crank bridge are inferred from visible edges.
   - `--python tools/arms_blender.py -- --detail --crossbow build/crossbow76`
     binds the original actions and exports FP.blend and SK_FP.fbx.
   - `--python tools/check_shotgun.py -- --crossbow` checks weights, limb
     motion, visibility keys, cable terminals at the cams and three static
     LOD candidates. The cables retain joint-local orientation for stretching.
4. Build WillRockEditor. Run tools/arms_ue.py with WR_CROSSBOW76=1 and a
   fresh destination. Look for WR Crossbow76 ready and verify the saved
   assets in a new editor session.

In WRRangeMode use 5 to equip, left mouse to fire, right mouse for zoom and
R to refill. Seven bolts, range traces, damage, zoom strength and the sound
event assignments are provisional. The original animation controls the bolt
visibility within each action. Persistent magazine depletion, projectile
flight, pickups, runtime LOD switching and play verification remain open.

## Bomb (#77)

Use the separate local game copy and the FP53 sleeve dependency. The original
first-person model has two rigid animated shell parts; the art pass smooths
the visible contours, preserves the original markings and colors, and retains
the local joint animation and hand grip. No game-derived files are committed.

1. Run node tools/bomb.mjs and python tools/bomb_maps.py from the repository
   root. The local atlas supplies the original markings; the three 4096-square
   PBR maps stay under build/bomb77.
2. Run Blender 4.5 in background mode with --python-exit-code 1 and
   --python tools/bomb_blender.py. Compare the matching studio stills in
   build/bomb77, including closed and open poses.
3. Copy build/pistol53/Arm.dds into build/bomb77. Run Blender with
   --python tools/arms_blender.py -- --detail --bomb build/bomb77, then
   --python tools/check_shotgun.py -- --bomb. Verify seven source actions,
   visibility keys, hand contact, static LOD studies and the separate visual prop.
4. Build WillRockEditor. Run tools/arms_ue.py with WR_BOMB77=1 in a fresh
   /Game/Reference/Bomb77 import destination. In a separate editor session,
   run tools/verify_bomb77.py to validate the saved assets.
5. Set WR_BOMB_DIR=build/bomb77 and run node --test tests/bomb.test.mjs for
   the local animation and visibility contract.

Local evidence: 29,204 triangles in the static detail study, 14,016 and 5,886
in the reduced studies, and 4,087 in the separate visual prop. All seven
animation checks passed; the three 4K maps, both material slots, all seven
saved sequences, the static mesh and three local sound effects were verified
on reload. The editor build succeeded.

In WRRangeMode, slot 0 selects the model, with the source visibility keys
driving the handoff to a scripted visual-only prop. The local inventory,
visual motion and effects timing are prototype choices; they are not a claim
of matching original game mechanics. No gameplay launch was performed.
Pickup/ammo integration, real campaign behavior, damage, runtime LOD switching
and in-play verification remain open. Keep imported assets and images local.
