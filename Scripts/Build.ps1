param([string]$PersonaEngineRoot, [ValidateSet('Editor','Game')][string]$Target='Editor', [ValidateRange(1,32)][int]$MaxParallelActions=4, [switch]$NoUBA)
. "$PSScriptRoot\Common.ps1"
Assert-PersonaContent
$targetName = if ($Target -eq 'Editor') { 'PersonaTrialEditor' } else { 'PersonaTrial' }
$buildArguments=@($targetName,'Win64','Development',"-Project=$PersonaProjectFile",'-WaitMutex','-NoHotReloadFromIDE',"-MaxParallelActions=$MaxParallelActions")
if($NoUBA){$buildArguments+='-NoUBA'}
& (Join-Path $PersonaEngineRoot 'Engine\Build\BatchFiles\Build.bat') @buildArguments
if ($LASTEXITCODE -ne 0) { throw "Build failed ($LASTEXITCODE). See the UnrealBuildTool error above. Source builds require Visual Studio C++ Build Tools and a supported Windows SDK; setup instructions are in Docs/START_HERE.md." }
