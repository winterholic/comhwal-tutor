# Upstream review — 2026-12-13 KST
Review level: repository metadata + selected actual source/document at pinned SHA; not full security audit or runtime test. All six repository metadata report MIT; transitive licenses and distributed binary terms still require review.
| Candidate | Reviewed revision | Evidence | Decision |
|---|---|---|---|
| [Tutor MCP](https://github.com/ArnaudGuiovanna/tutor-mcp/tree/549110b535615997ce98dedf7c58e8ba82f082cf) | 549110b | README: BKT/FSRS, prerequisites, persistent evidence, alpha, institution client | Reference architecture; defer adding a duplicate state engine until learner evidence requires it |
| [BloomTutor](https://github.com/Li-Evan/BloomTutor/blob/f4b6601fa4e379cdce11ecdcb1ff35d396476d6e/skills/bloom-tutor/SKILL.md) | f4b6601 | Actual skill is Chinese/document-centric, feedback-based progression | Reference adaptive feedback only; Korean dialog and objective practice need our own flow |
| [tutor-mode-cc](https://github.com/TaeBbong/tutor-mode-cc/blob/1b7343831e0eeb1048eef37bd890218337e7ea24/skills/tutor-next/SKILL.md) | 1b73438 | Concept → one small task → hints → checkpoint; expects slash commands | Reference checkpoint design; student should not manage commands |
| [Excel MCP](https://github.com/sbroenne/mcp-server-excel/blob/f5914b6244cd04020be3b3df876209361c4668e4/.github/plugins/excel-mcp/README.md) | f5914b6 | Native desktop Excel; Windows, Node 18+, upstream Claude plugin; external formatting opt-ins | First integration candidate. Pin executable/package after version audit; avoid duplicate COM implementation where safe |
| [MCP-Access](https://github.com/unmateria/MCP-Access/blob/c042655fd063db481eb543780430aca5fe847099/mcp_access/tools.py) | c042655 | Actual schemas include db_path, object list, table info, SQL execution, destructive flag, VBA writes | Second candidate; expose narrow read-only inspection adapter, not unrestricted SQL/VBA |
| [Windows-MCP](https://github.com/CursorTouch/Windows-MCP/blob/e297f14ed142fc82986b941ec0b3e3cf086a3bf3/README.ko.md) | e297f14 | Windows 10/11, Python 3.14+, UI automation, optional startup service | Optional fallback; prefer available Claude UI capability; no background service by default |
## Integration acceptance
- Verify package artifact maps to reviewed commit, license text/NOTICE, dependency lock and distribution provenance.
- Run on Korean Windows + relevant Office version in dedicated test account. Inspect actual MCP tool names and schemas.
- Restrict paths to generated exercise and separate demonstration artifacts; never expose arbitrary shell/SQL/VBA or personal files. Refuse network formatting. Demonstration writes only to demo copy; assessment reads only.
- Establish baseline without upstream tutor; adopt components only if measurable improvement in accuracy, token cost or student UX.
No upstream code copied, installed, or declared as a runtime dependency in this change.

Follow-up: inspected Tutor MCP BKT/FSRS implementation and MIT license; FSRS-5 versus Py-FSRS 6.3.4 candidate reviewed. Keep current local scheduler, use isolated synthetic replay and consented later pilot before adoption; see review-model-comparison.md.
