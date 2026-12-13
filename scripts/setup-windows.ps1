# Requires Windows PowerShell 5.1+ or PowerShell 7, Python 3.11 x64, Claude Code installed separately.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Wheelhouse,
    [string]$ManifestSha256)
if ([bool]$Wheelhouse -ne [bool]$ManifestSha256) {
    throw 'Provide both Wheelhouse and ManifestSha256 for offline setup.'
}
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
if ($Wheelhouse) {
    $Wheelhouse = [IO.Path]::GetFullPath($Wheelhouse)
    & $python.Source (Join-Path $repo 'scripts\wheelhouse.py') verify --directory $Wheelhouse --manifest-sha256 $ManifestSha256
    if ($LASTEXITCODE -ne 0) { throw 'Wheelhouse verification failed.' }
}
New-Item -ItemType Directory -Force -Path $workspacePath,$runtime | Out-Null
$lockPath = Join-Path $repo 'requirements-lock-py311.txt'
$lockId = (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash.Substring(0,16).ToLowerInvariant()
$venvName = "venv-py311-"+$lockId
$venv = Join-Path $runtime $venvName
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
    & $python.Source -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment setup failed.' }
}
$venvPython = Join-Path $venv 'Scripts\python.exe'
$ready = Join-Path $venv '.comhwal-ready.json'
if (Test-Path -LiteralPath $ready) { Remove-Item -LiteralPath $ready -Force }
$guard = Join-Path $repo 'scripts\runtime_guard.py'
if ($Wheelhouse) {
    # Reinstall the runtime packages from the verified local artifacts, including
    # when an earlier online setup exists. pip independently checks wheel hashes.
    & $venvPython -m pip --isolated install --no-index --find-links $Wheelhouse --require-hashes --only-binary=:all: --no-deps --force-reinstall -r (Join-Path $Wheelhouse 'requirements-hashed.txt')
} else {
    & $venvPython -m pip --isolated install --only-binary=:all: --no-deps -r $lockPath
}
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
