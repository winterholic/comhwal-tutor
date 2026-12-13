[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Workspace)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspacePath = [IO.Path]::GetFullPath($Workspace)
if (-not (Test-Path -LiteralPath $workspacePath -PathType Container)) { throw 'Run setup first.' }
if ($workspacePath -eq [IO.Path]::GetPathRoot($workspacePath) -or $workspacePath -eq $HOME) { throw 'Choose a dedicated directory.' }
$runtime = Join-Path $env:LOCALAPPDATA 'comhwal-tutor\runtime'
$lockPath = Join-Path $repo 'requirements-lock-py311.txt'
$lockId = (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash.Substring(0,16).ToLowerInvariant()
$venv = Join-Path $runtime ("venv-py311-"+$lockId)
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run setup first.' }
& $python (Join-Path $repo 'scripts\runtime_guard.py') check
if ($LASTEXITCODE -ne 0) { throw 'Run Setup again before starting Claude.' }
$claude = Get-Command claude -ErrorAction Stop
$plugin = Join-Path $repo 'plugins\comhwal-tutor'
$server = Join-Path $plugin 'tools\mcp_server.py'
$config = @{mcpServers=@{'comhwal-tutor-local'=@{command=$python;args=@($server,'--workspace',$workspacePath)}}}
$file = Join-Path $runtime ("mcp-"+[Guid]::NewGuid().ToString("N")+".json")
try {
    [IO.File]::WriteAllText($file,($config|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
    Push-Location -LiteralPath $workspacePath
    try {
        & $claude --plugin-dir $plugin --mcp-config $file
        if ($LASTEXITCODE -ne 0) { throw 'Claude launch failed; check installation/login.' }
    } finally { Pop-Location }
} finally { Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue }
