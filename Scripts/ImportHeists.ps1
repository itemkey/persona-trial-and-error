param([string]$PersonaEngineRoot,[string]$Blender='D:\save_artapps\Blender\blender.exe',[switch]$AssetsOnly)
. "$PSScriptRoot\Common.ps1"
$heistLogs=Join-Path $PersonaProjectRoot '.work\HeistsImport'
New-Item -ItemType Directory -Path $heistLogs -Force | Out-Null
& "$PSScriptRoot\Build.ps1" -PersonaEngineRoot $PersonaEngineRoot -MaxParallelActions 1 -NoUBA
if(-not $AssetsOnly){
    & $Blender --background --disable-autoexec $PersonaBlenderProject --python-exit-code 1 --python "$PSScriptRoot\organize_blender_hierarchy.py" -- --check *> "$heistLogs\hierarchy.log"
    if($LASTEXITCODE -ne 0){throw 'Master hierarchy check failed.'}
    & $Blender --background --disable-autoexec $PersonaBlenderProject --python-exit-code 1 --python "$PSScriptRoot\export_heists.py" *> "$heistLogs\export.log"
    if($LASTEXITCODE -ne 0){throw 'Master heists export failed.'}
}
& (Join-Path $PersonaEngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe') $PersonaProjectFile "-ExecutePythonScript=$PSScriptRoot\import_heists.py" '-ini:Editor:[TextureImporter]:LoadHdrAsLongLatCubemap=1' -unattended -nop4 -nosplash -nullrhi -nosound -ddc=NoZenLocalFallback -CustomConfig=Local -nosteam "-abslog=$heistLogs\import.log"
if($LASTEXITCODE -ne 0 -or -not(Select-String -LiteralPath "$heistLogs\import.log" -SimpleMatch 'PERSONA_HEIST_IMPORT_OK' -Quiet)){throw "Heists import failed. See $heistLogs"}
Write-Output "Heist resources imported from the saved master. Logs: $heistLogs"
