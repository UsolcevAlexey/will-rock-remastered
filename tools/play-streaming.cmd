@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
if not exist "%~dp0..\engine\WillRock\Content\Material63\OutdoorArt.umap" (
  echo Generate the local map first. See docs/outdoor-materials.md
  exit /b 1
)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\engine\WillRock\WillRock.uproject" /Game/Material63/OutdoorArt?game=/Script/WillRock.WRRangeMode -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding -ExecCmds="r.MotionBlurQuality 0,r.Shadow.Virtual.Enable 1,r.Streaming.FullyLoadUsedTextures 0,r.Streaming.Boost 1.5,r.Streaming.FramesForFullUpdate 1,r.Streaming.MaxTempMemoryAllowed 128"
