# Outdoor silhouette study

Build the [art variant](outdoor-art.md) first. Retain its original 240 gameplay
frames and build/art59/play.log. This pass reuses its materials and sand.
The hidden #57 collision and the #59 sun, fill and Lumen settings are unchanged.
Use the same PowerShell variables as the art variant instructions. Close UE
before recompiling. Generated game content and recordings stay local.

```powershell
./tools/build-ue5.ps1 -Verify
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_art.py -- --sculpt
$env:WR_SCULPT = "1"
try {
    & $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
} finally {
    Remove-Item Env:WR_SCULPT
}
./tools/play-sculpt.cmd
```

The generator reuses existing packages under /Game/Sculpt61. Start with a
fresh destination for a new conversion. The map keeps the OutdoorArt leaf
name for the camera settings. The full package path distinguishes captures.

## Shape decisions

Shared tangent planes curve the inside of source triangles. Angle-weighted
normals span UV splits. Open and non-manifold edges are pinned during that
step. Each profile limits the added curvature in centimetres. Later surface
noise, bevels and smoothing are separate operations.

* The foreground boulder uses a tighter radius than the canyon walls.
* The temple keeps straight masonry runs with narrow bevels. An inset stone
  moulding follows the existing pediment triangle. Capitals and shafts retain
  their original axes and texture coordinates.
* The standing figures and lion carvings use separate curvature limits.
  Broken sculpture edges receive less rounding. A smoothed height field
  follows the figures on the plinth and suppresses grit in the relief.

These are procedural interpretations of source meshes. The comparison
covers the captured views. Other viewpoints can still expose seams, baked
shading or angular contours, especially on distant low-resolution surfaces.

## Verify the comparison

```powershell
New-Item -ItemType Directory -Force build/sculpt61/before
Copy-Item engine/WillRock/Saved/Screenshots/WindowsEditor/Art*.png build/sculpt61/before/
$flags = @('-game','-d3d12','-RenderOffscreen','-ResX=1920','-ResY=1080','-windowed','-ExecCmds=r.MotionBlurQuality 0,r.Shadow.Virtual.Enable 1,r.Streaming.FullyLoadUsedTextures 1','-BENCHMARK','-FPS=30','-nosound','-unattended')
foreach ($id in 59,61) {
    $package = if ($id -eq 59) { 'Art59' } else { 'Sculpt61' }
    & $ue $project "/Game/$package/OutdoorArt?game=/Script/WillRock.WRRangeMode" @flags -WRDetailTour -BENCHMARKSECONDS=13 "-abslog=$PWD/build/sculpt61/tour$id.log"
}
& $ue $project '/Game/Sculpt61/OutdoorArt?game=/Script/WillRock.WRRangeMode' @flags -WROutdoorReplay -BENCHMARKSECONDS=11 "-abslog=$PWD/build/sculpt61/play.log"
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_reel.py -- --sculpt
```

The silent reel opens with eight seconds of gameplay. Four two-second
inspection shots follow. Each camera settles for 12 uncaptured ticks at the
cut. The encoder checks recorded pawn positions, Lumen stats, the capture
sequences and decoded frame count and dimensions. See screenshots/61-sculpt.mp4.
