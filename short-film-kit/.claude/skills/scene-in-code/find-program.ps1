# Finds Blender on Windows and prints how to call it. NOT TESTED (we have no Windows computer).
param([string]$Given)
$places = @($Given, $env:BLENDER, (Get-Command blender -ErrorAction SilentlyContinue).Source)
$places += Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
$places += "${env:ProgramFiles(x86)}\Steam\steamapps\common\Blender\blender.exe"
foreach ($p in $places) {
    if ($p -and (Test-Path $p -PathType Leaf)) {
        $v = (& $p --version | Select-String '^Blender [0-9]' | Select-Object -First 1)
        if ($v) { Write-Output "FOUND: `"$p`""; Write-Output "VERSION: $($v.Line.Split(' ')[1])"; exit 0 }
    }
}
Write-Output 'NOT FOUND: I could not find Blender: please tell me where it is, for example C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
exit 1
