"""Multi-day synthetic theory replay with a hard question-count allowance.

Actual Tutor APIs, fixed fictional dates, no real learner or LLM.
Question allowance is a simulation input, not elapsed minutes or a memory model.
"""
import json
import sys
import tempfile
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor

START=date(2027,1,1)
SCENARIOS={
    "7d-cram":(2,7,18),
    "14d-weekdays":(2,14,20),
    "30d-lapse":(1,30,24),
}


def run(name):
    grade,days,allowance=SCENARIOS[name]
    exam=START+timedelta(days=days)
    with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=START) as clock:
        t=Tutor(tmp)
        t.init(grade,"theory",exam.isoformat())
        weekdays=[1,2,3,4,5] if name=="14d-weekdays" else list(range(1,8))
        t.configure_study(60,weekdays)
        ledger=[]
        review_counts=Counter()
        seen=set()
        lapses=set()
        max_overdue=0
        for offset in range(days):
            day=START+timedelta(days=offset)
            clock.return_value=day
            # Reopen workspace each day to exercise persisted attempt replay.
            t=Tutor(tmp)
            before=t.concept_status()
            due_before={r["id"]:r["review_due"] for r in before if r.get("review_due") and r["review_due"]<=day.isoformat()}
            max_overdue=max(max_overdue,max(((day-date.fromisoformat(d)).days for d in due_before.values()),default=0))
            counts=Counter()
            if day.isoweekday() in weekdays:
                for _ in range(allowance):
                    r=t.next_activity()
                    if r["action"]=="rest":
                        break
                    if r["action"]!="quiz":
                        raise AssertionError(r)
                    cid=r["suggested_concept"]
                    if r["reason"]=="concept-due-review":
                        assert r["review_due"]<=day.isoformat(),r
                        review_counts[cid]+=1
                    q=t.quiz(r["topic"],cid,r["suggested_difficulty"])
                    p=t.read()["pending"]
                    # One deterministic lapse per selected concept, only when due.
                    fail=(name=="30d-lapse" and r["reason"]=="concept-due-review"
                          and cid in {"computer.binary","excel.counting","access.null"} and cid not in lapses)
                    if fail:
                        lapses.add(cid)
                    t.submit_quiz(q["id"],p["answer"]%4+1 if fail else p["answer"],0)
                    counts[r["reason"]]+=1
                    seen.add(cid)
            after=t.concept_status()
            due_after=[r["id"] for r in after if r.get("review_due") and r["review_due"]<=day.isoformat()]
            ledger.append(dict(day=day.isoformat(),questions=sum(counts.values()),reviews=counts["concept-due-review"],
                               due_before=len(due_before),due_after=len(due_after),study_day=day.isoweekday() in weekdays))
        clock.return_value=exam
        rows=t.concept_status()
        return dict(scenario=name,grade=grade,days=days,allowance=allowance,
                    questions=sum(x["questions"] for x in ledger),review_questions=sum(review_counts.values()),
                    reviewed_concepts=len(review_counts),seen_concepts=len(seen),eligible_concepts=len(rows),
                    due_at_exam=sum(bool(r.get("review_due") and r["review_due"]<=exam.isoformat()) for r in rows),
                    overdue_at_exam=sum(bool(r.get("review_due") and r["review_due"]<exam.isoformat()) for r in rows),
                    due_on_exam=sum(r.get("review_due")==exam.isoformat() for r in rows),
                    weak_due_at_exam=sum(bool(r["needs_review"] and r.get("review_due") and r["review_due"]<=exam.isoformat()) for r in rows),
                    never_seen=[r["id"] for r in rows if not r["ordinary_distinct_seen"]],
                    weak_at_exam=[r["id"] for r in rows if r["needs_review"]],
                    independent_applied=sum(r["difficulty_evidence"].get("applied")=="independent-pass" for r in rows),
                    independent_reasoning=sum(r["difficulty_evidence"].get("reasoning")=="independent-pass" for r in rows),
                    first_pass_unfinished=[r["id"] for r in rows if r["study_priority"]=="core" and
                        r["difficulty_evidence"].get("applied")!="independent-pass"],
                    lapse_concepts=sorted(lapses),max_overdue_days=max_overdue,ledger=ledger,
                    synthetic=True,official_readiness=False,actual_minutes_measured=False)

if __name__=="__main__":
    print(json.dumps([run(name) for name in SCENARIOS],ensure_ascii=False,indent=2))
