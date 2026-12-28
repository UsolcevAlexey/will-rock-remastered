# First campaign scene on Windows 11

Use an isolated copy with disposable saves. Run WillRock.exe from its bin directory. The supplied installation includes the 1.2 readme. The test machine used an RTX 5060 with driver 617.42. All 2,609 original files matched their initial SHA-256 values.

## Recommended test setup

1. Keep the original unchanged. In a copy, set aside the supplied DDraw.dll and D3DIM700.dll. Use the x86 DDraw.dll and D3DImm.dll from [dgVoodoo2 2.87.8](https://github.com/dege-diosg/dgVoodoo2/releases) in bin with its dgVoodoo.conf.
2. Set OutputAPI to d3d11_fl11_0, FullScreenMode to false, AppControlledScreenMode to false, dgVoodooWatermark to false and DirectX Resolution to h:1920, v:1080. The game requests fullscreen while the wrapper controls presentation.
3. In willrock.ini set VIDEO_SizeX=1920, VIDEO_SizeY=1080, VIDEO_FullScr=Yes, VIDEO_Show=No and ShowFPS_PPF=Yes. Select the local TnL HAL if prompted and recheck dimensions after the first launch. A driver change can reset resolution.
4. The opening video appeared with a white rectangle in the upper left and did not reliably transition to the menu. For repeatable level tests rename movies to movies.disabled in the copy only. Restore its name for video tests. Start a new single-player campaign and skip the opening comic with Escape.
5. Check the temple from spawn. Save with F6 while holding the pistol, switch to the shovel with 1 and reload with F9. The quicksave file was written and the pistol returned after reload. Menu navigation and weapon switching worked. Movement and combat need longer testing.

## Results for #1 and #3

The system DirectDraw windowed reference at 1024×768 showed the two columns and central temple. At 1920×1080 more rock was visible on both sides with similar vertical framing. HUD elements stayed inset in a central region and the menu had side bars. This is a visual comparison, without a numerical FOV measurement. A desktop pointer was visible in captures.

dgVoodoo2 retained 1920×1080 on restart and rendered the first outdoor scene. A game-controlled window had previously produced a 634×451 swap chain and black captures. The explicit presentation settings above resolved this in the test. The ReShade log and captured game window independently showed 1920×1080.

| Stationary view at spawn | Game FPS counter | Approximate ms per frame |
| --- | ---: | ---: |
| dgVoodoo2, pistol | 209.58 and 212.94 | 4.77 and 4.70 |
| dgVoodoo2 with depth probe, pistol | 202.80 | 4.93 |

Intervals are 1000 divided by the displayed FPS. ReShade separately reported 200 FPS and 5.00 ms. These are spot readings, insufficient to estimate sustained overhead or frame pacing. PresentMon 2.6.1 could not start its trace due to access restrictions.

## Optional depth test

In a further copy, standard [ReShade 6.9.1](https://reshade.me/) as either dxgi.dll or d3d11.dll was skipped in favor of system modules. The working test used [DxWrapper 1.6.8300.25](https://github.com/elishacloud/dxwrapper/releases) with its dinput.dll stub, dxwrapper.dll and matching default INI with LoadCustomDllPath = ReShade32.dll. Keep Dd7to9 disabled. Keep dgVoodoo2 as the only local DirectDraw provider.

Place the standard x86 ReShade library and [Probe.fx](../shaders/Probe.fx) in bin. Select that folder as the effect search path and enable Probe. The left side shows color, the right side encodes raw depth with false colors and the top strip encodes frame duration. Disable Probe for play.

The shader compiled and resolved the terrain, temple, pillars and weapon. HUD rectangles and the reticle also write depth. Mask them before applying depth-based effects. Keep the probe optional.

## RTX Remix decision for #2

Separate copies used DxWrapper 1.10.8800.25 with SingleProcAffinity=1, windowed mode and startup movies disabled. With Dd7to9=1 the log reported 0xC0000005 in dxwrapper.dll reading address 0x28 both alone and with [RTX Remix x86 1.6.1](https://github.com/NVIDIAGameWorks/rtx-remix/releases). The bridge32 log reached shared memory initialization. Neither run showed a playable scene. With Dd7to9=0 and no Remix the same wrapper created the game window without that error.

The failure reproduces before a usable translated frame independently of Remix. The exact internal cause is unknown. This rules out the tested route for this baseline. Other translation paths remain untested.

Windows 10, full campaign stability and performance under load remain unverified. Discard experimental copies to revert.
