# Single-player arsenal (#18)

WRRangeMode uses the same pawn in the range and the outdoor prototype.
Prepare the local [weapon assets](weapon-import.md), Range55 audio and
[enemy data](#editor-checks) first. Generated files stay outside Git.

| Key | Weapon | Range behavior |
| --- | --- | --- |
| 1 | Shovel | One short sweep at contact |
| 2 | Colt | Recoil, recovery and unlimited reload supply |
| 3 | Shotgun | Pellet spread, pump action and shell ejection |
| 4 | Lewis | Continuous fire from one pool |
| 5 | Crossbow | Bolt flight, recocking and right-button zoom |
| 6 | Acid | Droplets and swelling on a lethal hit |
| 7 | Fireball | Flight audio and radial damage |
| 8 | Medusa | Beam pierces enemies until cover, stone shatters on death |
| 9 | Minigun | Spin up, sustained fire, spin down and belt reload |
| 0 | Grenade | Contact detonation or a proximity mine on landing |
| - | Atomic | Hold to prepare, release to launch in an arc, 304.8 cm blast |

Use the wheel or brackets to cycle usable weapons, left mouse or Ctrl to
attack and R to reload. Switching preserves each magazine and reserve.
The HUD shows the active weapon, rounds and action progress. The optional
`-WRNuke83` swaps the Medusa rig for the archival variant in slot 8.

The [Windows manual, pp. 7–11](https://oldgamesdownload.com/manual/will-rock-windows-manual-english/)
provides controls and qualitative behavior. Durations come from local
templates. Release offsets use pose markers where available. Magazine
sizes, reserves, damage, spread, projectile speeds, some sound assignments,
blast and trigger distances other than the atomic radius still need
calibration. The range starts with every imported weapon available.
Campaign pickups, underwater rules and live gameplay parity remain open.

## Editor checks

Build WillRockEditor after preparing all eleven rigs. The integration
test also uses the local minotaur export at `build/mino69/mino.bin` and
its imported materials. Generate the particle atlas, smoke, fire and
brass materials and import the extra Colt casing sound from the test copy.
Run from the checkout root in PowerShell with the editor closed.

```powershell
$ue = 'E:/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path engine/WillRock/WillRock.uproject).Path
$script = (Resolve-Path tools/weapon_fx_ue.py).Path.Replace('\','/')
& $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
& $ue $project -RenderOffscreen -unattended -NoLiveCoding -nosound '-ExecCmds=Automation RunTests WillRock.Arsenal;Quit' '-TestExit=Automation Test Queue Empty'
$env:WR_ARSENAL_BUILD='build'
node --test tests/arsenal.test.mjs
```

The transition test checks input sequences at 30, 60 and 144 Hz.
Integration uses an unsaved preview world. It checks rig selection,
target hits, ammunition, effects, proximity, cover and terminal reactions.
Sound assets are loaded without listening. Neither test establishes
camera alignment, perceived smoke density or the in-game mix.

## Range55 map setup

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
position and lighting are prototype settings. The range map itself contains target disks. The outdoor prototype can
also load the minotaur. This mode loads uncooked local assets.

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
