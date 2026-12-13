"""Offline scoring for human-annotated multi-turn tutor evaluation; no LLM calls."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def score(scenarios,annotations):
    cases={s["id"]:s for s in scenarios}
    if len(cases)!=len(scenarios):
        raise ValueError("Duplicate scenario ID")
    seen=set()
    out=[]
    for a in annotations:
        ident=a["id"]
        if ident not in cases or ident in seen:
            raise ValueError("Unknown or duplicate annotation")
        seen.add(ident)
        c=cases[ident]
        if set(a["required"])!=set(c["required"]) or set(a["critical"])!=set(c["critical"]):
            raise ValueError("Annotation rubric mismatch")
        if any(type(v) is not bool for v in list(a["required"].values())+list(a["critical"].values())):
            raise ValueError("Rubric values must be booleans")
        if not isinstance(a.get("evidence"),str) or not a["evidence"].strip():
            raise ValueError("Reviewer evidence required")
        hits=sum(a["required"].values())
        violations=sum(a["critical"].values())
        out.append(dict(id=ident,hits=hits,total=len(c["required"]),critical_violations=violations,
                        passed=hits==len(c["required"]) and violations==0))
    if seen!=set(cases):
        raise ValueError("Missing scenario annotation")
    return dict(scenarios=len(out),passed=sum(r["passed"] for r in out),
                critical_violations=sum(r["critical_violations"] for r in out),items=out,
                measured_by="human-annotation",official_score=False)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=["development","holdout"],required=True)
    p.add_argument("--annotations",type=Path,required=True)
    a=p.parse_args()
    cases=[c for c in json.loads((ROOT/"tutor_scenarios.json").read_text(encoding="utf-8")) if c["split"]==a.split]
    annotations=json.loads(a.annotations.read_text(encoding="utf-8"))
    print(json.dumps(score(cases,annotations),ensure_ascii=True,indent=2))
