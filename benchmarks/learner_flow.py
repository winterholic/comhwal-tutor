"""Deterministic synthetic theory policy replay, no real students or LLM calls.

Uses production evidence, budget, recommendation, selection and spacing rules.
The virtual learner answers according to scripted rules, not a cognitive model.
Fixed study day; counts are simulated tasks, not elapsed time.
"""
import json,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import study_questions,theory_cards,edition_items,eligible
from concept_progress import summarize,focus,available_rows
from study_budget import policy,restrict,focus_rows,theory_work
from learning_plan import recommend,PREREQUISITES
from review_schedule import update

DAY="2026-12-21"
LIMIT=360
SCENARIOS={
    "novice":dict(grade=2,exam_date="2027-03-01",daily=60,diagnostic=False,errors="first-basic"),
    "skilled":dict(grade=2,exam_date="2027-03-01",daily=60,diagnostic=False,errors="none"),
    "short-prep":dict(grade=2,exam_date="2026-12-22",daily=10,diagnostic=True,errors="none"),
    "retake":dict(grade=1,exam_date="2026-12-22",daily=10,diagnostic=True,errors="selected"),
    "persistent":dict(grade=2,exam_date="2026-12-22",daily=10,diagnostic=False,errors="persistent"),
}
WEAK={"computer.binary","excel.counting","access.null","access.events"}

def run(name):
    cfg=SCENARIOS[name]
    # Retain 2027 edition for comparison. Exam date and edition are kept
    # consistent: short budget is implemented by a fixed near-exam day.
    day="2027-01-01" if cfg["diagnostic"] or name=="persistent" else DAY
    exam="2027-01-02" if day!="2026-12-21" else cfg["exam_date"]
    state=dict(profile=dict(grade=cfg["grade"],phase="theory",edition="2027-2029",
                          exam_date=exam,study_preferences=dict(daily_minutes=cfg["daily"],weekdays=list(range(1,8)))),
               attempts=[],progress={},pending=None)
    # Use edition_for rather than assuming the serialized edition identifier.
    from tutor import edition_for
    state["profile"]["edition"]=edition_for(exam)
    cards=edition_items(theory_cards(),state)
    topics=eligible(state)
    allowed={t["id"] for t in topics}
    cards=[c for c in cards if c["topic"] in allowed]
    bank=[q for q in edition_items(study_questions(),state) if q["topic"] in allowed]
    by_concept={c["id"]:c for c in cards}
    if cfg["diagnostic"]:
        # Same IDs/scope as real coverage-v1/detail-v1; seed only answered
        # observations. No attempt/progress credit from diagnosis.
        history=[]
        for filename,version in (("coverage-assessment.json","coverage-v1"),("detail-assessment.json","detail-v1")):
            items=json.loads((ROOT/"plugins/comhwal-tutor/knowledge"/filename).read_text(encoding="utf-8"))
            observations=[dict(concept=q["concept"],passed=not(cfg["errors"]=="selected" and q["concept"] in WEAK),unanswered=False)
                          for q in items if q["concept"] in by_concept]
            history.append(dict(assessment_bank=version,attempts_at_start=0,concept_evidence=observations))
        state["mock_history"]=history
    seen=Counter()
    tiers=Counter()
    modes=Counter()
    reasons=Counter()
    consecutive=0
    max_same_concept=0
    prev=None
    rest=False
    final_reason=None
    for _ in range(LIMIT):
        raw=summarize(state,bank,cards,allowed)
        status=dict(profile=state["profile"],topics=[dict(t,progress=state["progress"].get(t["id"],{})) for t in topics],
                    available_quiz=sorted(allowed),available_practice=[],available_access_sql=[],pending=None,
                    due=[t for t,p in state["progress"].items() if p.get("due","9999")<=day],
                    theory_work=theory_work(raw))
        budget=policy(status,day,PREREQUISITES)
        modes[budget["mode"]]+=1
        rows=focus_rows(raw,budget)
        r=recommend(restrict(status,budget),day,rows)
        final_reason=r["reason"]
        if r["action"]=="rest":
            rest=True
            break
        if r["action"]!="quiz":
            raise AssertionError(r)
        reasons[r["reason"]]+=1
        cid=r.get("suggested_concept") or focus(available_rows(rows,day),r["topic"],due_review=r["reason"]=="due-review")
        if cid not in by_concept:
            raise AssertionError("Missing or out-of-scope concept: "+str(cid))
        row=next(x for x in rows if x["id"]==cid)
        tier=r.get("suggested_difficulty",row["suggested_difficulty"])
        candidates=[q for q in bank if q["concept"]==cid and q.get("difficulty","basic")==tier]
        last={a["item"]:i for i,a in enumerate(state["attempts"])}
        q=min(candidates,key=lambda x:last.get(x["id"],-1))
        # Novice misses first basic sample per concept; retake misses first
        # applied sample at each known weak concept; persistent never recovers.
        passed=not ((cfg["errors"]=="first-basic" and tier=="basic" and not seen[cid,tier])
                    or (cfg["errors"]=="selected" and cid in WEAK and tier=="applied" and not seen[cid,tier])
                    or (cfg["errors"]=="persistent" and cid=="computer.binary"))
        seen[cid,tier]+=1
        tiers[tier]+=1
        state["attempts"].append(dict(item=q["id"],topic=q["topic"],evidence="original-quiz-key",passed=passed,hints=0,day=day))
        update(state["progress"].setdefault(q["topic"],{}),q["id"],passed,0,day)
        consecutive=consecutive+1 if cid==prev else 1
        max_same_concept=max(max_same_concept,consecutive)
        prev=cid
    raw=summarize(state,bank,cards,allowed)
    remaining=focus_rows(raw,budget)
    targets_pending=[r["id"] for r in remaining if r["needs_review"] or r["ordinary_distinct_seen"]==0
                      or r["difficulty_evidence"].get(r["suggested_difficulty"])!="independent-pass"]
    return dict(scenario=name,grade=cfg["grade"],rest=rest,final_reason=final_reason,
                ordinary_questions=len(state["attempts"]),diagnostic_questions=sum(len(m["concept_evidence"]) for m in state.get("mock_history",[])),
                distinct_items=len({a["item"] for a in state["attempts"]}),tiers=dict(tiers),budget_modes=dict(modes),
                paused_concept_count=r.get("paused_concept_count",0),
                unresolved_failure_attempts=sum(n for (cid,tier),n in seen.items() if cid in targets_pending),
                reasons=dict(reasons),concepts=len(cards),retained_concepts=len(remaining),
                targets_pending=targets_pending,coverage_weak=sum(r["coverage_review_needed"] for r in raw),
                max_consecutive_concept=max_same_concept,
                official_readiness=False,synthetic=True,actual_minutes_measured=False)

if __name__=="__main__":
    print(json.dumps([run(name) for name in SCENARIOS],ensure_ascii=False,indent=2))
