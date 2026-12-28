# Visual rebuild roadmap

The goal is a single-player visual rebuild that retains the original campaign, timing, controls, encounters, progression, saves and audio from the player's installation. Networking is out of scope. Use disposable copies for all game tests. Keep the installation, derived resources and captures out of Git.

| Stage | GitHub issues | Exit evidence |
| --- | --- | --- |
| First model | #11–13 | Document the original hierarchy, export an original sidearm and inspect it from three views. |
| Integration trial | #14–18 | Show the weapon in motion in a disposable game environment with working attachment points and rollback. |
| Front end | #19–21 | Navigate a new single-player menu, settings and HUD with keyboard and mouse. Check Russian labels and scaling. |
| Opening courtyard | #22–24 | Compare authored materials, rebuilt geometry and lighting from the original camera. Check collision and events. |
| Character trial | #25 | Compare silhouette, pose, animation events and collision for one enemy. |
| Campaign rollout | #26 | Inventory outstanding replacements and verify every level, including transitions, saves and performance on Windows 10 and 11. |

## Engine decision

Keep the original runtime as a reference. Use portable GLB assets for design review. The Three.js studio is a preview tool. A game engine has not yet been selected.

Start #14 with an unchanged model round trip and a reversible visual edit. Check that the right template is loaded. Measure vertex limits, skinning, material slots and firing events. If these block the required visual quality, compare a separate renderer driven by original game state and a standalone engine prototype on the same courtyard. Estimate scripting, physics, AI and save migration before choosing a standalone port.

A replacement is ready for gameplay review only when its visual changes can be toggled or rolled back and tested against the reference. Record discrepancies explicitly.
