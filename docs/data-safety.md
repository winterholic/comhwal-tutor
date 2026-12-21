# Local data safety and recovery
All normal Tutor CLI/MCP operations use an OS advisory lock at .tutor/workspace.lock. It serializes operations, not an entire lesson or session. Conflicting operations fail with a retryable busy message. Never delete the lock file while a process may be running. This is intended for one local filesystem, not cloud-sync/network shares or external editors. The existing atomic JSON replacement remains in use. No security boundary against a user editing private state directly.
## Explicit state snapshots (CLI only)
With no pending activity, from a terminal run:
```
python plugins/comhwal-tutor/tools/tutor.py --workspace <folder> backup-state
python plugins/comhwal-tutor/tools/tutor.py --workspace <folder> list-backups
python plugins/comhwal-tutor/tools/tutor.py --workspace <folder> restore-state --id <snapshot-id> --confirm
```
A snapshot includes profile, completed attempts, review progress and histories; it excludes the actual practice files. Pending activities cannot be snapshotted. Restore rejects a valid current state with a pending task or a different profile, validates snapshot schema/checksum and preserves the exact prior state bytes in .tutor/recovery before replacing state. If current JSON is corrupt, recovery still preserves it. No automatic rollback, no remote upload and no MCP restore tool. Snapshot checksums are not signatures. For complete backup, close Claude and Office, copy the entire dedicated workspace to private storage, and verify the copy; never commit it to a repository. The backup folder shares the same disk, so it is not protection against disk loss. Avoid editing the state JSON manually.

Snapshots now validate dated attempts, strict booleans/nonnegative integer hints, review state and guide checkpoint indices before writing or restoring. A matching checksum alone is insufficient. Legacy completed guides without checklist metadata remain accepted if no checkpoint indices are present. This is bounded shape validation, not authentication or exhaustive semantic validation; the same workspace is still required to resume guide artifacts. All explicit confirmations and recovery copies remain mandatory.
