# Single-player pistol range

Use the local detailed FP53 rig from [weapon integration](weapon-integration.md)
and an isolated working copy with the two Colt WAVs in build/wrtest/dg/sounds.
Keep all game files, generated maps, audio and footage local. Close the editor
before building. In PowerShell from the checkout root run

```powershell
./tools/build-ue5.ps1 -Verify
$ue = 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path engine/WillRock/WillRock.uproject).Path
$script = (Resolve-Path tools/create_range.py).Path.Replace('\','/')
& $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
./tools/play-range.cmd
```

The generator preserves an existing Range55 map. The launcher selects the
range game mode only for this session. Use WASD, mouse look, Space to jump,
left click or hold to fire and R to reload. A center hit removes the red disk.
Restart the session to restore the three disks. Alt+F4 exits.

The local animation data supplies 150 ms for firing, 130 ms for recovery and
2230 ms for each reload. Reload requests during recoil are queued. The
14-round magazine with unlimited reserve is inferred from the reference HUD.
Movement speed, jump, trigger repeat, instantaneous center trace, muzzle
position and lighting are prototype settings. No enemy damage model or
campaign logic is included. This mode loads uncooked local assets.

## Repeatable capture

Use the same PowerShell variables after generating the map. The replay drives
the pawn with scripted inputs at a fixed timestep. It overwrites Range0000
through Range0389 in Saved/Screenshots/WindowsEditor. The encoder checks
the capture log, adds local effects at the recorded frames and checks the MP4.

```powershell
New-Item -ItemType Directory -Force build/fps55
& $ue $project '/Game/Maps/Range55?game=/Script/WillRock.WRRangeMode' -game -WRGameplayReel -d3d12 -RenderOffscreen -ResX=1920 -ResY=1080 -windowed '-ExecCmds=r.MotionBlurQuality 0' -BENCHMARK -FPS=30 -BENCHMARKSECONDS=16 -nosound -unattended "-abslog=$PWD/build/fps55/final.log"
& 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/range_reel.py
```

Expected output is screenshots/55-gameplay.mp4, 13 seconds at 30 fps.
The automated pass does not test physical mouse input or live audio output.
