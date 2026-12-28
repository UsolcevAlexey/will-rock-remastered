param([string]$EngineRoot)
$ErrorActionPreference = 'Stop'
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = if (Test-Path $vswhere) {
    & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
$blender = Get-ChildItem "$env:ProgramFiles\Blender Foundation\Blender *\blender.exe" -ErrorAction SilentlyContinue | Select-Object -Last 1
$sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\Include\*\um\Windows.h" -ErrorAction SilentlyContinue | Select-Object -Last 1
if (!$EngineRoot) {
    $manifest = "$env:ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
    if (Test-Path $manifest) {
        $EngineRoot = (Get-Content $manifest -Raw | ConvertFrom-Json).InstallationList |
            Where-Object AppName -Like 'UE_5.*' | Select-Object -First 1 -ExpandProperty InstallLocation
    }
}
if (!$EngineRoot) {
    $items = "$env:ProgramData\Epic\EpicGamesLauncher\Data\Manifests\*.item"
    $EngineRoot = Get-ChildItem $items -ErrorAction SilentlyContinue |
        ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json } |
        Where-Object { $_.AppName -like 'UE_5.*' -and !$_.bIsIncompleteInstall } |
        Select-Object -First 1 -ExpandProperty InstallLocation
}
$checks = [ordered]@{
    'Blender' = $blender.FullName
    'C++ tools' = $vs
    'Windows SDK' = $sdk.FullName
    'Git LFS' = (Get-Command git-lfs.exe -ErrorAction SilentlyContinue).Source
    'UE5 editor' = if ($EngineRoot) { (Get-Item "$EngineRoot\Engine\Binaries\Win64\UnrealEditor.exe" -ErrorAction SilentlyContinue).FullName }
}
foreach ($item in $checks.GetEnumerator()) {
    if ($item.Value) { Write-Output "$($item.Key) - $($item.Value)" }
    else { Write-Warning "$($item.Key) missing" }
}
if ($checks.Values -contains $null) { exit 1 }
