# Windows development setup
Development launcher, not a one-click public installer. Requires Python 3.11 x64, installed and signed-in Claude Code, Microsoft Office for native practice. No administrator, execution-policy changes, automatic Office downloads, global MCP registration or background service.
From trusted local checkout, review scripts, choose a dedicated directory, then run in PowerShell:
```powershell
.\scripts\setup-windows.ps1 -Workspace "$HOME\comhwal-learning"
.\scripts\start-windows.ps1 -Workspace "$HOME\comhwal-learning"
```
Setup downloads the observed transitive version lock into a lock-specific local venv (online path is version-pinned, not independently hash-approved; offline Setup verifies an explicitly supplied manifest digest), runs tests and reads environment hints; no model calls. Launcher creates temporary explicit MCP configuration with absolute interpreter, server, workspace paths, starts Claude Code from workspace and removes config on exit. Enter /comhwal-tutor:start in Claude. Don't use multiple CLI/MCP sessions against one workspace. Normal Claude permission prompts remain enabled. Workspace is independent of plugin updates; back it up locally.
Local MCP uses official Python SDK v2 (https://py.sdk.modelcontextprotocol.io/v2/). Plugin loader/CLI options: https://code.claude.com/docs/en/plugins/manifest-reference and https://code.claude.com/docs/en/cli-reference. No native Excel/Access/Computer Use tools configured automatically; upstream package provenance and Windows native testing still pending. MCP serves stdio only and exposes typed, fixed learner operations, not arbitrary paths/shell. The OS account and separate Claude tools are not sandboxed by this adapter. Do not grant blanket permissions.
Validation gates: actual setup/launch in Korean Windows, MCP list/call round trip, plugin validation, Office version/license, native Excel and Access sample inspection, permission UX. Portable test registration alone is not an end-to-end test.

For developer-only synthetic native Office validation, see [native Office gate](native-office-gate.md). It is not invoked automatically by setup or Claude.

See [local data safety](data-safety.md) for state snapshots and full workspace backup. Operations are locked; still avoid simultaneous lessons in one workspace.

For the simplified student entry point see [student-start.md](student-start.md). Check is read-only, Setup does not invoke Claude, Start is explicit.

See [dependency lock](dependency-lock.md). Start requires a current successful Setup marker and exact dependency versions.

Optional hash-checked offline Setup: see [offline installation](offline-install.md). CI exercises Setup and Check, plus a stubbed launcher contract (arguments, working directory, MCP config cleanup, missing readiness marker, state preservation). No real Claude or Office is launched.

Before the first real-machine trial, use [Windows acceptance checklist](windows-acceptance.md). The CI preflight inventory summarizes static coverage and instruction sizes, not actual model/native execution.
