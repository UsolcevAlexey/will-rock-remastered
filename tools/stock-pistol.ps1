param(
    [Parameter(Mandatory)][string]$Artwork,
    [Parameter(Mandatory)][string]$Template,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$source = [Drawing.Bitmap]::new((Resolve-Path -LiteralPath $Artwork).Path)
$temp = [IO.Path]::GetTempFileName()
try {
    if ($source.Width -ne $source.Height) { throw 'Expected square UV artwork' }
    $bitmap = [Drawing.Bitmap]::new(1024, 1024)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $graphics.DrawImage($source, 0, 0, 1024, 1024)
        $bitmap.Save($temp, [Drawing.Imaging.ImageFormat]::Bmp)
        node "$PSScriptRoot/stock-pistol.mjs" $Template $temp $Output
        if ($LASTEXITCODE) { throw 'Texture conversion failed' }
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
} finally {
    $source.Dispose()
    Remove-Item -LiteralPath $temp
}
