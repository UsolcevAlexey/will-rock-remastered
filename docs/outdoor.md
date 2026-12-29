# Outdoor opening in UE5

This local prototype needs the [range](range.md) rig and sounds, a separate
working copy of the game at build/wrtest/dg, Node 24, Blender 4.5 and UE 5.9.
Keep original files, derived meshes, maps and footage outside Git. From the
checkout root with the editor closed, use PowerShell.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'
$ue = 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path engine/WillRock/WillRock.uproject).Path
$script = (Resolve-Path tools/outdoor_ue.py).Path.Replace('\','/')
./tools/build-ue5.ps1 -Verify
node tools/outdoor.mjs
& $blender --background --factory-startup --python-exit-code 1 --python tools/outdoor_blender.py
& $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
./tools/play-outdoor.cmd
```

The importer reuses existing packages. Run it on a fresh local Outdoor57
asset folder and OutdoorStart map for a new conversion. The launcher selects
the pistol mode without changing the default map. Use WASD, mouse, Space,
left click and R.

## Scope and checks

The reader is specific to the observed lev_1_1_outdoor.lg layout. It checks
identity node transforms, converts positions relative to start_pos and maps
the first UV set to base textures. The Blender export uses 100 cm per scene
unit. UE reflects the lateral axis once to match the reference. All 445
textured environment chunks share this transform. The FBX contains 43,280
triangles with 65 material slots. The player settles on per-triangle collision.
The Blender ground ray at the origin hits gravel at -233.12 cm. Check the
capsule center near -143 cm and grounded samples in the replay log.

Only the opening route has been compared. The importer skips 12 untextured
zone records and two sky sections. UE supplies sky and lighting. Original
baked lighting, detail layers, dynamic entities, triggers, AI, subtitles and
transitions are outside this pass. The static mesh does not implement
individual object behaviors. Walk speed is an estimate from this route.

## Local comparison

Supply 240 silent 1920 x 1080 reference frames at 30 fps from the isolated
original game in build/original57/frames/orig0000.jpg through orig0239.jpg.
Start a fresh campaign, keep the mouse still and hold W from frame 45 until
frame 105. UE replays the same input schedule through character movement.
The fixed-step run overwrites Outdoor0000.png through Outdoor0239.png in
Saved/Screenshots/WindowsEditor. The two simulations are independent.

```powershell
& $ue $project '/Game/Maps/OutdoorStart?game=/Script/WillRock.WRRangeMode' -game -WROutdoorReplay -d3d12 -RenderOffscreen -ResX=1920 -ResY=1080 -windowed '-ExecCmds=r.MotionBlurQuality 0' -BENCHMARK -FPS=30 -BENCHMARKSECONDS=11 -nosound -unattended "-abslog=$PWD/build/level57/play.log"
& $blender --background --factory-startup --python-exit-code 1 --python tools/outdoor_reel.py
```

The local outputs are screenshots/57-outdoor.mp4 and screenshots/57-outdoor.png.
