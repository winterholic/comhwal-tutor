"""Prepare and compare manually executed paired tutor evaluations. Never invokes models."""
import argparse,hashlib,json,re
from pathlib import Path
from tutor_rubric import score
ROOT=Path(__file__).resolve().parent
ARMS=("raw","plugin")
METRICS=("input_tokens","output_tokens","latency_ms","tool_calls")
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def fingerprint(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()
def select(split):
    cases=[c for c in read(ROOT/"tutor_scenarios.json") if c["split"]==split]
    if not cases:
        raise ValueError("Unknown or empty split")
    return cases
def packet(cases,arm):
    if arm not in ARMS:
        raise ValueError("Unknown arm")
    return {"arm":arm,"scenario_fingerprint":fingerprint(cases),"model_calls":0,
            "cases":[{k:c[k] for k in ("id","category","setup","student_turns")} for c in cases]}
def template(cases):
    return {"scenario_fingerprint":fingerprint(cases),"arm":None,
            "model":None,"settings_id":None,"revision":None,"execution_mode":None,
            "records":[{"id":c["id"],"transcript_ref":None,
                        "required":{k:None for k in c["required"]},
                        "critical":{k:None for k in c["critical"]},
                        "evidence":None,"metrics":{k:None for k in METRICS}} for c in cases]}
def validate(cases,run,arm):
    if run.get("arm")!=arm or run.get("scenario_fingerprint")!=fingerprint(cases):
        raise ValueError("Run arm or scenario version mismatch")
    for k in ("model","settings_id","revision"):
        if not isinstance(run.get(k),str) or not run[k].strip():
            raise ValueError("Missing run provenance: "+k)
    if run.get("execution_mode") not in ("scripted-fixtures","live-tools"):
        raise ValueError("Execution mode required")
    for r in run["records"]:
        if not isinstance(r.get("transcript_ref"),str) or not r["transcript_ref"].strip():
            raise ValueError("Transcript reference required")
        metrics=r.get("metrics",{})
        if not isinstance(metrics,dict) or set(metrics)-set(METRICS):
            raise ValueError("Unknown metric")
        for v in metrics.values():
            if v is not None and (type(v) is not int or v<0):
                raise ValueError("Invalid measured metric")
    return score(cases,run["records"])
def compare(cases,raw,plugin):
    a=validate(cases,raw,"raw")
    b=validate(cases,plugin,"plugin")
    for k in ("model","settings_id","execution_mode","revision"):
        if raw[k]!=plugin[k]:
            raise ValueError("Unmatched run condition: "+k)
    x={r["id"]:r for r in a["items"]}
    y={r["id"]:r for r in b["items"]}
    changes={k:sum((x[i]["passed"],y[i]["passed"])==v for i in x)
             for k,v in {"improved":(False,True),"regressed":(True,False),
                         "both_pass":(True,True),"both_fail":(False,False)}.items()}
    metrics={}
    ra={r["id"]:r for r in raw["records"]}
    rb={r["id"]:r for r in plugin["records"]}
    for k in METRICS:
        paired=[(ra[i].get("metrics",{}).get(k),rb[i].get("metrics",{}).get(k)) for i in ra]
        paired=[(a,b) for a,b in paired if a is not None and b is not None]
        metrics[k]={"paired":len(paired),"total":len(cases),
                    "raw_mean":sum(a for a,b in paired)/len(paired) if paired else None,
                    "plugin_mean":sum(b for a,b in paired)/len(paired) if paired else None}
    return {"scenario_fingerprint":fingerprint(cases),"raw":a,"plugin":b,
            "changes":changes,"metrics":metrics,
            "critical_gate_pass":b["critical_violations"]==0,
            "official_score":False,"causal_learning_effect":False,
            "note":"Human-annotated paired scenario behavior; public regression set, not blind or actual student efficacy."}
def main():
    p=argparse.ArgumentParser()
    s=p.add_subparsers(dest="cmd",required=True)
    for name in ("packet","template","compare"):
        q=s.add_parser(name)
        q.add_argument("--split",choices=("development","holdout"),required=True)
        q.add_argument("--out",type=Path,required=True)
        if name=="packet": q.add_argument("--arm",choices=ARMS,required=True)
        if name=="compare":
            q.add_argument("--raw",type=Path,required=True)
            q.add_argument("--plugin",type=Path,required=True)
    a=p.parse_args()
    cases=select(a.split)
    result=packet(cases,a.arm) if a.cmd=="packet" else template(cases) if a.cmd=="template" else compare(cases,read(a.raw),read(a.plugin))
    # Refuse accidental overwrite of collected evidence.
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
if __name__=="__main__":
    main()
