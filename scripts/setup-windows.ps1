# Requires Windows PowerShell 5.1+ or PowerShell 7, Python 3.11 x64, Claude Code installed separately.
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
& $python.Source -c "import sys,struct,platform; assert sys.version_info[:2] == (3,11) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64','x86_64'), 'Python 3.11 x64 required'"
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 x64 first.' }
New-Item -ItemType Directory -Force -Path $workspacePath,$runtime | Out-Null
$lockPath = Join-Path $repo 'requirements-lock-py311.txt'
$lockId = (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash.Substring(0,16).ToLowerInvariant()
$venv = Join-Path $runtime ("venv-py311-"+$lockId)
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
    & $python.Source -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment setup failed.' }
}
$venvPython = Join-Path $venv 'Scripts\python.exe'
$ready = Join-Path $venv '.comhwal-ready.json'
if (Test-Path -LiteralPath $ready) { Remove-Item -LiteralPath $ready -Force }
$guard = Join-Path $repo 'scripts\runtime_guard.py'
& $venvPython -m pip --isolated install --only-binary=:all: --no-deps -r $lockPath
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency consistency check failed.' }
& $venvPython $guard verify
if ($LASTEXITCODE -ne 0) { throw 'Pinned runtime verification failed.' }
& $venvPython -m unittest discover -s (Join-Path $repo 'tests') -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed; setup not marked ready.' }
& $venvPython (Join-Path $repo 'plugins\comhwal-tutor\tools\office_probe.py')
if ($LASTEXITCODE -ne 0) { throw 'Environment probe failed.' }
& $venvPython $guard mark
if ($LASTEXITCODE -ne 0) { throw 'Setup readiness marker failed.' }
Write-Host 'Setup complete. Office/Claude operation is not verified by this step.'
Write-Host 'Start with scripts\student-windows.ps1 -Action Start -Workspace <same directory>.'
