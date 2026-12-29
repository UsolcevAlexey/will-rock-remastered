@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
if not exist "%~dp0..\engine\WillRock\Content\Maps\Range55.umap" (
  echo Generate the local map first. See docs/range.md
  exit /b 1
)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\engine\WillRock\WillRock.uproject" /Game/Maps/Range55?game=/Script/WillRock.WRRangeMode -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding -ExecCmds="r.MotionBlurQuality 0"
