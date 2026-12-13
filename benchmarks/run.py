"""Offline benchmark exporter and conservative exact-answer scorer."""
import argparse
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = ("raw", "minimal", "scoped")

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def select(split):
    return [c for c in read(ROOT / "cases.json") if c["split"] == split]

def normalize(value):
    return "".join(unicodedata.normalize("NFKC", value).casefold().split())

def export(arm, split):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    topics = read(ROOT.parent / "plugins/comhwal-tutor/knowledge/curriculum.json")["topics"]
    out = []
    for c in select(split):
        prefix = "한국어로 답만 간결하게 제시하세요. 모르면 모른다고 답하세요.\n"
        grade = min(c["grades"])
        if arm != "raw":
            prefix += f"컴활 {grade}급, 2024–2026 학습, {c['phase']} 지식 점검.\n"
        if arm == "scoped":
            relevant = [t["title"] for t in topics if grade in t["grades"] and t["phase"] == c["phase"]]
            prefix += "잠정 학습 범위: " + ", ".join(relevant) + ". 공식 세부 기준은 미검증. Office 2021 기준.\n"
        out.append({"id":c["id"],"prompt":prefix+c["prompt"]})
    return out

def score(arm, split, responses):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    expected = {c["id"]:c for c in select(split)}
    if not isinstance(responses, list):
        raise ValueError("responses must be an array")
    seen = set()
    results = []
    for r in responses:
        ident = r["id"]
        if ident not in expected or ident in seen:
            raise ValueError("unexpected or duplicate ID: " + ident)
        seen.add(ident)
        if not isinstance(r["answer"], str):
            raise ValueError("answer must be text")
        c = expected[ident]
        record = {"id":ident,"topic":c["topic"],"grades":c["grades"],"phase":c["phase"],
                  "exact":normalize(r["answer"]) == normalize(c["answer"])}
        for field in ("latency_ms","input_tokens","output_tokens"):
            if field in r:
                if type(r[field]) is not int or r[field] < 0:
                    raise ValueError("invalid metric: " + field)
                record[field] = r[field]
        results.append(record)
    if seen != set(expected):
        raise ValueError("missing IDs: " + ", ".join(sorted(set(expected)-seen)))
    by_grade_phase = {}
    for grade in (1,2):
        for phase in ("theory","practical"):
            subset = [r for r in results if grade in r["grades"] and phase == r["phase"]]
            by_grade_phase[f"{grade}-{phase}"] = {"correct":sum(r["exact"] for r in subset),"total":len(subset)}
    metrics = {}
    for field in ("latency_ms","input_tokens","output_tokens"):
        vals = [r[field] for r in results if field in r]
        metrics[field] = {"reported":len(vals),"mean":sum(vals)/len(vals) if vals else None}
    return {"arm":arm,"split":split,"correct":sum(r["exact"] for r in results),"total":len(results),
            "by_grade_phase":by_grade_phase,"metrics":metrics,"items":results,"official_score":False}

def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="command", required=True)
    for name in ("export","score"):
        sub = s.add_parser(name)
        sub.add_argument("--arm",choices=ARMS,required=True)
        sub.add_argument("--split",choices=("development","holdout"),required=True)
        sub.add_argument("--out")
        if name == "score":
            sub.add_argument("--responses",required=True)
    a = p.parse_args()
    result = export(a.arm,a.split) if a.command=="export" else score(a.arm,a.split,read(a.responses))
    data = json.dumps(result,ensure_ascii=True,indent=2)+"\n"
    if a.out:
        Path(a.out).write_text(data,encoding="utf-8")
    else:
        print(data,end="")

if __name__ == "__main__":
    main()
