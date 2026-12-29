# Opening material reconstruction

Use the separate local [#61 map and captures](outdoor-sculpt.md), the #57
T_*.bmp files, Blender 4.5 with NumPy, and the matching UE5.9 editor. Keep
all derived art, logs and footage local. The geometry, UVs, collision, lights
and cameras come from #61. The importer creates a copy of the map and sets
material overrides on the new components. The original mesh slots and #61
packages remain unchanged.

## Build from the checkout root

```powershell
$bin = "C:/Program Files/Blender Foundation/Blender 4.5"
$ue = "E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
$project = (Resolve-Path engine/WillRock/WillRock.uproject).Path
$script = (Resolve-Path tools/outdoor_art_ue.py).Path.Replace('\','/')
./tools/build-ue5.ps1 -Verify
& "$bin/4.5/python/bin/python.exe" tools/outdoor_restore.py
$env:WR_RESTORE = '1'
try {
    & $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
} finally {
    Remove-Item Env:WR_RESTORE
}
./tools/play-materials.cmd
```

Use a fresh Material63 package folder for a new conversion. Imports reuse
existing assets. The generator creates 31 colour, tangent normal and packed
occlusion/roughness sets under build/material63. The longest side is 4096
for gravel and cliffs, 2048 for primary carvings, walls and statues, and
1024 for secondary masonry. The source aspect ratio is preserved.

## Artistic constraints

All imagery follows the original UVs. Cubic interpolation samples texel
centres. Repeating stone and gravel tiles wrap, while figure atlases clamp
at the image boundary. Relief follows local light and dark changes. The
stone veins, chips, pores and roughness are seeded interpretations. The
source has baked highlights and shadows, so a physical surface cannot be
recovered exactly. No new iconography is introduced.

The palette check compares the encoded colour map against source RGB values
on a 0 to 255 scale. The report in build/material63/palette.json records
the worst mean channel drift, mean absolute error across 4 by 4 source
texel regions and correlation of downsampled intensity. These are texture
checks before engine compression, lighting and tone mapping. They do not
measure perceived colour or guarantee perfect preservation of every line.

## Replay

Keep the 240 Sculpt frames and 240 Tour61 frames and the two #61 capture
logs. Use the following commands with the same shell variables.

```powershell
$map = '/Game/Material63/OutdoorArt?game=/Script/WillRock.WRRangeMode'
$flags = @('-game','-d3d12','-RenderOffscreen','-ResX=1920','-ResY=1080','-windowed','-ExecCmds=r.MotionBlurQuality 0,r.Shadow.Virtual.Enable 1,r.Streaming.FullyLoadUsedTextures 1','-BENCHMARK','-FPS=30','-nosound','-unattended')
& $ue $project $map @flags -WRDetailTour -BENCHMARKSECONDS=13 "-abslog=$PWD/build/material63/tour63.log"
& $ue $project $map @flags -WROutdoorReplay -BENCHMARKSECONDS=11 "-abslog=$PWD/build/material63/play.log"
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_reel.py -- --restore
```

The encoder verifies matching gameplay positions and frame counts. It
exports screenshots/63-materials.mp4 and five paired PNG frames. The first
eight seconds show the spawn route. The remaining shots inspect rock,
plinth, temple and sculpture under matched lighting.

## Optional streaming profile

Run tools/play-streaming.cmd to test the same map with demand-based texture
loading. The full-load launcher remains the default. The profile updates
streaming decisions every frame, allows 128 MiB of temporary loading memory
and requests a 1.5 boost. It may add CPU work and temporary memory pressure.

After building, run these commands from the checkout root with UE closed.

```powershell
./tools/check-materials.ps1
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/compare_materials.py
```

Open tools/compare-materials.html to scrub six paired frames. See
build/residency65/comparison.csv for sampled resident mip sizes for project
2D textures and the 93 Material63 maps. These estimates exclude driver
allocation overhead, buffers and temporary data. The test is a fixed-step
1080p replay with captures, unsuitable for FPS or total VRAM estimates.
The first sample can include ongoing loads. RGB columns report absolute
channel differences in encoded PNG values from 0 to 255. Temporal lighting
and anti-aliasing can also change the differences between runs.
