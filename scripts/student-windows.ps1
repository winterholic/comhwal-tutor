[CmdletBinding()]
param(
    [string]$Workspace = (Join-Path $HOME 'comhwal-learning'),
    [ValidateSet('Check','Setup','Start')][string]$Action = 'Check',
    [string]$Wheelhouse,
    [string]$ManifestSha256
)
$ErrorActionPreference = 'Stop'
if ($Action -ne 'Setup' -and ($Wheelhouse -or $ManifestSha256)) { throw 'Wheelhouse options are for Setup only.' }
if ($env:OS -ne 'Windows_NT') { throw 'Windows only.' }
$Workspace = [IO.Path]::GetFullPath($Workspace)
if ($Workspace -eq [IO.Path]::GetPathRoot($Workspace) -or $Workspace -eq $HOME) {
    throw 'Choose a dedicated learning folder.'
}
$runtime = Join-Path $env:LOCALAPPDATA 'comhwal-tutor\runtime'
$repo = Split-Path -Parent $PSScriptRoot
$lockPath = Join-Path $repo 'requirements-lock-py311.txt'
$lockId = (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash.Substring(0,16).ToLowerInvariant()
$venv = Join-Path $runtime ("venv-py311-"+$lockId)
$python = Join-Path $venv 'Scripts\python.exe'
$claude = Get-Command claude -ErrorAction SilentlyContinue
$systemPython = Get-Command python -CommandType Application -ErrorAction SilentlyContinue
if ($Action -eq 'Check') {
    $report = [ordered]@{
        workspace = $Workspace
        workspace_exists = (Test-Path -LiteralPath $Workspace -PathType Container)
        python_found = ($null -ne $systemPython)
        claude_found = ($null -ne $claude)
        runtime_found = (Test-Path -LiteralPath $python -PathType Leaf)
        setup_verified = $false
        native_office_verified = $false
    }
    if ($report.runtime_found) {
        $null = & $python (Join-Path $repo 'scripts\runtime_guard.py') check 2>$null
        $report.setup_verified = ($LASTEXITCODE -eq 0)
        $probe = & $python (Join-Path $repo 'plugins\comhwal-tutor\tools\office_probe.py')
        if ($LASTEXITCODE -eq 0) { $report.office_hints = ($probe | ConvertFrom-Json) }
    }
    $report | ConvertTo-Json
    return
}
if ($Action -eq 'Setup') {
    & (Join-Path $PSScriptRoot 'setup-windows.ps1') -Workspace $Workspace -Wheelhouse $Wheelhouse -ManifestSha256 $ManifestSha256
    return
}
if ($null -eq $claude) { throw 'Claude Code is not installed. Install and sign in first.' }
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Run this script with -Action Setup first.' }
& (Join-Path $PSScriptRoot 'start-windows.ps1') -Workspace $Workspace
