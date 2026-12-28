# Will Rock Remastered

Unofficial visual and compatibility project for the single-player campaign of Will Rock 1.2 on Windows 10 and 11.

**Status — first scene tested on Windows 11.** See [renderer tests](docs/renderer-tests.md) for the 1080p configuration, optional depth probe and limitations. No game files or third-party binaries are included.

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
