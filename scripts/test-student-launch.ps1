# CI-only launcher contract test; no real Claude or Office launch.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Workspace)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $env:GITHUB_ACTIONS -ne 'true') { throw 'CI Windows only.' }
$repo = Split-Path -Parent $PSScriptRoot
$workspacePath = [IO.Path]::GetFullPath($Workspace)
$runtime = Join-Path $env:LOCALAPPDATA 'comhwal-tutor\runtime'
if ([IO.Path]::GetFullPath($env:LOCALAPPDATA) -ne [IO.Path]::GetFullPath((Join-Path $env:RUNNER_TEMP 'isolated-student-runtime'))) { throw 'Isolated runtime required.' }
$lockId = (Get-FileHash -LiteralPath (Join-Path $repo 'requirements-lock-py311.txt') -Algorithm SHA256).Hash.Substring(0,16).ToLowerInvariant()
$venv = Join-Path $runtime ("venv-py311-"+$lockId)
$python = Join-Path $venv 'Scripts\python.exe'
$marker = Join-Path $venv '.comhwal-ready.json'
$tutor = Join-Path $repo 'plugins\comhwal-tutor\tools\tutor.py'
$state = Join-Path $workspacePath '.tutor\state.json'
if (Test-Path -LiteralPath $state) { throw 'Fresh synthetic workspace required.' }
$null = & $python $tutor --workspace $workspacePath init --grade 2 --phase both --exam-date 2027-12-31
if ($LASTEXITCODE -ne 0) { throw 'Synthetic initialization failed.' }
$null = & $python $tutor --workspace $workspacePath quiz --topic computer.general
if ($LASTEXITCODE -ne 0) { throw 'Synthetic pending task failed.' }
$before = (Get-FileHash -LiteralPath $state -Algorithm SHA256).Hash
$originalLocation = (Get-Location).Path
if (Test-Path Function:\claude) { throw 'Unexpected existing Claude function.' }
$global:ComhwalLaunchContract = @{
    calls=0; exitCode=0; configPath=$null; workspace=$workspacePath; python=$python
    plugin=(Join-Path $repo 'plugins\comhwal-tutor')
}
function global:claude {
    $capture = $global:ComhwalLaunchContract
    $capture.calls++
    if ($args.Count -ne 4 -or $args[0] -ne '--plugin-dir' -or $args[1] -ne $capture.plugin -or $args[2] -ne '--mcp-config') { throw 'Wrong launch arguments.' }
    if ((Get-Location).Path -ne $capture.workspace) { throw 'Wrong working directory.' }
    $capture.configPath = [string]$args[3]
    $config = Get-Content -LiteralPath $capture.configPath -Raw | ConvertFrom-Json
    $server = $config.mcpServers.'comhwal-tutor-local'
    if ($server.command -ne $capture.python -or $server.args.Count -ne 3 -or
        $server.args[0] -ne (Join-Path $capture.plugin 'tools\mcp_server.py') -or
        $server.args[1] -ne '--workspace' -or $server.args[2] -ne $capture.workspace) { throw 'Wrong MCP configuration.' }
    $global:LASTEXITCODE = $capture.exitCode
}
try {
    $capture = $global:ComhwalLaunchContract
    if ((Get-Command claude -ErrorAction Stop).CommandType -ne 'Function') { throw 'Claude stub not selected.' }
    & (Join-Path $PSScriptRoot 'student-windows.ps1') -Action Start -Workspace $workspacePath
    if ($capture.calls -ne 1 -or (Test-Path -LiteralPath $capture.configPath)) { throw 'Successful launch cleanup failed.' }
    $capture.exitCode = 19
    $failed = $false
    try { & (Join-Path $PSScriptRoot 'student-windows.ps1') -Action Start -Workspace $workspacePath }
    catch { if ($_.Exception.Message -notlike '*Claude launch failed*') { throw }; $failed = $true }
    if (-not $failed -or $capture.calls -ne 2 -or (Test-Path -LiteralPath $capture.configPath)) { throw 'Failed launch cleanup failed.' }
    $saved = $marker+'.ci-saved'
    Move-Item -LiteralPath $marker -Destination $saved
    try {
        $failed = $false
        try { & (Join-Path $PSScriptRoot 'student-windows.ps1') -Action Start -Workspace $workspacePath }
        catch { if ($_.Exception.Message -notlike '*Run Setup again*') { throw }; $failed = $true }
        if (-not $failed -or $capture.calls -ne 2) { throw 'Missing readiness marker failed open.' }
    } finally { Move-Item -LiteralPath $saved -Destination $marker }
    if ((Get-Location).Path -ne $originalLocation) { throw 'Working directory not restored.' }
    if ((Get-FileHash -LiteralPath $state -Algorithm SHA256).Hash -ne $before) { throw 'Launcher changed learner state.' }
    $global:LASTEXITCODE = 0
    Write-Host 'Synthetic launch contract passed. No actual Claude or Office launch.'
} finally {
    Remove-Item Function:\claude -ErrorAction SilentlyContinue
    Remove-Variable ComhwalLaunchContract -Scope Global -ErrorAction SilentlyContinue
}
