# Will Rock Remastered

Unofficial visual and compatibility project for the single-player campaign of Will Rock 1.2 on Windows 10 and 11.

**Status — first scene tested on Windows 11.** See [renderer tests](docs/renderer-tests.md) for the 1080p configuration, optional depth probe and limitations. No game files or third-party binaries are included.

## Temple Light 0.1

This optional ReShade pass adds warm highlights, cool shadows, local contrast and a light distance haze. It uses the original geometry and textures. The first outdoor temple is the only scene tested.

1. Prepare the separate [D3D11 test copy](docs/renderer-tests.md) with the optional ReShade setup. Leave Probe disabled.
2. Copy [TempleLight.fx](shaders/TempleLight.fx) and [Temple.ini](configs/Temple.ini) into bin. Include that folder in the ReShade effect search path.
3. With the game closed, set the existing GENERAL section of ReShade.ini to use the preset below. Launch from bin and check ReShade.log for successful compilation.

~~~ini
[GENERAL]
PresetPath=.\Temple.ini
~~~

Strength controls the whole pass. Detail adjusts local contrast and Haze controls the distant tint. To reproduce the reference view, select a separate preset containing only `Techniques=` and restart. Compare at the first outdoor spawn without moving.

The pass skips pixels with zero or maximum depth, including much of the HUD in this scene. A missing depth buffer can leave the view unchanged. The effect may also skip world pixels behind transparent HUD panels. Video startup remains unreliable on this setup. Keep original files and saves separate.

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
