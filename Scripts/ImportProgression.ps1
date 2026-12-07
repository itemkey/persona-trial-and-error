param([string]$PersonaEngineRoot,[string]$Blender='D:\save_artapps\Blender\blender.exe',[switch]$MapsOnly,[switch]$HubOnly,[switch]$TerminalOnly,[switch]$PlacementOnly)
. "$PSScriptRoot\Common.ps1"
$logs=Join-Path $PersonaProjectRoot '.work\ProgressionImport'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
& "$PSScriptRoot\Build.ps1" -PersonaEngineRoot $PersonaEngineRoot
if(-not $MapsOnly) {
    & $Blender --background --disable-autoexec $PersonaBlenderProject --python-exit-code 1 --python "$PSScriptRoot\organize_blender_hierarchy.py" -- --check *> "$logs\source-check.log"
    if($LASTEXITCODE -ne 0){throw 'Master hierarchy check failed.'}
    $exportArgs=@('--background','--disable-autoexec',$PersonaBlenderProject,'--python-exit-code','1','--python',"$PSScriptRoot\export_progression.py")
    if($HubOnly -or $TerminalOnly -or $PlacementOnly){$exportArgs+=@('--','--hub-only')}
    & $Blender @exportArgs *> "$logs\export.log"
    if($LASTEXITCODE -ne 0){throw 'Progression export failed.'}
}
$args=@($PersonaProjectFile,"-ExecutePythonScript=$PSScriptRoot\import_progression.py",'-unattended','-nop4','-nosplash','-nullrhi','-nosound','-ddc=NoZenLocalFallback','-CustomConfig=Local','-nosteam',"-abslog=$logs\import.log")
if($MapsOnly){$args+='-ProgressionMapsOnly'}
if($HubOnly){$args+='-ProgressionHubOnly'}
if($TerminalOnly){$args+='-ProgressionTerminalOnly'}
if($PlacementOnly){$args+='-ProgressionHubPlacementOnly'}
& (Join-Path $PersonaEngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe') @args
if($LASTEXITCODE -ne 0 -or -not(Select-String -LiteralPath "$logs\import.log" -SimpleMatch 'PERSONA_PROGRESSION_IMPORT_OK' -Quiet)){throw "Progression import failed. See $logs"}
Write-Output "Current HUB, Construction, Casino and workbench kit imported. Logs: $logs"
