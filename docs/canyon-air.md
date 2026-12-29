# Canyon atmosphere

Use the [local material map](outdoor-materials.md) and isolated game copy.
Close the editor before rebuilding. Use the same PowerShell variables for
the editor, project and Blender as in the material instructions.

```powershell
./tools/build-ue5.ps1 -Verify
$script = (Resolve-Path tools/canyon_air.py).Path.Replace('\','/')
& $ue $project -RenderOffscreen -unattended -NoLiveCoding "-ExecutePythonScript=$script"
./tools/play-atmosphere.cmd
```

The importer creates local assets in /Game/Air67. Existing imports are
reused. The new launcher enables -WRAir on Material63. Running the previous
launcher keeps the previous scene. The new component sets volumetric height
fog and sun scattering at runtime. Three instanced layers carry drifting
specks, low dust and soft streaks aligned with the key light. Streaks are
an artistic supplement to volumetric shadows. They are placed for the
opening viewpoint. The particles do not participate in collision.

The loop and gust use ambient_draught_loop and ambient_draught. Steps use
the two player_step_gravel effects and alternate by grounded distance.
These local effects fit the gravel approach. Original zone assignments
and mix settings have not been established. Terrain-specific switching
outside the opening and music are outside this pass.

## Matched reel

Retain the #63 Restored and Tour63 frames and logs. With the same map and
flags as the #63 replay, run the following from the checkout root.

```powershell
& $ue $project $map @flags -WRAir -WRDetailTour -BENCHMARKSECONDS=13 "-abslog=$PWD/build/air67/tour67.log"
& $ue $project $map @flags -WRAir -WROutdoorReplay -BENCHMARKSECONDS=11 "-abslog=$PWD/build/air67/play.log"
& "$bin/blender.exe" --background --factory-startup --python-exit-code 1 --python tools/outdoor_reel.py -- --air
```

The offline captures use -nosound. The comparison combines the local
WAVs on one continuous timeline with the logged step frames and gust
onset. The inspection shots continue the wind through the cuts. The
soundtrack represents the right pane only. The encoder checks all nine
camera-route position samples, the frame sequences and decoded duration.
The local MP4 and paired stills use the screenshots/67-atmosphere prefix.
