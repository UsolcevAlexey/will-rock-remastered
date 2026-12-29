# Will Rock Remastered

Unofficial visual and compatibility project for the single-player campaign of Will Rock 1.2 on Windows 10 and 11.

**Current direction — preserve the original art.** Follow the [visual roadmap](docs/visual-roadmap.md). Keep recognizable shapes, colors, proportions and animation. Refine surface detail using the installed assets as references.

## Unreal Engine 5.9 project

The [Win64 C++ project](engine/WillRock/WillRock.uproject) starts on a local scale test map. This scene uses the engine template and primitives only. It tests scale, lighting and player spawning before the campaign import. The default flying pawn uses WASD and mouse look.

Install UE 5.9 with templates and Visual Studio 2022 with [the C++ components](configs/ue5.vsconfig). From PowerShell in this repository, adjust the engine directory for your installation and run the following with the editor closed.

~~~powershell
$ue = 'E:\Epic Games\UE_5.9'
./tools/check-ue5.ps1 -EngineRoot $ue
./tools/build-ue5.ps1 -EngineRoot $ue -Verify
& "$ue\Engine\Binaries\Win64\UnrealEditor.exe" (Resolve-Path engine/WillRock/WillRock.uproject).Path
~~~

The build script compiles both Development targets and generates Content/Maps/ScaleTest.umap on first use. Later builds preserve local edits. To regenerate the map, move your existing copy to a backup location outside Content first. Verification runs the game in a separate editor process with DirectX 12 and checks the map and player possession in build/ue5-logs/Play.log. This is an uncooked smoke test. Keep Content, generated files and installed game data out of Git.

## Stock pistol restoration (#30)

The first pass uses a repainted 1024×1024 atlas on the unchanged first-person model. Tested in the opening level at 1920×1080. The grip, slide and markings follow the original artwork. Fine lettering is an approximation. The separate clip shares the texture and needs further inspection.

With PowerShell on Windows and Node 24, supply a local square opaque PNG matching the original UV layout and a clean copy of the 512×512 single-level template.

~~~powershell
./tools/stock-pistol.ps1 build/stock30.png build/wrtest/dg/textures/weapons/new_gun1.pct build/stock30.pct
~~~

The output must be a new file. With the game closed, replace only textures/weapons/new_gun1.pct in a disposable copy. Restore that file from the clean copy to undo the change. The repository includes the converter. The local artwork and game data stay private.

## Archived Aegis sidearm study

[Download the model](assets-src/sidearm/sidearm.glb) or rebuild a standalone interactive viewer. Aegis is a new visual concept with separate frame, slide and magazine groups. Its two attachment markers use provisional coordinates. A reduced 5,672-triangle version ran in the first campaign level with the original hands. See the [integration test and rollback instructions](docs/weapon-integration.md).

Run from the repository root with Node.js 24 and npm. The GLB is already included. The second command regenerates it from source.

~~~sh
npm install --prefix build/deps --no-save --ignore-scripts three@0.170.0
node assets-src/sidearm/model.mjs
node tools/studio/pack.mjs
node --test tests/*.test.mjs
~~~

Open build/Sidearm.html locally in a WebGL 2 browser. Drag to orbit and scroll to zoom. Keys 1–3 switch views, L changes the light and R resets framing. The file embeds the model, Three.js and its license. It works offline without a server or game installation. The viewer adds procedural grain over the base GLB materials. Other viewers show the base materials only.

## Temple Light 0.2

This optional ReShade pass adds warm highlights, cool shadows, local contrast and a light distance haze. It uses the original geometry and textures. The first outdoor temple is the only scene tested.

1. Prepare the separate [D3D11 test copy](docs/renderer-tests.md) with the optional ReShade setup. Leave Probe disabled.
2. Copy [TempleLight.fx](shaders/TempleLight.fx) and [Temple02.ini](configs/Temple02.ini) into bin. Include that folder in the ReShade effect search path.
3. With the game closed, set the existing GENERAL section of ReShade.ini to use the preset below. Launch from bin and check ReShade.log for successful compilation.

~~~ini
[GENERAL]
PresetPath=.\Temple02.ini
~~~

Strength controls the whole pass. Detail adjusts local contrast and Haze controls the distant tint. To reproduce the reference view, select a separate preset containing only `Techniques=` and restart. Compare at the first outdoor spawn without moving.

The pass skips pixels with zero or maximum depth, including much of the HUD in this scene. A missing depth buffer can leave the view unchanged. The effect may also skip world pixels behind transparent HUD panels. Video startup remains unreliable on this setup. Keep original files and saves separate.

The 0.2 preset adds three controls. Contact darkens small depth concavities, SoftLight warms shaded areas near bright surfaces and Smoothing reduces stair steps on contrasting edges. These are screen-space approximations. They cannot account for hidden geometry or off-screen light. For the earlier appearance use [Temple.ini](configs/Temple.ini) with the new controls at zero.

Both 0.2 iterations compiled under ReShade 6.9.1 at 1920×1080. The initial contact filter produced dark bands on sand. The revised filter uses a half-resolution R8 intermediate, a smaller radius and a softer reconstruction. Matched local captures show stronger separation around the rubble and column bases. Verify other scenes for halos and UI artifacts before wider use.

## Texture format experiment

The first outdoor level lists stones_oblom.pct as Texture_20. Its format 12 payload matches the DXT1 mapping in the [Noesis plugin](https://github.com/AlexKimov/saber-file-formats/blob/main/plugins/noesis/fmt_wlr_pct.py). The observed layout contains ten mip levels starting at 512 × 512. This does not identify which individual rocks use the texture.

Run these commands from the repository root with Node.js and a disposable copy under game/. Create the ignored build/ directory first. Output paths must be new.

~~~sh
node tools/pct-bc1.mjs export game/textures/stones_oblom.pct build/stone.dds
node tools/pct-bc1.mjs pack game/textures/stones_oblom.pct build/stone-check.pct build/stone.dds
~~~

The unedited round trip produced identical SHA-256 hashes. The packer accepts only the exact generated DDS header and payload length. It does not generate mipmaps. Edited textures have not been tested in game. Keep DDS and PCT files local.

## Design goals

Preserve the campaign, scripts, enemy behavior, weapon balance, movement, collision, saves and original audio. Improve rendering, materials, lighting, effects and widescreen UI while keeping enemies and pickups readable. Multiplayer and co-op are outside the scope.

## Repository layout

| Path | Purpose |
| --- | --- |
| src/renderer, shaders | Rendering code and shader sources |
| src/compatibility | Windows compatibility changes |
| src/launcher, src/ui | Startup settings and interface |
| configs, tools | Presets and development utilities |
| tests, docs | Regression checks and technical findings |
| screenshots | Local comparison captures, ignored by Git |
| .github | Repository automation and templates |

## Local setup

Keep your own Will Rock 1.2 installation outside this repository or under the ignored game/ directory. Work on a copy and back up saves before testing. No game installation is required to inspect this scaffold.

Do not commit game binaries, extracted assets, music, saves, credentials or third-party packages. Check redistribution terms before adding any dependency. This project is independent of Saber Interactive and Ubisoft.
