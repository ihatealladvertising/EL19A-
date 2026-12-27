param(
    [string]$JdkBin = 'C:\Users\Vivian\AppData\Local\Temp\opencode\jdk21\Java\jdk-21.0.12\bin',
    [string]$RomRaider = 'C:\Users\Vivian\Downloads\RomRaider1.1.0-experimental-amd64-windows\RomRaider',
    [string]$TargetRom = 'C:\Users\Vivian\wo90351_mainport\VERSA f501.bin'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$cp = "$RomRaider\RomRaider.jar;$RomRaider\lib\common\jna.jar"
$sources = Get-ChildItem -Path "$root\src" -Recurse -File -Filter '*.java' | ForEach-Object { $_.FullName }
$test = Join-Path $root 'tests\f501flash\F501ModuleTests.java'
& "$JdkBin\javac.exe" -encoding UTF-8 -cp $cp -d "$root\out\classes" ($sources + @($test))
if ($LASTEXITCODE -ne 0) { throw "javac failed with $LASTEXITCODE" }
& "$JdkBin\java.exe" -cp "$root\out\classes;$cp" f501flash.F501ModuleTests $TargetRom | Tee-Object -FilePath "$root\out\test_results.txt"
if ($LASTEXITCODE -ne 0) { throw "offline tests failed with $LASTEXITCODE" }
