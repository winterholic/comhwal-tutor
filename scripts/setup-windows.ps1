# Requires Windows PowerShell 5.1+ or PowerShell 7, Python 3.11+, Claude Code installed separately.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Workspace)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspacePath = [IO.Path]::GetFullPath($Workspace)
if ($workspacePath -eq [IO.Path]::GetPathRoot($workspacePath) -or $workspacePath -eq $HOME) {
    throw 'Choose a dedicated learner directory, not your home or drive root.'
}
$runtime = Join-Path $env:LOCALAPPDATA 'comhwal-tutor\runtime'
$python = Get-Command python -CommandType Application -ErrorAction Stop
& $python.Source -c "import sys; assert sys.version_info >= (3,11), 'Python 3.11+ required'"
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 or later first.' }
New-Item -ItemType Directory -Force -Path $workspacePath,$runtime | Out-Null
$venv = Join-Path $runtime 'venv'
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
    & $python.Source -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment setup failed.' }
}
$venvPython = Join-Path $venv 'Scripts\python.exe'
& $venvPython -m pip install -r (Join-Path $repo 'requirements.txt') -r (Join-Path $repo 'requirements-mcp.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency consistency check failed.' }
& $venvPython -m unittest discover -s (Join-Path $repo 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed; setup not marked ready.' }
& $venvPython (Join-Path $repo 'plugins\comhwal-tutor\tools\office_probe.py')
if ($LASTEXITCODE -ne 0) { throw 'Environment probe failed.' }
Write-Host 'Setup complete. Office/Claude operation is not verified by this step.'
Write-Host 'Start with scripts\student-windows.ps1 -Action Start -Workspace <same directory>.'
