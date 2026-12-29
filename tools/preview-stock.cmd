@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
set "view=Side"
set "texture=Restored"
set "package=Pistol"
if /I "%~1"=="Oblique" set "view=Oblique"
if /I "%~2"=="Stock" set "texture=Stock"
if /I "%~2"=="Detail" set "package=PistolDetail"
if /I "%~2"=="Before" set "package=PistolDetail"
if /I "%~2"=="Finish" set "package=PistolPBR4K"
if /I "%~2"=="Game" set "package=PistolOptimized"
if not "%package%"=="Pistol" (
  set "texture=Detail"
  if /I "%~2"=="Finish" set "texture=Finish"
  if /I "%~2"=="Game" set "texture=Game"
  if /I "%~2"=="Before" set "texture=Before"
  set "view=Profile"
  if /I "%~1"=="Oblique" set "view=Angle"
  if /I "%~1"=="Grip" set "view=Grip"
  if /I "%~1"=="Mark" if /I not "%~2"=="Before" set "view=Mark"
)
if not exist "%~dp0..\engine\WillRock\Content\Reference\%package%\%view%%texture%.umap" (
  echo Import the local pistol first. See docs\weapon-integration.md
  exit /b 1
)
set "streaming=-NoTextureStreaming"
if "%texture%"=="Game" set "streaming="
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\engine\WillRock\WillRock.uproject" /Game/Reference/%package%/%view%%texture% -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding %streaming% -ExecCmds="r.EyeAdaptationQuality 0,r.BloomQuality 0"
