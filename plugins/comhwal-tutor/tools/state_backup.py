"""Local state-only snapshots. Checksums detect corruption, not malicious alteration."""
import hashlib
import json
import re
from datetime import date,datetime,timezone
from pathlib import Path
from uuid import uuid4

MAX_STATE_BYTES=32*1024*1024
ID=re.compile(r"[0-9a-f]{32}")

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def valid_day(value):
    if not isinstance(value,str):
        return False
    try:
        return date.fromisoformat(value).isoformat()==value
    except ValueError:
        return False


def indices(value,count):
    return (isinstance(value,list) and all(type(n) is int and 1<=n<=count for n in value)
            and len(set(value))==len(value))


def validate_state(state):
    if not isinstance(state,dict) or type(state.get("schema")) is not int or state["schema"]!=1:
        raise ValueError("Unsupported snapshot state schema")
    p=state.get("profile")
    if not isinstance(p,dict) or type(p.get("grade")) is not int or p["grade"] not in (1,2) or p.get("phase") not in ("theory","practical","both"):
        raise ValueError("Invalid snapshot profile")
    if not all(isinstance(p.get(k),str) for k in ("exam_date","edition")):
        raise ValueError("Invalid snapshot profile dates")
    if not valid_day(p["exam_date"]):
        raise ValueError("Invalid snapshot exam date")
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
    for a in state["attempts"]:
        if any(not isinstance(a[k],str) or not a[k] for k in ("id","item","topic","evidence")) or type(a["passed"]) is not bool or type(a["hints"]) is not int or a["hints"]<0 or not valid_day(a["day"]):
            raise ValueError("Invalid attempt values")
    for topic,v in state["progress"].items():
        if not isinstance(v,dict) or not isinstance(topic,str):
            raise ValueError("Invalid progress record")
        if "mastered" in v and type(v["mastered"]) is not bool:
            raise ValueError("Invalid mastery flag")
        if any(k in v and not valid_day(v[k]) for k in ("due","last_review_day")):
            raise ValueError("Invalid review date")
        if "review_level" in v and (type(v["review_level"]) is not int or not 0<=v["review_level"]<=4):
            raise ValueError("Invalid review level")
        if "interval_days" in v and (type(v["interval_days"]) is not int or v["interval_days"] not in (1,3,7,14,30)):
            raise ValueError("Invalid review interval")
        if "streak_items" in v and (not isinstance(v["streak_items"],list) or any(not isinstance(x,str) for x in v["streak_items"])):
            raise ValueError("Invalid review streak")
    for g in state.get("guides",{}).values():
        if not isinstance(g,dict) or not isinstance(g.get("topic"),str):
            raise ValueError("Invalid guide record")
        if "outcome" in g and g["outcome"] not in ("completed","needs-help","not-completed"):
            raise ValueError("Invalid guide outcome")
        if "check_count" in g:
            count=g["check_count"]
            if type(count) is not int or count<1:
                raise ValueError("Invalid guide check count")
            for k in ("checkpoint_checks","confirmed_checks"):
                if k in g and not indices(g[k],count):
                    raise ValueError("Invalid guide checklist")
            if g.get("outcome")=="completed" and len(g.get("confirmed_checks",[]))!=count:
                raise ValueError("Incomplete completed guide")
        elif "checkpoint_checks" in g or "confirmed_checks" in g:
            raise ValueError("Missing guide check count")
    for key in ("mock_history","practical_history"):
        if any(not isinstance(row,dict) for row in state.get(key,[])):
            raise ValueError("Invalid assessment history")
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
