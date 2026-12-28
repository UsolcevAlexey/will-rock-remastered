# Will Rock Remastered

Unofficial visual and compatibility project for the single-player campaign of Will Rock 1.2 on Windows 10 and 11.

**Status — planning.** This repository contains the project layout only. No playable build or graphics patch is available yet.

## Design goals

Preserve the campaign, scripts, enemy behavior, weapon balance, movement, collision, saves and original audio. Improve rendering, materials, lighting, effects and widescreen UI while keeping enemies and pickups readable. Multiplayer and co-op are outside the scope.

## First milestone

1. Record the original version, graphics API and baseline behavior using a separate local installation.
2. Check startup, video playback, input, saves and a level transition at 1920×1080.
3. Compare a dgVoodoo2 and ReShade setup with a separate RTX Remix compatibility test. Neither route is verified yet.
4. Compare the same camera positions, frame times, VRAM use and gameplay timing before choosing a renderer. Repeat on both target operating systems.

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
