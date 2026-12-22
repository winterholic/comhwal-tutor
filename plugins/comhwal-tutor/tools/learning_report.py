"""Evidence summaries, deliberately separate from official readiness."""
from collections import Counter,defaultdict
from pilot_comparison import compare
from practical_skills import evidence as practical_evidence
from practical_review import outstanding,paused_topics
from theory_practice import outstanding as theory_transfer
from access_lab import variant_evidence
from context_view import session_summary

def build_report(state,topics,day,concept_rows=()):
    rows=[]
    attempts=defaultdict(list)
    guides=defaultdict(list)
    for a in state["attempts"]:
        attempts[a["topic"]].append(a)
    for g in state.get("guides",{}).values():
        if "outcome" in g:
            guides[g["topic"]].append(g)
    for t in topics:
        tid=t["id"]
        a=attempts[tid]
        g=guides[tid]
        auto=[x for x in a if x["evidence"] in ("original-quiz-key","limited-workbook-structure")]
        portable=[x for x in a if x["evidence"]=="portable-common-sql"]
        p=state["progress"].get(tid,{})
        rows.append(dict(topic=tid,title=t["title"],phase=t["phase"],
                         auto_attempts=len(auto),auto_correct=sum(x["passed"] for x in auto),
                         independent_correct=sum(x["passed"] and x["hints"]==0 for x in auto),
                         portable_attempts=len(portable),portable_correct=sum(x["passed"] for x in portable),
                         guided_reports=len(g),guided_completed=sum(x["outcome"]=="completed" for x in g),
                         guided_needs_help=sum(x["outcome"]=="needs-help" for x in g),
                         sample_mastered=p.get("mastered",False),due=p.get("due")))
    skills=practical_evidence(state,{t["id"] for t in topics})
    sql_rows=variant_evidence(state,{t["id"] for t in topics})
    for row in rows:
        sql=[r for r in sql_rows if r["topic"]==row["topic"]]
        if sql:
            row["portable_variant_evidence"]=dict(total=len(sql),observed=sum(r["observed"] for r in sql),
                independent_pass=sum(r["independent_pass"] for r in sql),
                remaining_variants=[r["variant"] for r in sql if not r["independent_pass"]],native_verified=False)
    for row in rows:
        observed=[s for s in skills if s["topic"]==row["topic"]]
        if observed:
            row["practical_family_evidence"]={"total":len(observed),"observed":sum(s["observed"] for s in observed),
                                               "independent_pass":sum(s["independent_pass"] for s in observed),
                                               "native_verified":False}
    for row in rows:
        if row["phase"]=="theory":
            latest={}
            for a in attempts[row["topic"]]:
                if a["evidence"]!="original-quiz-key":
                    continue
                if not a["passed"]:
                    latest[a["item"]]=a.get("choice_feedback")
                elif a["hints"]==0:
                    latest.pop(a["item"],None)
            tagged=[x for x in latest.values() if x]
            if tagged:
                row["recent_wrong_choice_samples"]=tagged[-3:]
    totals=Counter()
    for row in rows:
        for k in ("auto_attempts","auto_correct","independent_correct","portable_attempts","portable_correct","guided_reports","guided_completed","guided_needs_help"):
            totals[k]+=row[k]
    review=outstanding(state,{t["id"] for t in topics})
    transfer=theory_transfer(state,{t["id"] for t in topics})
    concepts=list(concept_rows)
    theory_summary=dict(total=len(concepts),
        ordinary_observed=sum(r["ordinary_distinct_seen"]>0 for r in concepts),
        independent_basic=sum(r["difficulty_evidence"].get("basic")=="independent-pass" for r in concepts),
        independent_applied=sum(r["difficulty_evidence"].get("applied")=="independent-pass" for r in concepts),
        independent_reasoning=sum(r["difficulty_evidence"].get("reasoning")=="independent-pass" for r in concepts),
        weak=sum(bool(r["needs_review"]) for r in concepts),
        due=sum(bool(r.get("review_due") and r["review_due"]<=day) for r in concepts),
        overdue=sum(bool(r.get("review_due") and r["review_due"]<day) for r in concepts))
    return dict(as_of=day,profile=state["profile"],topics=rows,totals=dict(totals),
                study_activity=session_summary(state,day,{t["id"] for t in topics}),
                theory_concepts=theory_summary,
                practical_review=dict(total=len(review),items=review[:10],native_verified=False,
                                      paused_topics=paused_topics(state,day,{t["id"] for t in topics})),
                theory_practice_review=dict(total=len(transfer),ready=sum(r["ready"] for r in transfer),
                                            items=transfer[:10],native_verified=False),
                sample_mastered_topics=sum(r["sample_mastered"] for r in rows),
                topic_count=len(rows),pending=state["pending"] is not None,
                theory_assessments=[{k:m[k] for k in ("id","kind","correct","total","finished") if k in m} for m in state.get("mock_history",[])[-5:]],
                practical_assessments=[{k:m[k] for k in ("id","kind","counts","total","finished","mode","planned_minutes","sections","portable_counts","manual_summary") if k in m} for m in state.get("practical_history",[])[-5:]],
                pilot_comparison=compare(state),
                latest_coverage=next(({k:m[k] for k in ("id","kind","correct","total","coverage_summary","assessment_bank","finished") if k in m} for m in reversed(state.get("mock_history",[])) if m.get("assessment_bank")=="coverage-v1"),None),
                latest_independent_full=next(({k:m[k] for k in ("id","kind","correct","total","assessment_bank","finished") if k in m} for m in reversed(state.get("mock_history",[])) if m.get("assessment_bank")=="independent-full-v1"),None),
                latest_detail_coverage=next(({k:m[k] for k in ("id","kind","correct","total","coverage_summary","assessment_bank","finished") if k in m} for m in reversed(state.get("mock_history",[])) if m.get("assessment_bank")=="detail-v1"),None),
                official_readiness=False,native_office_verified=False,
                note="자동 샘플 검사, 공통 SQL 검사, 학생 자기보고를 별도 집계. 공식 합격 가능성 또는 실제 Office 숙련도를 뜻하지 않음.")
