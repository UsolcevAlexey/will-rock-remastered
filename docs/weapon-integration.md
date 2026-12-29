# Pistol integration study

**Prototype decision (#14).** Keep the campaign runtime for the next weapon pass. It can load replacement geometry through its own asset loader and reuse the hand rig, event tracks and save system. A separate renderer could support the studio materials and higher detail, but would need camera, depth, animation and effects synchronization. This experiment does not establish that the native renderer can deliver the final visual target.

## First-level test

Tested at 1920×1080 with dgVoodoo2 on D3D11 in a disposable copy. The converter reads only the two known input hashes and writes a new directory. No executable patches are required.

| Variant | Observation |
| --- | --- |
| Round trip | Both files matched the clean inputs byte for byte. |
| Probe | Moving the obj15 geometry by two local units produced a visible gap. |
| Studio export, 41,088 triangles | The game crashed on level entry. The cause and engine limits remain unknown. |
| Reduced export, 5,672 triangles | Aegis appeared in the player's hands. Switched weapons, quickloaded a pistol save, fired and reloaded without another crash. |
| Restored pair | Hashes matched and the original pistol returned on a fresh level start. |

The five replacement meshes reuse the original transforms and anchors. UVs sample flat BC1 color swatches. The studio surface detail is absent. See the fit check below. Exact animation timing remains unmeasured. The separate clip shares the texture and may look wrong. Pickup behavior and later levels remain untested.

## Reproduce locally

Install Three.js as in the repository README. Use a clean copy as input and a second, disposable installation for play. From the repository root in PowerShell, replacing the example input path as needed, run the following commands with unused output directories.

~~~powershell
$env:WR_TEST_COPY = "build/wrtest/dg"
node assets-src/sidearm/model.mjs --legacy
node --test tests/*.test.mjs
node tools/sidearm.mjs $env:WR_TEST_COPY build/aegis-test aegis
node tools/sidearm.mjs $env:WR_TEST_COPY build/restored-test roundtrip
~~~

With the game closed, copy pwp_clt.tpl into database/ and new_gun1.pct into textures/weapons/ in the disposable installation only. Use both files from aegis-test to install and both from restored-test to roll back. Restart the first level after each change. Keep generated files local.

## What the installed files establish

Paths below are relative to the game installation. The global model list in `levels/default.dsl` registers the weapon at line 22 and the pickup at line 23. Additional clip references appear in `levels/lev_5_2_citadel.dsl` and `levels/lev_10_4_zeus.dsl`.

| Database template | Evidence | Matching files in textures/weapons |
| --- | --- | --- |
| `pwp_clt.tpl` | Model_20, arm hierarchy and firing events | `new_gun1.pct` (512×512, 1 mip), `Arm01.pct` (1024×1024, 11 mips) |
| `pwp_clt_item.tpl` | Model_21, item effects | `lr_new_gun.pct` (256×256, 9 mips) |
| `pwp_clt_clip.tpl` | Separate clip template | `new_gun1.pct` |

All three PCT headers report format 12. None fits the existing converter's 512×512, ten-mip profile. The weapon texture has 131,072 bytes after its 86-byte header, consistent with one BC1 image. The model's material table names `new_gun1`, despite a separate `Colt02.pct` on disk. Eleven weapon templates contain an `arm01` reference. The palette test confirmed the first-person texture lookup.

## Mesh and animation boundaries

The 354,313-byte weapon template uses little-endian section IDs and absolute end offsets. Its material section (341) starts at byte 34. The object hierarchy (240) occupies bytes 135–122238 inclusive. Walking nested object records found 88 nodes. For every mesh below, section 241 contains a count and 12 bytes per position. Section 262 contains a count and 34 bytes per triangle record. Each record had subrecords 255, 256 and 1, and all three position indices were in bounds.

| Node | Positions | Triangles | Observed hierarchy |
| --- | ---: | ---: | --- |
| obj15 | 128 | 198 | Parent of shell_source |
| obj19 | 198 | 296 | Parent of tip and obj20_nospec |
| obj20_nospec | 46 | 62 | Child of obj19 |
| clip | 24 | 38 | Child of locator2 |
| obj_47 | 6 | 4 | Child of clip |
| Arm_Left01_nospec | 440 | 864 | Left arm branch |
| Arm_Left2_nospec | 440 | 865 | Right arm branch |

The five non-arm meshes total 402 positions and 598 triangles. These are observed counts, not engine limits. The hierarchy suggests separate muzzle and ejection anchors. Their runtime roles, transforms and units still need confirmation. The same template contains the strings `PREPARE_TO_SHOOT`, `SHOOT`, `RECHARGE`, `FORCE_RECHARGE` and `TAKE_OFF`.

## First-person fit (#15)

At the same 1920×1080 temple viewpoint the #14 grip obscured the curled fingers. The original showed them around the left outline. The new conversion narrows the lower grip, shifts it into the palm and lowers the rear sight. The hand mesh, camera and animation tracks are unchanged.

| Approximate screen measurement in pixels | Stock | #14 | #15 |
| --- | ---: | ---: | ---: |
| Front sight top from screen top | 590 | 585 | 591 |
| Left edge of grip panel near row 950 | 1274 | 1230 | 1277 |

Idle motion can shift these readings by several pixels. At recoil the fingers remained visible and a casing appeared above and to the right. The shot frame catches the casing in flight, too late to measure the exact flash origin or emission time.

The converter checks the muzzle face against tip on obj19 and the top of the port against shell_source on obj15. In null97 space the native targets are approximately (1.76, 11.51, 28.96) and (2.04, 12.98, 9.47). Each reference stays on its own animated parent. Local distance checks guard against drift in the fitted geometry. The original event markers still drive the game. These checks cover the fixed export and do not guarantee clearance in every animation.

## UE5 static reference (#34)

Use an isolated clean copy of the tested game build, the local #30 HD PCT,
Blender 4.5 and the built 5.9 editor project. Run from the repository root
with a fresh build/pistol34 directory name and an empty /Game/Reference/Pistol
package. The scripts check the three input hashes. Existing UE assets and maps
are reused on rerun. Keep exports, screenshots and Content local.

~~~powershell
node tools/export-stock.mjs build/wrtest/dg build/stock30.pct build/pistol34
& 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/stock_blender.py -- build/pistol34
$scriptPath = (Resolve-Path tools/stock_ue.py).Path.Replace('\','/')
& 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
.\tools\preview-stock.cmd Side Stock
.\tools\preview-stock.cmd Side Restored
~~~

Use Oblique as the first argument for the second camera. Both variants use
one static mesh, identical lights and a diffuse texture (512 or 1024 square).
Mipmaps and streaming are disabled for close inspection. No runtime tuning
is implied. The five template parts have 598 triangles in Blender. Corner
UVs are preserved with a V flip for Blender. The reflected Blender basis
requires reversed winding. Template coordinates relative to null97 become
UE (Z,X,Y), with one cm per unit for comparison only. UE checks both bounds
and the position and orientation of tip and shell_source. Sockets use unit
scale. Hands, animation, physical calibration and player integration remain
separate work.

## Detail study (#45)

Start with the local #34 assets and a new build/pistol45 directory.
The Blender script uses the existing UVs and the #30 atlas layout.
It bevels the metal and grip edges, splits the panel faces for shallow
relief, and exports Steel and Grip slots with weighted normals. The UE
materials use separate metallic and roughness values for the same HD art.
Use an empty /Game/Reference/PistolDetail package on first import.

~~~powershell
New-Item -ItemType Directory build/pistol45
Copy-Item build/pistol34/Stock.blend,build/pistol34/Restored.bmp,build/pistol34/pistol.json build/pistol45
Copy-Item build/pistol45/Restored.bmp build/pistol45/Detail.bmp
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/detail_blender.py -- build/pistol45
& $blender --background --factory-startup --python-exit-code 1 --python tools/check_pistol_outline.py -- build/pistol45
$scriptPath = (Resolve-Path tools/stock_ue.py).Path.Replace('\','/')
$env:WR_PISTOL_DETAIL = '1'
try {
    & 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
} finally {
    Remove-Item Env:WR_PISTOL_DETAIL
}
.\tools\preview-stock.cmd Side Before
.\tools\preview-stock.cmd Side Detail
~~~

Side, Oblique and Grip each have matching Before and Detail levels with
a fourth fill light in both. The outline test casts rays against both
Blender meshes at 1600 x 900 pixel centers for the first two views. The
local build measured 99.71% and 99.73% intersection over union. This
compares projected geometry only. The detailed static study has 73,703
triangles before UE import. Most are on the grip. Optimize or bake the
relief before using it for gameplay.

## Body, slide and 4K finish (#47)

Use local copies of the #45 inputs. Keep the generated files in build and
the dedicated /Game/Reference/PistolPBR4K package. Use a fresh destination
for the first import. The editor script reuses existing assets.

~~~powershell
New-Item -ItemType Directory build/pistol47
Copy-Item build/pistol45/Stock.blend,build/pistol45/Detail.blend,build/pistol45/Restored.bmp,build/pistol45/pistol.json build/pistol47
node tools/pistol-pbr.mjs build/pistol47
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/finish_blender.py -- build/pistol47
& $blender --background --factory-startup --python-exit-code 1 --python tools/check_pistol_outline.py -- --finish build/pistol47
$scriptPath = (Resolve-Path tools/stock_ue.py).Path.Replace('\','/')
try {
    foreach ($variant in '1','PBR') {
        $env:WR_PISTOL_DETAIL = $variant
        & 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
    }
} finally {
    Remove-Item Env:WR_PISTOL_DETAIL
}
.\tools\preview-stock.cmd Side Detail
.\tools\preview-stock.cmd Side Finish
~~~

Compare Detail and Finish in Side, Oblique, Grip and Mark. The original
HD texture supplies the lettering and colors. Cubic resampling preserves
its layout while deterministic grain, brushing and crosshatching supply
new fine detail. The engraving is shaded through the normal, roughness
and occlusion channels. The four slotted caps, rolled edges and recessed
slide panels are mesh geometry. The Blender file previews base color.
UE connects all three 4096-square maps (sRGB color, DirectX tangent normal
and linear occlusion/roughness/metallic in RGB). These are art-directed
approximations. The source still contains painted lighting.

In Blender the static study measured 119,948 triangles. Silhouette IoU
against the stock mesh was 99.88% in profile and 99.86% at an angle.
The dense mesh and full-resolution preview settings target close-up
inspection. Review LODs and texture streaming before gameplay use.

## Steel and walnut game variant (#49)

Use the #47 local files and a fresh /Game/Reference/PistolOptimized package.
The surface pass uses the HD atlas to retain markings and the blue accents.
It combines directional abrasion, edge wear, stained walnut grain and a
diamond pattern with separate height and roughness responses. Blender
reduces each part before joining it into one static mesh with one material.

~~~powershell
New-Item -ItemType Directory build/pistol49
Copy-Item build/pistol47/Stock.blend,build/pistol47/Finish.blend,build/pistol47/Restored.bmp,build/pistol47/pistol.json build/pistol49
node tools/pistol-pbr.mjs build/pistol49 --game
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/game_blender.py -- build/pistol49
& $blender --background --factory-startup --python-exit-code 1 --python tools/check_pistol_outline.py -- --game build/pistol49
$env:WR_GAME_DIR = 'build/pistol49'
node --test tests/pistol-pbr.test.mjs
$scriptPath = (Resolve-Path tools/stock_ue.py).Path.Replace('\','/')
try {
    $env:WR_PISTOL_DETAIL = 'GAME'
    & 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
} finally {
    Remove-Item Env:WR_PISTOL_DETAIL
}
.\tools\preview-stock.cmd Side Game
~~~

Compare Finish and Game with Side, Grip, Mark or Oblique. Game retains
4096-square masters and uses resident 2048-square maps with mip chains
to avoid blurred startup frames. Global streaming stays enabled.
The local base mesh has 14,860 Blender triangles vs 119,948 in Finish.
The two stock silhouette IoUs were 99.88% and 99.86%. UE generated three
LODs with 14,123 / 7,321 / 2,338 vertices and screen thresholds 0.32 and
0.12. This is a static asset test. Campaign performance, rigging and
first-person animation are outside these measurements.

## First-person animation preview (#51)

Build the UE editor and game with tools/build-ue5.ps1. Use a clean
disposable game copy, Blender 4.5 and the generated #49 material and
backdrop. Start with a new build/pistol51 directory and an empty
/Game/Reference/FP51 package. The importer reuses existing maps and FBX
assets. Keep all generated files, game data and captures local.

~~~powershell
New-Item -ItemType Directory build/pistol51
Copy-Item build/wrtest/dg/database/pwp_clt.tpl,build/wrtest/dg/textures/weapons/Arm01.pct,build/pistol49/Finish.blend,build/pistol49/Game.tga build/pistol51
node tools/arms.mjs build/pistol51
$env:WR_ARMS_DIR = 'build/pistol51'
node --test tests/arms.test.mjs
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/game_blender.py -- --parts build/pistol51
& $blender --background --factory-startup --python-exit-code 1 --python tools/arms_blender.py -- build/pistol51
$scriptPath = (Resolve-Path tools/arms_ue.py).Path.Replace('\','/')
& 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
.\tools\preview-arms.cmd
~~~

In the local View_IDLE map, -WRHands enables keyboard preview. Keys 1
through 8 select idle, run, shoot, reload, put away, draw, prepare and
forced reload. Shooting continues into recovery and putting away into
drawing. The sequence order and automatic transitions are preview choices.
The camera is fixed at the reconstructed template origin with 90 degree
horizontal FOV. No level, HUD, firing logic, sound or movement is included.

The converter reads both sets of 440 vertices, their weights and joint-local
points, and 60 transform tracks. Blender solves inverse binds, ignoring
near-zero influences, and bakes the original keys to a flat deform rig.
Visibility is approximated with collapsed geometry. The player samples
discrete source keys at the stored clip durations. The individual View_
maps use rate-adjusted looping playback. This skeletal mesh uses the #49
base geometry. Static mesh LODs do not transfer automatically.

For the optional silent reel add -WRReel -BENCHMARK -FPS=30
-BENCHMARKSECONDS=12 -RenderOffscreen -ResX=1920 -ResY=1080 to an
unattended editor game run on View_IDLE with -WRHands. This writes
Arms0000.png through Arms0272.png in Saved/Screenshots/WindowsEditor.
Use a fresh capture directory or back up any earlier frames and MP4.
Run Blender in background with --python tools/arms_reel.py to encode
screenshots/51-first-person.mp4.

## First-person surface pass (#53)

Use the #51 files, the #49 material and a fresh FP53 package. Rebuild
the editor with tools/build-ue5.ps1 so the player looks up sequences
beside the selected mesh. From the repository root run

~~~powershell
New-Item -ItemType Directory build/pistol53
Copy-Item build/pistol51/Arm.dds,build/pistol51/arms.json,build/pistol51/Parts.blend build/pistol53
node tools/arms-surface.mjs build/pistol53
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/arms_blender.py -- --detail build/pistol53
& $blender --background --factory-startup --python-exit-code 1 --python tools/check_arms.py -- build
$scriptPath = (Resolve-Path tools/arms_ue.py).Path.Replace('\','/')
try {
    $env:WR_HANDS_DETAIL = '1'
    & 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' (Resolve-Path engine/WillRock/WillRock.uproject).Path -unattended -NoLiveCoding -d3d12 -RenderOffscreen "-ExecutePythonScript=$scriptPath"
} finally {
    Remove-Item Env:WR_HANDS_DETAIL
}
.\tools\preview-arms.cmd detail
~~~

The new arm surfaces use bounded Catmull-Clark smoothing, sleeve folds,
up to four normalized bone influences and 2048-square color, tangent
normal and packed occlusion/roughness maps. The pattern follows the
original Arm01 atlas. The two arms have 41,496 triangles combined. The
Blender check compares all eight actions, including key times and values.
It does not prove that the surfaces never intersect. Use the #51 capture
procedure with /Game/Reference/FP53/View_IDLE and pass -- --detail to
arms_reel.py. The new capture uses Hands0000.png through Hands0272.png.
Keep both reels and all derived assets local.
