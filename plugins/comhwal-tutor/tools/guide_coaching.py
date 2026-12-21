"""Checklist coaching. Only explicit learner reports, no Office access."""
import json
from pathlib import Path
from functools import lru_cache

@lru_cache(maxsize=1)
def registry():
    return json.loads((Path(__file__).resolve().parents[1]/"knowledge/guide-coaching.json").read_text(encoding="utf-8"))["guides"]


def checkpoint(guide,checks,confirmed_checks=None,check=None):
    count=len(checks)
    saved=guide.get("checkpoint_checks",[])
    confirmed=saved if confirmed_checks is None else confirmed_checks
    if not isinstance(confirmed,list) or any(type(n) is not int or not 1<=n<=count for n in confirmed):
        raise ValueError("Invalid checklist index")
    if len(set(confirmed))!=len(confirmed):
        raise ValueError("Duplicate checklist index")
    if check is not None and (type(check) is not int or not 1<=check<=count):
        raise ValueError("Invalid coaching index")
    confirmed=sorted(confirmed)
    remaining=[i for i in range(1,count+1) if i not in confirmed]
    next_check=remaining[0] if remaining else None
    selected=next_check if check is None else check
    result=dict(confirmed_checks=confirmed,remaining_checks=remaining,next_check=next_check,
                check_count=count,evidence="learner-self-report",graded=False,
                mastery_updated=False,native_office_verified=False)
    if selected is not None:
        rows=registry().get(guide["topic"],[])
        # A changed guide may have different check order. Do not misroute an
        # older frozen guide to tips authored for a newer checklist.
        matched=[r["check"] for r in rows]==checks
        result["coaching"]=dict(check=selected,criterion=checks[selected-1],
            tip=rows[selected-1]["tip"] if matched else
                "이 항목의 요구사항과 실제 화면을 대조하세요. 확인할 수 없는 경우 미완료로 남기세요.",
            source="checklist" if matched else "generic")
    else:
        result["coaching"]=None
    return result
