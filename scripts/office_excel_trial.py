"""Developer-only synthetic Excel inspection sequence; injected transport, no live launcher.

Never receives a learner path, session, tool name, formula or action. This is not
a native security sandbox. Until live transport is reviewed, use mocks only.
"""
import asyncio
import hashlib
import json
import tempfile
from pathlib import Path

MAX_RESPONSE = 64 * 1024


class TrialError(Exception):
    pass


async def checked_call(call, name, args, timeout):
    result = await asyncio.wait_for(call(name, args), timeout=timeout)
    if not isinstance(result, dict):
        raise TrialError("invalid response")
    if len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8")) > MAX_RESPONSE:
        raise TrialError("response exceeds limit")
    if result.get("success") is not True or result.get("partialState") is not None or result.get("isError"):
        raise TrialError("provider did not confirm success")
    return result


def fixture(path):
    from openpyxl import Workbook
    workbook = Workbook()
    try:
        sheet = workbook.active
        sheet.title = "Synthetic"
        sheet.append(["Region", "Sales"])
        for row in (("A", 10), ("B", 20), ("A", 30)):
            sheet.append(row)
        sheet["D1"] = "=SUM(B2:B4)"
        workbook.save(path)
    finally:
        workbook.close()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_shape(result):
    sheets = result.get("sheets")
    if not isinstance(sheets, dict) or sheets.get("count") != 1 or sheets.get("omittedCount") != 0:
        raise TrialError("unexpected sheet summary")
    items = sheets.get("items")
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        raise TrialError("unexpected sheet items")
    sheet = items[0]
    if sheet.get("name") != "Synthetic" or sheet.get("usedRowCount") != 4 or sheet.get("usedColumnCount") != 4:
        raise TrialError("synthetic shape mismatch")


async def trial(call, *, timeout=20):
    """Exercise a source-derived operation contract against an injected fake.

    Errors are reported as unverified, never learner failures. A timed-out open
    can leave an unknown session: never discover/attach/close unrelated files.
    """
    report = {"status": "unverified", "inspection_matched": False,
              "close_confirmed": False, "fixture_unchanged": False,
              "recovery_required": False, "native_office_verified": False,
              "authorized_for_students": False}
    with tempfile.TemporaryDirectory(prefix="comhwal-excel-trial-") as directory:
        path = Path(directory).resolve() / "synthetic.xlsx"
        fixture(path)
        before = digest(path)
        session = None
        stage = "open"
        try:
            opened = await checked_call(call, "file", {"action": "open", "file_path": str(path),
                                                       "show": False}, timeout)
            sid = opened.get("workbook_session_id")
            if not isinstance(sid, str) or not sid.strip() or len(sid) > 256:
                raise TrialError("missing or invalid owned session")
            session = sid
            stage = "inspect"
            observed = await checked_call(call, "workbook_read", {
                "action": "inspect", "workbook_session_id": session,
                "sheet_name": "Synthetic", "include_sheets": True,
                "include_tables": False, "include_defined_names": False,
                "include_preview": False, "max_items": 2}, timeout)
            inspect_shape(observed)
            report["inspection_matched"] = True
        except (Exception,) as exc:
            report["failed_stage"] = stage
            report["error_type"] = type(exc).__name__
            # An open without a returned owned session cannot be safely closed.
            if stage == "open" or isinstance(exc, (TimeoutError, OSError)):
                report["recovery_required"] = True
        finally:
            if session is not None:
                try:
                    await checked_call(call, "file", {"action": "close",
                                                      "workbook_session_id": session,
                                                      "save": False}, timeout)
                    report["close_confirmed"] = True
                except Exception as exc:
                    report["close_error_type"] = type(exc).__name__
                    report["recovery_required"] = True
            try:
                report["fixture_unchanged"] = digest(path) == before
            except OSError:
                report["fixture_unchanged"] = False
        if not report["fixture_unchanged"]:
            report["recovery_required"] = True
        if (report["inspection_matched"] and report["close_confirmed"]
                and report["fixture_unchanged"] and not report["recovery_required"]):
            report["status"] = "contract-matched"
    return report
