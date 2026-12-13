"""Local state-only snapshots. Checksums detect corruption, not malicious alteration."""
import hashlib
import json
import re
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4

MAX_STATE_BYTES=32*1024*1024
ID=re.compile(r"[0-9a-f]{32}")

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def validate_state(state):
    if not isinstance(state,dict) or state.get("schema")!=1:
        raise ValueError("Unsupported snapshot state schema")
    p=state.get("profile")
    if not isinstance(p,dict) or type(p.get("grade")) is not int or p["grade"] not in (1,2) or p.get("phase") not in ("theory","practical","both"):
        raise ValueError("Invalid snapshot profile")
    if not all(isinstance(p.get(k),str) for k in ("exam_date","edition")):
        raise ValueError("Invalid snapshot profile dates")
    from datetime import date
    date.fromisoformat(p["exam_date"])
    for key,typ in (("attempts",list),("progress",dict)):
        if not isinstance(state.get(key),typ):
            raise ValueError("Invalid snapshot state collection")
    for key,typ in (("guides",dict),("mock_history",list),("practical_history",list)):
        if key in state and not isinstance(state[key],typ):
            raise ValueError("Invalid snapshot state collection")
    if "pending" not in state or state["pending"] is not None:
        raise ValueError("Snapshots must not contain pending tasks")
    if any(not isinstance(a,dict) or not {"id","item","topic","passed","hints","evidence","day"}<=a.keys() for a in state["attempts"]):
        raise ValueError("Invalid attempt record")
    if any(not isinstance(v,dict) for v in state["progress"].values()):
        raise ValueError("Invalid progress record")
    return state

def snapshot(state):
    validate_state(state)
    data=canonical(state)
    if len(data)>MAX_STATE_BYTES:
        raise ValueError("State too large for snapshot")
    return dict(schema=1,id=uuid4().hex,created=datetime.now(timezone.utc).isoformat(),
                sha256=hashlib.sha256(data).hexdigest(),state=state)

def load(path,ident):
    if not ID.fullmatch(ident):
        raise ValueError("Invalid snapshot ID")
    path=Path(path)
    if not path.is_file() or path.stat().st_size>MAX_STATE_BYTES*2:
        raise ValueError("Snapshot missing or too large")
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or data.get("schema")!=1 or data.get("id")!=ident:
        raise ValueError("Invalid snapshot envelope")
    state=validate_state(data.get("state"))
    if hashlib.sha256(canonical(state)).hexdigest()!=data.get("sha256"):
        raise ValueError("Snapshot checksum mismatch")
    return data

def metadata(data):
    state=data["state"]
    return dict(id=data["id"],created=data["created"],grade=state["profile"]["grade"],
                attempts=len(state["attempts"]),state_only=True)
