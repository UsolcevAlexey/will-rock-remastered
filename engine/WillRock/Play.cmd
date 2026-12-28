@echo off
setlocal
if not defined UE_ROOT set "UE_ROOT=E:\Epic Games\UE_5.9"
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0WillRock.uproject" -game -d3d12 -windowed -ResX=1600 -ResY=900 -NoLiveCoding
