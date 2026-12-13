# Native Office integration gate — developer run
This stage deliberately runs only synthetic fixtures. No learner file is opened through native Office and no arbitrary commands are provided to Claude. The existing portable grader remains the default.
## Windows with desktop Office
Close unrelated Office work before a manual smoke run. From the reviewed checkout in Windows PowerShell, run:
```powershell
.\scripts\smoke-office.ps1 -Component Both
```
For grade 2 without Access run `-Component Excel`. Excel creates a new unsaved workbook, validates SUM recalculation and grouped PivotTable results; DAO creates an isolated temporary .accdb, creates two tables, inserts synthetic rows, saves and executes a SELECT aggregation, compares expected rows, then attempts cleanup. Office and DAO registration are not sufficient: the JSON report must show actual component pass. Nonzero exit on error or mismatch. No Office is installed by the script. DAO success is not Access UI/form/report success.
## Evidence contract
Record checkout SHA, Windows build, Office edition/license/bitness, locale, Python version and report JSON. Do not send learner data. A missing component is unavailable, not a student error. On failure, preserve sanitized error text and investigate; don't switch off Trust Center protection or grant blanket permissions.
## Before connecting native student grading
1. Pin upstream Excel/Access binaries and inspect their tool schemas/dependencies; decide whether to reuse upstream MCP or a limited adapter.
2. Separate learner file inspection from demonstration writes. No native opening of arbitrary submissions until external connections, macros, embedded objects, formula side effects and event handlers have a verified isolation policy. Never turn on VBA merely to grade a workbook.
3. Validate real Excel-created files against portable structural checks. Add safe formula semantic checks and native evidence only when validated; no automatic mastery promotion.
4. Native Access file/object inspection, forms/reports, query properties, Korean UI and Office version compatibility remain separate gates.
5. Verify actual Claude plugin and MCP tool calling after offline checks pass.
This script is a test harness, not a production native Office adapter. Office/DAO runtime has not yet been executed in this project.
