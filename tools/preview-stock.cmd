@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
set "view=Side"
set "texture=Restored"
if /I "%~1"=="Oblique" set "view=Oblique"
if /I "%~2"=="Stock" set "texture=Stock"
if not exist "%~dp0..\engine\WillRock\Content\Reference\Pistol\%view%%texture%.umap" (
  echo Import the local pistol first. See docs\weapon-integration.md
  exit /b 1
)
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\engine\WillRock\WillRock.uproject" /Game/Reference/Pistol/%view%%texture% -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding -NoTextureStreaming -ExecCmds="r.EyeAdaptationQuality 0,r.BloomQuality 0"
