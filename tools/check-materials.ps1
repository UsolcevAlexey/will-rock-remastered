param([string]$EngineRoot = 'E:/Epic Games/UE_5.9')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$dir = New-Item -ItemType Directory -Force (Join-Path $root 'build/residency65')
$editor = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = Join-Path $root 'engine/WillRock/WillRock.uproject'
$shots = Join-Path $root 'engine/WillRock/Saved/Screenshots/WindowsEditor'
$map = '/Game/Material63/OutdoorArt?game=/Script/WillRock.WRRangeMode'
foreach ($mode in 'Full','Stream') {
    $log = Join-Path $dir.FullName "$mode.log"
    $options = 'r.MotionBlurQuality 0,r.Shadow.Virtual.Enable 1,'
    $extra = ''
    if ($mode -eq 'Full') {
        $options += 'r.Streaming.FullyLoadUsedTextures 1'
        $extra = '-WRReference'
    } else {
        $options += 'r.Streaming.FullyLoadUsedTextures 0,r.Streaming.Boost 1.5,r.Streaming.FramesForFullUpdate 1,r.Streaming.MaxTempMemoryAllowed 128'
    }
    $start = Get-Date
    $argsUE = '"' + $project + '" ' + $map + ' -game -WROutdoorReplay -WRTextureCheck -d3d12 -RenderOffscreen -ResX=1920 -ResY=1080 -windowed -BENCHMARK -FPS=30 -BENCHMARKSECONDS=11 -NoLiveCoding -unattended -nosound -nosplash -nop4 -culture=en -abslog="' + $log + '" -ExecCmds="' + $options + '" ' + $extra
    $process = Start-Process $editor -WindowStyle Hidden -ArgumentList $argsUE -PassThru
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) { throw "$mode failed, inspect $log" }
    $lines = Select-String 'WR texture frame=' $log
    if ($lines.Count -ne 6) { throw "Incomplete $mode capture" }
    foreach ($frame in 0,42,82,120,155,239) {
        $image = Get-Item (Join-Path $shots ('Texture{0}{1:D4}.png' -f $mode,$frame))
        if ($image.LastWriteTime -lt $start) { throw "Stale capture $image" }
    }
    $lines | ForEach-Object Line
}
