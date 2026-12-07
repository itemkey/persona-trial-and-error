param([string]$PersonaEngineRoot, [string]$Blender='D:\save_artapps\Blender\blender.exe', [switch]$Reimport)
. "$PSScriptRoot\Common.ps1"
& $Blender --background --disable-autoexec $PersonaBlenderProject --python "$PSScriptRoot\export_persona.py"
if ($LASTEXITCODE -ne 0) { throw 'Blender export failed.' }
# The mannequin packages are tracked. Recopying the engine template would overwrite authored assets.
foreach ($scriptName in @('import_persona.py','build_scene.py','prepare_materials.py','configure_gameplay.py','tune_lighting.py','validate_assets.py')) {
    $extra = if ($Reimport) { '-PersonaReimport' } else { '-PersonaInitialImport' }
    & (Join-Path $PersonaEngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe') $PersonaProjectFile -run=pythonscript "-script=$PSScriptRoot\$scriptName" -unattended -nop4 -nosplash -nullrhi -CustomConfig=Local -nosteam $extra
    if ($LASTEXITCODE -ne 0) { throw "Asset generation failed: $scriptName" }
}
