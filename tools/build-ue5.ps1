param(
    [string]$EngineRoot = 'E:\Epic Games\UE_5.9',
    [switch]$Verify
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$project = Join-Path $root 'engine/WillRock/WillRock.uproject'
$build = Join-Path $EngineRoot 'Engine/Build/BatchFiles/Build.bat'
$editor = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$map = Join-Path $root 'engine/WillRock/Content/Maps/ScaleTest.umap'
$script = (Join-Path $PSScriptRoot 'create_scale_test.py').Replace('\','/')
$logs = New-Item -ItemType Directory -Force (Join-Path $root 'build/ue5-logs')

function Invoke-TestEditor([string]$Options, [string]$Name, [string]$Marker) {
    $log = Join-Path $logs.FullName "$Name.log"
    $arguments = '"' + $project + '" -unattended -nosound -nosplash -nop4 -NoLiveCoding -culture=en -abslog="' + $log + '" ' + $Options
    $process = Start-Process $editor -ArgumentList $arguments -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(1200000)) {
        $process.Kill()
        throw "Editor timed out. See $log"
    }
    if ($process.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch $Marker -Quiet) -or
        (Select-String -LiteralPath $log -Pattern 'Log\w+: (Error|Fatal):' -Quiet)) {
        throw "$Name failed. See $log"
    }
    Write-Output "$Name succeeded. See $log"
}

foreach ($target in 'WillRockEditor', 'WillRock') {
    & $build $target Win64 Development "-Project=$project" -WaitMutex -NoHotReloadFromIDE
    if ($LASTEXITCODE) { throw "$target build failed ($LASTEXITCODE)" }
}
if (!(Test-Path $map)) {
    Invoke-TestEditor ('-nullrhi -ExecutePythonScript="' + $script + '"') 'Map' 'WR ScaleTest saved'
    if (!(Test-Path $map)) { throw "Missing $map" }
}
if ($Verify) {
    Invoke-TestEditor '-game -d3d12 -RenderOffscreen -BENCHMARK -BENCHMARKSECONDS=3' 'Play' 'WR test ready on ScaleTest with a possessed pawn'
}
