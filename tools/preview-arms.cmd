@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
if not exist "%~dp0..\engine\WillRock\Content\Reference\FP51\View_IDLE.umap" (
  echo Import the local first-person rig first. See docs\weapon-integration.md
  exit /b 1
)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\engine\WillRock\WillRock.uproject" /Game/Reference/FP51/View_IDLE -WRHands -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding -nosound -ExecCmds="r.EyeAdaptationQuality 0,r.BloomQuality 0,r.MotionBlurQuality 0"
