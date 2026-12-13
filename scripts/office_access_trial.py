"""Offline-only Access provider contract trial with a fake transport.

A sentinel file is NOT an ACCDB. No learner path, provider executable, SQL,
or arbitrary tool inputs are accepted. Do not connect to a real provider.
"""
import asyncio
import hashlib
import json
import tempfile
from pathlib import Path

MAX_RESPONSE = 64 * 1024
OBJECTS = {"table": ["Students", "Scores"], "query": ["TutorSmokeQuery"],
           "form": [], "report": [], "macro": [], "module": []}
FIELDS = {"Students": {"StudentID", "ClassCode"}, "Scores": {"StudentID", "Score"}}
CLOSE_OK = "Access session closed; owned Access process exited successfully."


class TrialError(Exception):
    pass


async def call_json(call, name, args, timeout):
    raw = await asyncio.wait_for(call(name, args), timeout)
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_RESPONSE:
        raise TrialError("invalid response")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise TrialError("expected object")
    return result


async def trial(call, *, timeout=20):
    report = {"status": "unverified", "links_absent": False, "objects_matched": False,
              "tables_matched": False, "close_confirmed": False, "fixture_unchanged": False,
              "recovery_required": False, "native_office_verified": False,
              "authorized_for_students": False}
    with tempfile.TemporaryDirectory(prefix="comhwal-access-mock-") as directory:
        path = Path(directory).resolve() / "synthetic.accdb"
        path.write_bytes(b"MOCK ONLY: not an Access database")
        before = hashlib.sha256(path.read_bytes()).digest()
        args = {"db_path": str(path)}
        stage = "links"
        try:
            # Source-derived order: table_info may execute COUNT on linked tables.
            links = await call_json(call, "access_list_linked_tables",
                                    dict(args, names_only=True, mask_password=True), timeout)
            if type(links.get("count")) is not int or links["count"] != 0 or links.get("linked_tables") != []:
                raise TrialError("links present or incomplete evidence")
            report["links_absent"] = True
            stage = "objects"
            objects = await call_json(call, "access_list_objects", dict(args, object_type="all"), timeout)
            if set(objects) != set(OBJECTS):
                raise TrialError("incomplete object listing")
            for kind, expected in OBJECTS.items():
                actual = objects[kind]
                if not isinstance(actual, list) or not all(isinstance(v, str) for v in actual) or sorted(actual) != sorted(expected):
                    raise TrialError("unexpected database objects")
            report["objects_matched"] = True
            stage = "tables"
            for table, expected in FIELDS.items():
                data = await call_json(call, "access_table_info", dict(args, table_name=table), timeout)
                if data.get("table_name") != table or data.get("is_linked") is not False or data.get("connect") != "":
                    raise TrialError("table metadata mismatch")
                fields = data.get("fields")
                if (not isinstance(fields, list) or len(fields) != len(expected)
                        or not all(isinstance(v, dict) and isinstance(v.get("name"), str) for v in fields)
                        or {v["name"] for v in fields} != expected):
                    raise TrialError("field names mismatch")
            report["tables_matched"] = True
        except Exception as exc:
            report["failed_stage"] = stage
            report["error_type"] = type(exc).__name__
            if isinstance(exc, (TimeoutError, OSError)):
                report["recovery_required"] = True
        finally:
            try:
                # A textual acknowledgement of attachment or no session is not
                # evidence that an owned process was closed.
                result = await asyncio.wait_for(call("access_close", {}), timeout)
                report["close_confirmed"] = result == CLOSE_OK
            except Exception:
                pass
            if not report["close_confirmed"]:
                report["recovery_required"] = True
            try:
                report["fixture_unchanged"] = hashlib.sha256(path.read_bytes()).digest() == before
            except OSError:
                pass
            if not report["fixture_unchanged"]:
                report["recovery_required"] = True
        if (report["links_absent"] and report["objects_matched"] and report["tables_matched"]
                and report["close_confirmed"] and report["fixture_unchanged"] and not report["recovery_required"]):
            report["status"] = "contract-matched"
    return report
