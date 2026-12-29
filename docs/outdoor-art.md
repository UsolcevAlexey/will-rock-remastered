# Outdoor art variant

Start with the [local #57 conversion](outdoor.md), including its scene.json,
BMP files and uncooked UE packages. Keep the original game and all derived
content local. Use Blender 4.5 and its bundled NumPy. Close the editor and run
the following from the project root in PowerShell.

```powershell
$bin = "C:/Program Files/Blender Foundation/Blender 4.5"
$ue = "E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
$project = (Resolve-Path engine/WillRock/WillRock.uproject).Path
$script = (Resolve-Path tools/outdoor_art_ue.py).Path.Replace('\','/')
./tools/build-ue5.ps1 -Verify
& "$bin/4.5/python/bin/python.exe" tools/outdoor_surface.py
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_art.py
& $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
./tools/play-art.cmd
```

The importer reuses existing packages. Use a fresh Art59 destination for a
new conversion. The six visible meshes use Nanite. A hidden #57 mesh handles
collision. Surface displacement therefore has no effect on the capsule or
hit traces. Small differences between visible and physical surfaces are
expected. Source layout, tilt, UVs and artwork guide the geometry and maps.

* Cliffs use world-space ridges. Gravel uses shallow undulation and a seeded
  pebble field. Four base textures receive 4096-square colour, normal and
  packed occlusion/roughness maps.
* Nine stone and sculpture surfaces receive 2048-square maps. Shaft grooves
  taper at both ends. The plinth relief follows source luminance. Fragments
  receive local smoothing. These are procedural refinements of the supplied
  artwork. Fine details are interpretive.
* Mesh distance field generation is project-wide. Camera overrides for Lumen
  GI, reflections and white balance only apply to OutdoorArt. The launcher
  enables virtual shadow maps and full loading of used textures. This mode
  trades memory for image stability. It has not been profiled for shipping.

## Replay

Retain the #57 replay log and all 240 Outdoor frames. The comparison checks
the nine recorded pawn locations and grounded state, then pairs frames at
30 fps. Both runs use the same scheduled W input. This is a silent capture.

```powershell
New-Item -ItemType Directory -Force build/art59/before
Copy-Item engine/WillRock/Saved/Screenshots/WindowsEditor/Outdoor*.png build/art59/before/
& $ue $project '/Game/Art59/OutdoorArt?game=/Script/WillRock.WRRangeMode' -game -WROutdoorReplay -d3d12 -RenderOffscreen -ResX=1920 -ResY=1080 -windowed '-ExecCmds=r.MotionBlurQuality 0,r.Shadow.Virtual.Enable 1,r.Streaming.FullyLoadUsedTextures 1' -BENCHMARK -FPS=30 -BENCHMARKSECONDS=11 -nosound -unattended "-abslog=$PWD/build/art59/play.log"
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_reel.py -- --art
```

Check the LumenScene stats in build/art59/play.log, then inspect
screenshots/59-art.mp4 and the paired still screenshots/59-art.png.
