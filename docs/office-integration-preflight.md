# Office provider preflight (2026-12-14 KST)

## Source evidence and decision

- Excel MCP reviewed revision f5914b6244cd04020be3b3df876209361c4668e4: [plugin configuration](https://github.com/sbroenne/mcp-server-excel/blob/f5914b6244cd04020be3b3df876209361c4668e4/.github/plugins/excel-mcp/mcp.json) launches npx @latest. Do not adopt that configuration. The [package](https://github.com/sbroenne/mcp-server-excel/blob/f5914b6244cd04020be3b3df876209361c4668e4/npm-packages/mcp-server-excel/package.json) uses a development version placeholder and platform-specific native executable. Exact published artifact/revision mapping and hash are unresolved. [File tool source](https://github.com/sbroenne/mcp-server-excel/blob/f5914b6244cd04020be3b3df876209361c4668e4/src/ExcelMcp.McpServer/Tools/ExcelFileTool.cs) exposes URLs, open/attach/save and security enable actions in the same tool; do not expose that tool directly to the tutor.
- Access MCP reviewed revision c042655fd063db481eb543780430aca5fe847099: [package manifest](https://github.com/unmateria/MCP-Access/blob/c042655fd063db481eb543780430aca5fe847099/pyproject.toml) specifies 0.7.66, mcp>=1,<2 and pywin32/pillow. Our locked SDK is 2.0.0; install in a **separate environment**, communicate via stdio, verify protocol compatibility. [Tool declarations](https://github.com/unmateria/MCP-Access/blob/c042655fd063db481eb543780430aca5fe847099/mcp_access/tools.py) expose arbitrary SQL, VBA, macro execution, file imports/exports and UI actions. Do not register upstream server with Claude.
- Actual MIT LICENSE texts inspected for both reviewed commits. This is source-license evidence only; binaries, distributions and transitive licenses still require review. No code vendored or dependencies added.

## Offline preparation and real-machine sequence

1. Verify package/source correspondence, exact versions, platform-specific artifact hashes and license notices. Store trusted hashes separately from artifacts. No @latest, auto-download or shared Access virtual environment.
2. In a dedicated Windows test account with no personal Office documents open, run existing synthetic Office smoke first.
3. With reviewed local executable, use developer-only inventory probe:
   python scripts/office_provider_probe.py excel --executable <absolute-executable> --output excel-inventory.json
   python scripts/office_provider_probe.py access --executable <absolute-executable> --output access-inventory.json
   Additional explicit process arguments: --argument VALUE (repeat). Starting a server may itself have side effects: use only reviewed binaries in the isolated account. No Office tool calls are made by the probe. An offline list of tool descriptors can be checked with --inventory instead.
4. Compare actual schemas, actions, required/optional fields, and tool behavior to source. Schema hash is drift evidence, not artifact identity. Required tool/field checks are deliberately only a preliminary compatibility check. Even a compatible result cannot enable native Office or authorize students.
5. Build narrow provider adapter only for verified synthetic operations. Session creation and closing are owned by the adapter, not exposed as model choices. Validate exact file path, workspace/task identity and snapshot bytes; reject external links, macros, active content and linked database objects. Native opening of student ACCDB files remains prohibited until startup code and linked content isolation is proven. Do not attach user windows or discover unrelated workbooks.
6. Read-only candidate capabilities: Excel bounded workbook/range inspection and later pivot checks; Access object listing, table metadata and selected query/form/report definitions. An upstream read label is not a security guarantee. No arbitrary SQL, VBA, macro, URL, import/export, or security-enable operations. Demonstration writes require a separate approved generated artifact and explicit operation allowlist.
7. Validate synthetic truth cases, negative cases, native errors, timeouts, file changes and shutdown; then run native/portable grading comparisons. Only after runtime and security gates pass, expose a small set of tutor-level capabilities.

The probe is not the runtime adapter or a security sandbox. No Windows/Office/Claude runtime claim. Windows-MCP remains deferred.
