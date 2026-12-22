"""Bounded model-facing views. Full history remains in local state and CLI."""
from datetime import date,timedelta

RECENT=3
MAX_PAGE=10
THEORY_FIELDS=("id","grade","kind","correct","total","percent","subjects","answered","expired","finished","official_score","note","coverage_summary","assessment_bank")
PRACTICAL_FIELDS=("id","grade","kind","coverage","total","counts","expired","finished","official_score","native_office_verified","mastery_updated","note","mode","planned_minutes","sections","limitations","portable_counts","manual_summary")

def select(row,fields):
    return {k:row[k] for k in fields if k in row}

def progress_view(progress):
    out=select(progress,("mastered","due","review_level","interval_days","last_review_day"))
    if "streak_items" in progress:
        out["streak_count"]=len(progress["streak_items"])
    return out

def unreported_guides(state):
    # At most one latest unreported guide per topic; no unbounded ID lists.
    recent={}
    for ident,g in state.get("guides",{}).items():
        if "outcome" not in g:
            recent[g["topic"]]=dict(id=ident,topic=g["topic"],issued=g.get("issued"))
            if "checkpoint_checks" in g:
                recent[g["topic"]]["confirmed_count"]=len(g["checkpoint_checks"])
                recent[g["topic"]]["check_count"]=g["check_count"]
    return list(recent.values())

def session_summary(state,day,eligible_topics):
    """Small, read-only study activity snapshot; no time or mastery inference."""
    current=date.fromisoformat(day)
    start=current-timedelta(days=6)
    allowed=set(eligible_topics)
    counts=dict(theory=0,excel=0,portable_sql=0,guided_reports=0)
    kinds={"original-quiz-key":"theory","limited-workbook-structure":"excel",
           "portable-common-sql":"portable_sql"}
    days=set()
    last=None
    def observed(value):
        nonlocal last
        try:
            d=date.fromisoformat(value)
        except (TypeError,ValueError):
            return None
        if d.isoformat()!=value or d>current:
            return None
        if last is None or d>last:
            last=d
        if d>=start:
            days.add(d)
        return d
    for a in state["attempts"]:
        kind=kinds.get(a.get("evidence"))
        if a.get("topic") not in allowed or kind is None:
            continue
        d=observed(a.get("day"))
        if d is not None and d>=start:
            counts[kind]+=1
    for g in state.get("guides",{}).values():
        if g.get("topic") not in allowed or "outcome" not in g:
            continue
        d=observed(g.get("day"))
        if d is not None and d>=start:
            counts["guided_reports"]+=1
    pending=state.get("pending")
    # Metadata only: no answer, path, private rubric, or assessment notes.
    continuation=({"action":"resume-pending","kind":pending["kind"],"topic":pending["topic"]}
                  if pending else {"action":"next-activity"})
    return dict(last_recorded_study_day=last.isoformat() if last else None,
                days_since_recorded_study=(current-last).days if last else None,
                recent_7_days=dict(from_day=start.isoformat(),to_day=day,active_days=len(days),**counts),
                continuation=continuation,actual_minutes_measured=False)


def recent_history(state):
    theory=state.get("mock_history",[])
    practical=state.get("practical_history",[])
    guides=state.get("guides",{})
    completed=set()
    counts={}
    for g in guides.values():
        outcome=g.get("outcome","unreported")
        counts[outcome]=counts.get(outcome,0)+1
        if outcome=="completed":
            completed.add(g["topic"])
    return dict(mock_history=[select(m,THEORY_FIELDS) for m in theory[-RECENT:]],
                practical_history=[select(m,PRACTICAL_FIELDS) for m in practical[-RECENT:]],
                history_counts=dict(theory=len(theory),practical=len(practical),guides=len(guides)),
                completed_guided_topics=sorted(completed),guide_outcome_counts=counts,
                history_scope="recent-summary")

def finish_summary(result):
    if "missed" in result:
        out=select(result,THEORY_FIELDS)
        out["review_total"]=len(result["missed"])
    else:
        out=select(result,PRACTICAL_FIELDS)
        out["review_total"]=len(result.get("items",[]))
    out["review_available"]=out["review_total"]>0
    return out

def review_page(state,assessment_id,offset=0,limit=5):
    if type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=MAX_PAGE:
        raise ValueError("Offset must be nonnegative; limit 1–10")
    if not isinstance(assessment_id,str) or not assessment_id:
        raise ValueError("Assessment ID required")
    # Do not reveal old solutions during another live assessment.
    pending=state.get("pending")
    if pending and pending.get("kind") in ("mock","practical-mock"):
        raise ValueError("Finish current assessment before reviewing answers")
    for history,key in (("mock_history","missed"),("practical_history","items")):
        for m in reversed(state.get(history,[])):
            if m["id"]==assessment_id:
                items=m.get(key,[])
                end=min(offset+limit,len(items))
                return dict(id=assessment_id,kind=m["kind"],offset=offset,total=len(items),
                            items=items[offset:end],next_offset=end if end<len(items) else None,
                            official_score=False)
    raise ValueError("Unknown completed assessment")
