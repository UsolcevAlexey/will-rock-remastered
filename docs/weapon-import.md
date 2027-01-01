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

## Minigun (#78)

This is a visual-only pass on the player's installed game resources. The
first-person and pickup models are distinct original assets; the existing
first-person silhouette, UV markings, rig hierarchy and source action timing
are retained. No mechanical simulation or campaign behavior was introduced.

1. Run node tools/minigun.mjs with the separate local reference copy. This
   extracts the visual geometry, both hand skins and the flexible visual
   detail, ten used source actions and the two original texture regions.
2. Run tools/minigun_maps.py with NumPy to build a local 4K base color,
   normal and packed ORM atlas. Original texture regions retain their UVs.
3. In Blender 4.5 run tools/arms_blender.py with --minigun --study
   build/minigun78 to generate matching studio stills and a conservatively
   rounded Parts.blend. Copy build/pistol53/Arm.dds to build/minigun78 and
   run the same script with --detail --minigun build/minigun78.
4. Run tools/check_minigun78.py to verify the ten source action ranges,
   normalized weights, independent visibility keys and reversed draw pose.
   It exports three separate static LOD studies and local first-person stills.
5. Run tools/minigun_pickup.py for the separate full-item studio comparison
   and PickupStudy.fbx. This is a local static visual candidate, not a
   gameplay pickup integration.
6. Run tools/arms_ue.py with WR_MINIGUN78=1 in a renderer-enabled unattended
   UE5 editor (no game launch), then tools/verify_minigun78.py in a fresh
   editor session. The saved skeleton, two material assignments, three 4K
   maps, ten clips and eight local non-musical effects are checked.
7. Set WR_MINIGUN_DIR=build/minigun78 and run node --test
   tests/minigun.test.mjs for the local source visual contract.

Local verification: primary detail study 11,047 triangles with rounded barrel ends and
collars. The static candidates have 5,301 and 2,226 triangles. Full-item visual study 11,506 triangles.
All ten Blender animation checks, Win64 Development Editor build and saved UE5 asset reload passed.
The visual studies and original sound effects stay local. Slot 9 in WRRangeMode selects a labeled visual-only animation preview.
Hold the left mouse button for the repeating animation and audio preview.
R plays the inspection action. The four preview cues use the start, loop,
stop and reload recordings. All eight source effects are imported locally.
Gameplay behavior, actual pickup/ammo integration and runtime LOD switching
remain separate; no gameplay launch or weapon balancing was performed.

## Bazooka (#79)

The first-person study uses the local pwp_bsk model. It keeps the four
animated rigid parts and the right-hand skin. The left arm has a single
hidden key for the full timeline. The item, ammunition and separate
projectile studies use their own source models. The projectile study is
scaled to the in-hand model. The ammunition study assumes metres in the
local item frame. Placement and pickup behavior are outside this art pass.

1. Run `node tools/bazooka.mjs` from the root with the separate reference
   copy in build/wrtest/dg and the existing build/pistol53 inputs.
2. Run `python tools/bazooka_maps.py` with NumPy. Five original regions
   share a 4096-square atlas with padded UVs. Color, DirectX normal and
   packed occlusion, roughness and metallic maps stay in build/bazooka79.
3. In Blender 4.5 background mode run `tools/arms_blender.py` with
   `-- --bazooka --study build/bazooka79`, then with
   `-- --bazooka --detail build/bazooka79`. The first pass also renders
   matched views and exports SM_Pickup, SM_Ammo and SM_Projectile.
4. Run `tools/check_bazooka79.py` in Blender to check five actions, moving
   detail, normalized weights and contact in fifteen poses. Inspect the
   first-person stills and the three static LOD studies (20,306, 9,746
   and 4,092 triangles in the reviewed export). Runtime LOD switching is separate.
5. Build WillRockEditor. Set WR_BAZOOKA79=1 and run tools/arms_ue.py
   in an unattended renderer-enabled editor with a fresh
   /Game/Reference/Bazooka79 destination. The importer reuses existing
   assets. Run tools/verify_bazooka79.py in a new editor session to check
   the saved skeleton, material slots, textures, prop sizes, clip lengths,
   playback rates and five wpn_basooka sound effects.
6. Set WR_BAZOOKA_DIR=build/bazooka79 and run `node --test tests/*.test.mjs`
   with the local test folders enabled.

WRRangeMode slot 6 previews the original raise, idle, run, action and
lower clips. The action uses the corresponding local sound. Flight,
impact and water effects are imported for later event integration.
No game launch, campaign changes or new damage behavior. Keep all
extracted resources, generated artwork and editor assets local.

## Acid rifle (#80)

Use the separate reference copy in build/wrtest/dg and the existing FP53
arm assets. The local ACD study preserves the original 37 visible model
parts and the cartridge and right arm visibility tracks. Separate aliases
for the skinned tube and right arm keep the shared source joint from
hiding the tube during a reload. The two bubble layers use the original
texture and the two scroll rates encoded in their names.

1. Run `node tools/acid.mjs`, then `python tools/acid_maps.py` with NumPy.
   The padded 4096-square atlas includes the original rifle and cartridge
   regions, fine surface relief and separate finish regions. Output maps
   are base color, DirectX normal and packed AO, roughness and metallic.
2. In Blender 4.5 run tools/arms_blender.py with
   `-- --acid --study build/acid80` for the matched comparisons, pickup,
   ammunition and Parts.blend. Run it again with
   `-- --acid --detail build/acid80` for FP.blend and SK_FP.fbx.
3. Run tools/check_acid80.py in Blender to check all eight actions,
   reversed draw, contact samples, weights and visibility. This also exports
   the static distance studies (42,011 / 20,164 / 8,468 triangles in this pass)
   and renders stills from the view model.
4. Build WillRockEditor and run tools/arms_ue.py with WR_ACID80=1 in an
   unattended renderer-enabled editor. Use a fresh /Game/Reference/Acid80
   destination because existing assets are reused. Run tools/verify_acid80.py
   in a new editor session. It checks seven material assignments, the maps,
   playback rates, four sounds and two separate static meshes.
5. Set WR_ACID_DIR=build/acid80 and run `node --test tests/*.test.mjs` with
   the local test folders enabled. All source and generated assets stay local.

WRRangeMode slot 7 is a visual preview. The left mouse button plays the
action. R and Left Shift + R play the two reloads. Hold Left Shift while
switching away for the empty lowering clip. The preview uses three sound
cues. The ground hit recording is saved for world events. Projectile and
impact effects, gameplay behavior, item placement and runtime LOD switching
remain separate. No game launch is required for the art checks.

## Medusa gun (#81)

Use the separate local test copy in `build/wrtest/dg` and existing FP53 hand
inputs and material. Keep the source, generated artwork, sound, exports,
renders and UE packages local.

1. Run `node tools/medusa.mjs` to read the four MDG templates and extract
   the seven first-person parts, two arms, seven clips and three world models.
   Run `python tools/medusa_maps.py` with NumPy. Game, Tank and Control retain
   the three original paintings. World packs the additional pickup artwork.
   Each set has a 4096-square base color, DirectX normal and AO/roughness/metallic
   texture. Surface detail and material masks are procedural.
2. In Blender 4.5 run tools/arms_blender.py with
   `-- --medusa --study build/medusa81` for matched views and Parts.blend,
   then with `-- --medusa --detail build/medusa81` for FP.blend and SK_FP.fbx.
   The transform removes the export parent and aligns both hands and the
   rifle together. The action panel stays angular. The barrel shroud,
   vent rims, tank seams, strap fasteners and rails have curved geometry.
3. Run tools/check_medusa81.py in Blender to verify weights, hand proximity,
   reversed draw, visibility and control travel during SHOOT. There is no
   separate charge clip. This writes first-person stills and static distance
   studies with 30,225 / 14,507 / 6,091 triangles excluding arms.
4. Build WillRockEditor. Run tools/arms_ue.py with WR_MEDUSA81=1 in an
   unattended renderer-enabled editor. Use a fresh /Game/Reference/Medusa81
   destination since the importer reuses existing assets. Run
   tools/verify_medusa81.py in a new editor session to verify the saved
   materials, textures, animations, props and sounds.
5. Set WR_MEDUSA_DIR=build/medusa81 and run `node --test tests/*.test.mjs`
   with the other local test folders enabled.

WRRangeMode slot 8 is a visual preview. The two idle clips alternate while
stationary. Left mouse and R play the shot and reload with their recordings.
The break sound is reserved for a future world event. Petrification, damage,
item placement and runtime LOD switching are separate integration work.
The ammunition bundle uses a provisional 10x conversion for the art study.
Confirm its scale against a placement in the original level before use.

## Atomic gun (#82)

Start with the separate local game copy in `build/wrtest/dg` and the FP53
arm inputs and material. Keep all source files, generated meshes, paintings,
recordings, local comparisons and editor packages outside version control.

1. Run `node tools/atomic.mjs` to read five AMG templates.
   The first-person model has 48 rigid parts and one visible arm. The original
   right arm stays hidden for the entire timeline. Keep the pickup with its
   stock, the ammunition bundle, separate carrier and projectile distinct.
2. Run `python tools/atomic_maps.py` with NumPy. Each of Game, Ammo and World
   has 4096-square base color, DirectX normal and AO/roughness/metallic maps.
   These use the original painted sheets plus procedural wear and finish masks.
   Fasteners and grille slats use the existing markings as placement guides.
3. Run tools/arms_blender.py in Blender 4.5 with
   `-- --atomic --study build/atomic82` for the matched comparisons, static
   exports and Parts.blend. Use `-- --atomic --detail build/atomic82` for
   FP.blend and SK_FP.fbx. Run tools/check_atomic82.py in Blender for hand
   proximity samples, animation keys, reversed draw, first-person stills and
   static LOD studies (56,546 / 27,141 / 11,399 triangles excluding the arm).
4. Build WillRockEditor and run tools/arms_ue.py with WR_ATOMIC82=1 in an
   unattended renderer-enabled editor. Use a fresh /Game/Reference/Atomic82
   destination since the importer reuses existing assets. Run
   tools/verify_atomic82.py in a new editor session to check the saved
   materials, maps, meshes, eleven animations and five recordings.
5. Set WR_ATOMIC_DIR=build/atomic82 and run `node --test tests/*.test.mjs`
   with the other local test folders enabled.

WRRangeMode uses the hyphen key for visual preview. Hold left mouse to
prepare and wait, release to play SHOOT followed by LOAD_ROCKET. R plays
RECHARGE. Left Shift + R selects FORCE_RECHARGE. Hold Left Shift when
switching away to see TAKE_OFF_EMPTY. Audio cues are inferred for preview
from the animation keys, including shot frame 4 and carrier seating at
reload frame 75. The explosion recording is reserved for impact events.
This study does not simulate ammunition, projectile behavior, trails,
explosions or damage. World meshes use the first-person unit conversion.
Level placement and runtime LOD switching remain separate work.

## Nuke legacy variant (#83)

The local pwp_nuke header pairs pwp_mdg with pwp_nuke. The item identifies
itself as pwp_mdg_item. The model uses meduza01 and meduza02 with newhand01,
a rotating crank and a distinct 50-sample shot. The ammo and projectile
templates are byte-identical. In the reviewed copy, no literal pwp_nuke
reference appeared in 66 level DSL files or 50 LG scene files. The DSL files
include 17 with pwp_mdg references and 13 with sfx_nuke_burn. An effect name
does not identify the weapon that uses it. This search cannot rule out indirect
references. Treat this as a legacy MDG variant for local inspection only.

1. Use the separate test copy under `build/wrtest/dg` and the FP53 camera
   reference. Run `node tools/nuke.mjs` to write the local audit and normalize
   the legacy per-face material records and one-based tracks in memory.
   Run `python tools/nuke_maps.py` with NumPy for 4K base color, DirectX normal
   and packed AO/roughness/metallic maps for Game, Tank and Hands.
2. In Blender 4.5 run tools/arms_blender.py with
   `-- --nuke --study build/nuke83` for the matched views, prop exports and
   Parts.blend, then `-- --nuke --detail build/nuke83` for FP.blend and SK_FP.fbx.
   Run tools/check_medusa81.py with `-- --nuke` to verify the seven actions,
   reverse draw, hand proximity, crank rotation and tank visibility. Static
   distance studies have 39,580 / 18,997 / 7,977 triangles excluding arms.
3. Build WillRockEditor. Run tools/arms_ue.py with WR_NUKE83=1 in an
   unattended renderer-enabled editor using a fresh /Game/Reference/Nuke83
   destination. The importer reuses existing assets. Run tools/verify_nuke83.py
   in a fresh session to check saved materials, sizes, motion and recordings.
   Set WR_NUKE_DIR=build/nuke83 for `node --test tests/*.test.mjs`.

The optional `-WRNuke83` launch flag selects the archival study in WRRangeMode
slot 8. Without the flag the slot retains Medusa81. The preview borrows the
Medusa shot and reload recordings because no Nuke-specific sound files were
identified. Original sound bindings are unknown. SM_Ammo represents both
identical templates. World scale follows the view model for inspection.
No new campaign weapon, effects or runtime LOD switching are enabled.
Keep the audit, source data, comparisons, recordings and generated assets local.
