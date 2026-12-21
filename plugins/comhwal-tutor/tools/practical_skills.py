"""Observed workbook subskill coverage; never infer native mastery."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def cards():
    return json.loads((ROOT/"knowledge/practical-skills.json").read_text(encoding="utf-8"))["skills"]


def evidence(state,eligible_topics,registry=None):
    registry=cards() if registry is None else registry
    by_item={f'{c["topic"]}-{c["variant"]}':c for c in registry}
    latest={}
    for index,a in enumerate(state["attempts"]):
        c=by_item.get(a["item"])
        if c and a["topic"]==c["topic"] and a["evidence"]=="limited-workbook-structure":
            latest[a["item"]]=(index,bool(a["passed"] and a["hints"]==0))
    groups={}
    for item,c in by_item.items():
        if c["topic"] not in eligible_topics:
            continue
        key=(c["topic"],c["id"])
        group=groups.setdefault(key,dict(topic=c["topic"],skill=c["id"],title=c["title"],variants=[],observations=[]))
        group["variants"].append(c["variant"])
        if item in latest:
            group["observations"].append(latest[item])
    result=[]
    for g in groups.values():
        observations=g.pop("observations")
        last=max(observations,default=(-1,None))
        result.append(dict(g,observed=bool(observations),independent_pass=last[1] is True,last_index=last[0]))
    return result


# Initial teaching priorities, not observed exam frequency.
# Preserve all layout/filter/chart families. Defer selected additional functions.
FOCUSED_VARIANTS={
    "excel.calculation-toolbox":(1,4,5,8),
    "excel.function-library":(1,2,3,5,7,10,13,15),
    "excel.advanced":(1,2,3,4,5,6),
}


def retained(rows,focused=False):
    if not focused:
        return rows
    return [r for r in rows if r["observed"] or r["topic"] not in FOCUSED_VARIANTS
            or set(r["variants"])&set(FOCUSED_VARIANTS[r["topic"]])]


def choose(state,topic,variants,registry=None,focused=False):
    registry=cards() if registry is None else registry
    rows=retained(evidence(state,{topic},registry),focused)
    if not rows:
        return None
    # Recent weak family first; otherwise a single representative of each unseen
    # family. Do not require every interchangeable template after a pass.
    candidates=[r for r in rows if r["observed"] and not r["independent_pass"]]
    if not candidates:
        candidates=[r for r in rows if not r["observed"]]
    if not candidates:
        return None
    row=min(candidates,key=lambda r:r["last_index"])
    last={a["item"]:i for i,a in enumerate(state["attempts"])}
    return min((v for v in row["variants"] if v in variants),key=lambda v:last.get(f"{topic}-{v}",-1))


def select_variant(state,topic,variants,focused=False):
    """Managed families get weak/unseen first, then least recently used review."""
    selected=choose(state,topic,variants,focused=focused)
    if selected is not None:
        return selected
    last={a["item"]:i for i,a in enumerate(state["attempts"])}
    return min(variants,key=lambda v:last.get(f"{topic}-{v}",-1))


def card_for(topic,variant,registry=None):
    return next((c for c in (cards() if registry is None else registry) if c["topic"]==topic and c["variant"]==variant),None)
