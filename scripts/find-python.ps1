# Resolve one supported executable, not the array of Get-Command matches.
function Find-ComhwalPython {
    $candidates = @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue)
    foreach ($candidate in $candidates) {
        # Microsoft Store aliases can open a GUI rather than run Python.
        if ($candidate.Source -match '[\\/]WindowsApps[\\/]') { continue }
        try {
            $null = & $candidate.Source -c "import sys,struct,platform; sys.exit(0 if sys.version_info[:2] == (3,11) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64','x86_64') else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) { return [string]$candidate.Source }
        } catch {
            continue
        }
    }
    return $null
}
