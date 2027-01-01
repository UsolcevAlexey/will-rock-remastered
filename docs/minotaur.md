# Minotaur combat prototype (#69)

Use a separate local game copy at build/wrtest/dg. Keep game assets, caches,
UE Content and captures out of source control. Requires the #53 first-person
rig, #55 Colt audio and #63 OutdoorArt map in the editor project.

1. Run node tools/mino.mjs from the repository root.
2. Run Blender 4.5 in background mode with --factory-startup --python-exit-code 1 --python tools/mino_bake.py.
3. Build the project with tools/build-ue5.ps1 and run tools/mino_ue.py with
   the UE editor Python commandlet. The importer skips existing assets.
4. tools/play-minotaur.cmd starts the interactive temple encounter.
   Mouse up raises the camera. Both axes use a 0.18 multiplier on the
   controller delta. Options -WRStatue and -WRAppear change the first entry.

The practice enemy returns at full health five seconds after each lethal
hit, including disintegration. It uses its initial position or the player's
starting point if the player is within 180 cm of the spawn. Player health
and inventory persist. Restart the encounter after player defeat.
This training behavior is separate from the observed first-level statue.
The scripted -WRFight replay and experimental -WRRegen animation retain
their own timing and do not use the practice timer.

The original 105-node template supplies bone-local vertices, weights, tracks,
UVs and mesh visibility. Blender evaluates 807 poses into a local little-endian
vertex cache. UE draws indexed source triangles with recomputed normals and
original diffuse maps. This prototype is for an uncooked desktop editor run.

For a non-rendering smoke test use the launcher map and mode with -WRMino
-WRFight -nullrhi -nosound -BENCHMARK -FPS=30 -BENCHMARKSECONDS=13.
The scripted inputs aim and fire through normal gameplay traces. Check the
WR mino log for projectile damage, melee damage, hit reactions and death.

AI is reconstructed. The test fight suggested 3 HP per slash and 4 per axe.
Difficulty scaling, enemy health (four Colt hits here), hit capsule, attack
selection, timings of effects, projectile speed and pursuit are provisional.
Sight and direct pursuit do not implement navigation around obstacles.
The test placement is independent of the original multi-enemy level script.
Audio uses local effects. The headless test checks event dispatch only.
