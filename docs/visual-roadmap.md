# Visual rebuild roadmap

The goal is a single-player visual rebuild that retains the original campaign, timing, controls, encounters, progression, saves and audio from the player's installation. Networking is out of scope. Use disposable copies for all game tests. Keep the installation, derived resources and captures out of Git.

Preserve the shipped visual identity throughout the campaign. Match silhouettes, palette, proportions, iconography and layout against original frames. Start with texture restoration and refine geometry only where it supports the original design. Aegis remains a technical experiment. This direction applies to earlier issue descriptions too.

| Stage | GitHub issues | Exit evidence |
| --- | --- | --- |
| First model | #11–13 | Document the original hierarchy, export an original sidearm and inspect it from three views. |
| Stock pistol restoration | #30 | Compare the repainted atlas on the unchanged weapon against the stock first-level frame. |
| Integration trial | #14–18 | Show the weapon in motion in a disposable game environment with working attachment points and rollback. |
| Front end | #19–21 | Navigate the restored single-player menu, settings and HUD with keyboard and mouse. Check Russian labels and scaling. |
| Opening courtyard | #22–24 | Compare authored materials, rebuilt geometry and lighting from the original camera. Check collision and events. |
| Character trial | #25 | Compare silhouette, pose, animation events and collision for one enemy. |
| Campaign rollout | #26 | Inventory outstanding replacements and verify every level, including transitions, saves and performance on Windows 10 and 11. |

## Engine decision

Target Unreal Engine 5 for the new single-player build. Keep the original runtime for reference captures and timing checks. See #32 for setup, #33 for the C++ project, #34 for import, #35 for movement, #36 for combat, #37 for saves and #38 for the level-one gate. The #14 and #15 studies demonstrated reversible mesh replacement. Prefer the stock mesh when it already matches the visual target.

A replacement is ready for gameplay review only when its visual changes can be toggled or rolled back and tested against the reference. Record discrepancies explicitly.
