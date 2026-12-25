"""Synthetic first-pass curriculum replay using actual Tutor API and rubrics.

Never run Office, macros or a model. Solved workbooks and SQL are scripted
test fixtures; checklist confirmations simulate a learner, not native work.
All state and generated files are isolated in a temporary directory.
"""
import json
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import excel_practice as xp

DAY=date(2027,1,1)
LIMIT=420
JOIN=" FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID"
LEFT=" FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID"
COLUMNS="Students.StudentID,StudentName,Score"
SQL={
    1:"SELECT "+COLUMNS+JOIN+" WHERE Score>=70 ORDER BY Students.StudentID",
    2:"SELECT ClassCode,SUM(Score)"+JOIN+" GROUP BY ClassCode ORDER BY ClassCode",
    3:"SELECT "+COLUMNS+LEFT+" ORDER BY Students.StudentID",
    4:"SELECT ClassCode,AVG(Score)"+JOIN+" GROUP BY ClassCode HAVING AVG(Score)>=70 ORDER BY ClassCode",
    5:"SELECT ClassCode,COUNT(*)"+JOIN+" WHERE Score>=60 GROUP BY ClassCode ORDER BY ClassCode",
    6:"SELECT "+COLUMNS+JOIN+" ORDER BY Score DESC,Students.StudentID",
    7:"SELECT ClassCode,COUNT(*),COUNT(Scores.Score)"+LEFT+" GROUP BY ClassCode ORDER BY ClassCode",
    8:"SELECT ClassCode,COUNT(*),AVG(Score)"+JOIN+" WHERE Score>=60 GROUP BY ClassCode HAVING AVG(Score)>=75 ORDER BY AVG(Score) DESC,ClassCode",
    9:"SELECT ClassCode,MIN(Score),MAX(Score),SUM(Score)"+JOIN+" GROUP BY ClassCode HAVING COUNT(Score)>=2 ORDER BY SUM(Score) DESC,ClassCode",
}
SCENARIOS={
    "grade2-practical":(2,"practical",None),
    "grade1-practical":(1,"practical",None),
    "grade1-both":(1,"both",None),
    "persistent-reference":(2,"practical","excel.references"),
    "grade2-focused":(2,"practical",None),
    "grade1-focused":(1,"practical",None),
}


def run(name):
    grade,phase,failed_topic=SCENARIOS[name]
    with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=DAY):
        t=Tutor(tmp)
        focused=name.endswith("-focused")
        initial=t.init(grade,phase,"2027-01-03" if focused else "2027-12-31")
        initial_budget=t.configure_study(10,list(range(1,8)))["study_budget"] if focused else None
        counts=Counter()
        reasons=Counter()
        visits=Counter()
        failed=Counter()
        streak=0
        max_streak=0
        previous=None
        last=None
        # This test answers every other task successfully; a persistent
        # failure is intentionally not solved even when the key is available.
        for _ in range(LIMIT):
            r=t.next_activity()
            last=r
            action=r["action"]
            if action=="rest":
                break
            topic=r["topic"]
            visits[topic]+=1
            counts[action]+=1
            reasons[r["reason"]]+=1
            streak=streak+1 if topic==previous else 1
            max_streak=max(streak,max_streak)
            previous=topic
            if action=="quiz":
                q=t.quiz(topic,r["suggested_concept"],r["suggested_difficulty"])
                task=t.read()["pending"]
                result=t.submit_quiz(q["id"],task["answer"],0)
                assert result["passed"] is True,result
            elif action=="practice":
                q=t.practice(topic)
                task=t.read()["pending"]
                if topic!=failed_topic:
                    # Fresh generated task, solved counterpart on the same
                    # seed. Never applied to a real learner's file.
                    xp.build(topic,task["variant"],int(q["id"],16),Path(q["path"]),solved=True)
                result=t.submit_excel(q["id"],0)
                assert result["passed"] is (topic!=failed_topic),result
                if topic==failed_topic:
                    failed[topic]+=1
            elif action=="access-practice":
                q=t.access_practice(topic)
                task=t.read()["pending"]
                result=t.submit_access_sql(q["id"],SQL[task["variant"]],0)
                assert result["passed"] is True,result
                assert result["mastery_updated"] is False,result
            elif action in ("manual","resume-guide"):
                if action=="resume-guide":
                    g=t.resume_guide(r["guide_id"])
                else:
                    g=t.access_guide(topic) if topic.startswith("access.") else t.excel_guide(topic)
                # A fabricated completion belongs only to this synthetic
                # test. No actual native object or GUI has been inspected.
                result=t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
                assert result["graded"] is False and result["mastery_updated"] is False,result
            else:
                raise AssertionError("Unexpected recommendation: "+str(r))
        report=t.learning_report()
        status=t.status(compact=True)
        practical={x["id"] for x in initial["topics"] if x["phase"]=="practical"}
        structural=set(status["available_practice"])
        portable=set(status["available_access_sql"])
        guided=practical-structural-portable
        by_topic={x["topic"]:x for x in report["topics"]}
        families=[x["practical_family_evidence"] for x in report["topics"] if "practical_family_evidence" in x]
        sql=[x["portable_variant_evidence"] for x in report["topics"] if "portable_variant_evidence" in x]
        concepts=t.concept_status() if phase=="both" else []
        from practical_skills import evidence,retained
        from access_lab import variant_evidence
        final_budget=last.get("study_budget",{})
        deferred=set(final_budget.get("deferred_topics",[]))
        pending_families=[r["skill"] for r in retained(evidence(t.read(),structural-deferred),focused) if not r["independent_pass"]]
        pending_sql=[r["variant"] for r in variant_evidence(t.read(),portable-deferred)
                     if not r["independent_pass"] and (not focused or r["core"] or r["observed"])]
        missing_tiers=[x["id"] for x in concepts if x["needs_review"] or
                       any(x["difficulty_evidence"].get(level)!="independent-pass"
                           for level in ("basic","applied","reasoning"))]
        return dict(scenario=name,grade=grade,phase=phase,actions=sum(counts.values()),
                    action_counts=dict(counts),reasons=dict(reasons),
                    rest=last["action"]=="rest",final_reason=last.get("reason"),
                    practical_topics=len(practical),visited_practical=len(practical&visits.keys()),
                    unvisited_practical=sorted(practical-visits.keys()),
                    unfinished_structural=sorted(x for x in structural if not by_topic[x]["sample_mastered"]),
                    unfinished_portable=sorted(x for x in portable if x not in status["portable_independent_topics"]),
                    unfinished_guides=sorted(guided-set(status["completed_guided_topics"])),
                    initial_budget=initial_budget,final_budget=final_budget,
                    pending_retained_families=pending_families,pending_retained_sql=pending_sql,
                    portable_variant_total=sum(x["total"] for x in sql),
                    portable_variant_independent=sum(x["independent_pass"] for x in sql),
                    family_total=sum(x["total"] for x in families),
                    family_independent=sum(x["independent_pass"] for x in families),
                    missing_theory_targets=missing_tiers,failed_attempts=dict(failed),
                    paused_topics=status.get("paused_practical_topics",[]),
                    max_consecutive_topic=max_streak,blocked_topics=last.get("blocked_topics",[]),
                    official_readiness=report["official_readiness"],
                    native_office_verified=report["native_office_verified"],
                    synthetic=True,actual_minutes_measured=False)

if __name__=="__main__":
    print(json.dumps([run(name) for name in SCENARIOS],ensure_ascii=False,indent=2))
