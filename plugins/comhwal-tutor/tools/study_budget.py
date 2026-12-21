"""Provisional time-budget policy; no measured frequency or readiness claim."""
from datetime import date,timedelta
from collections import defaultdict
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def priorities():
    return json.loads((ROOT/"knowledge/study-priorities.json").read_text(encoding="utf-8"))["topics"]


def theory_work(rows):
    """Bounded per-subject counts, not a learned proficiency model."""
    totals=defaultdict(lambda:dict(total=0,remaining=0))
    for row in rows:
        group=totals[row["topic"]]
        evidence=row.get("difficulty_evidence",{})
        group["total"]+=3
        missing=sum(evidence.get(t)!="independent-pass" for t in ("basic","applied","reasoning"))
        group["remaining"]+=max(missing,int(bool(row.get("needs_review"))))
    return dict(totals)


def remaining_minutes(status,topic,metadata,focused=False):
    estimate=metadata.get(topic,{"estimated_minutes":20})["estimated_minutes"]
    workbook=status.get("workbook_work",{}).get(topic)
    work=status.get("theory_work",{}).get(topic) or status.get("portable_work",{}).get(topic) or workbook
    progress=next((t.get("progress",{}) for t in status["topics"] if t["id"]==topic),{})
    if work and work["total"]>0:
        # Ceiling, using the provisional full first-pass estimate as scale.
        count=work["remaining"]
        if focused:
            count=work.get("focused_remaining",status.get("portable_focused_remaining",{}).get(topic,count))
        minutes=(estimate*count+work["total"]-1)//work["total"]
        # Managed family completion is not the two-distinct-item prerequisite.
        if workbook and not progress.get("mastered",False):
            minutes=max(minutes, (estimate+work["total"]-1)//work["total"])
        return minutes
    completed=set(status.get("completed_guided_topics",[]))|set(status.get("portable_independent_topics",[]))
    return 0 if progress.get("mastered",False) or topic in completed else estimate


def policy(status,day,prerequisites=None):
    prefs=status.get("profile",{}).get("study_preferences")
    if not prefs:
        return {"mode":"unconfigured","deferred_topics":[],"available_minutes":None,
                "estimated_core_minutes":None,"official_readiness":False}
    metadata=priorities()
    current=date.fromisoformat(day)
    exam=date.fromisoformat(status["profile"]["exam_date"])
    days=max(0,(exam-current).days)
    available=sum((current+timedelta(days=i)).isoweekday() in prefs["weekdays"] for i in range(days))*prefs["daily_minutes"]
    due=set(status.get("due",[]))
    topics={t["id"]:t for t in status["topics"]}
    remaining={t:remaining_minutes(status,t,metadata) for t in topics}
    def done(t):
        return remaining[t]==0
    def rank(t):
        return metadata.get(t,{"priority":"core","estimated_minutes":20})
    core={t for t in topics if rank(t)["priority"]=="core"}
    # Never defer a prerequisite of a retained topic or an already due review.
    retain=core|due|set(status.get("practical_review_topics",[]))|set(status.get("theory_practice_topics",[]))|set(status.get("portable_weak_topics",[]))|set(status.get("workbook_weak_topics",[]))
    while True:
        more={p for t in retain for p in (prerequisites or {}).get(t,()) if p in topics}
        if more<=retain:
            break
        retain|=more
    needed=sum(remaining_minutes(status,t,metadata,focused=True) for t in retain if t in topics)
    all_needed=sum(remaining.values())
    constrained=available<all_needed
    deferred=sorted(t for t in topics if constrained and t not in retain and not done(t))
    selected=needed if constrained else all_needed
    # Count only within retained topics; deferred whole topics are listed separately.
    deferred_units=0
    if constrained:
        for t,w in status.get("workbook_work",{}).items():
            if t in retain:
                deferred_units+=w["remaining"]-w["focused_remaining"]
        for t,w in status.get("portable_work",{}).items():
            if t in retain:
                deferred_units+=w["remaining"]-status.get("portable_focused_remaining",{}).get(t,w["remaining"])
    return {"mode":"focused" if constrained else "standard","available_minutes":available,
            "estimated_core_minutes":needed,"estimated_all_minutes":all_needed,
            "estimated_selected_minutes":selected,"estimated_shortfall_minutes":max(0,selected-available),
            "deferred_practical_units":deferred_units,
            "deferred_topics":deferred,"official_readiness":False,
            "basis":"unvalidated-remaining-first-pass-estimates-not-exam-frequency"}


def restrict(status,budget):
    """Keep all state intact; remove only deferred topics from this recommendation view."""
    excluded=set(budget["deferred_topics"])
    if not excluded or status.get("pending"):
        return status
    view=dict(status,topics=[t for t in status["topics"] if t["id"] not in excluded])
    for key in ("available_practice","available_quiz","available_access_sql","due"):
        view[key]=[t for t in status.get(key,[]) if t not in excluded]
    return view


def focus_row(row,budget):
    """A correct separate coverage sample permits an applied check, not mastery."""
    if budget["mode"]!="focused" or row.get("needs_review"):
        return row
    evidence=row.get("difficulty_evidence",{})
    if row.get("coverage_sample_correct") and "basic" not in evidence:
        # If applied is wrong/hinted, the normal weak route remains in effect.
        # Do not forge basic evidence or persist a skipped tier as a pass.
        return dict(row,suggested_difficulty="applied",basic_deferred_by_coverage=True)
    if row.get("suggested_difficulty")=="reasoning" and evidence.get("applied")=="independent-pass":
        return dict(row,suggested_difficulty="applied")
    return row


def focus_rows(rows,budget):
    if budget["mode"]!="focused":
        return rows
    return [focus_row(r,budget) for r in rows
            if r.get("study_priority","core")!="extension" or r.get("ordinary_distinct_seen",0)>0 or r.get("needs_review")]
