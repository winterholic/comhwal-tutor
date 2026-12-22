"""Concept-level evidence from ordinary quiz and completed mock; no inferred mastery."""
from collections import defaultdict
from datetime import date
from review_schedule import update as update_review

DAILY_FAILURE_LIMIT=3


def retry_paused(row,day):
    return (row.get("needs_review",False) and row.get("last_ordinary_day")==day
            and row.get("last_day_nonindependent",0)>=DAILY_FAILURE_LIMIT)


def available_rows(rows,day):
    return [r for r in rows if not retry_paused(r,day)]

def summarize(state, bank, concepts, allowed_topics):
    by_item={q["id"]:q for q in bank}
    by_concept={c["id"]:c for c in concepts if c["topic"] in allowed_topics}
    counts=defaultdict(lambda:dict(correct=0,incorrect=0,hinted=0,unanswered=0))
    recent_quiz=defaultdict(list)
    recent_mock={}
    last_ordinary_day={}
    last_day_nonindependent=defaultdict(int)
    schedules=defaultdict(dict)
    day_counts=defaultdict(lambda:dict(day=None,attempts=0,due_attempts=0))
    levels=defaultdict(dict)
    last_choice_feedback={}
    last_independent_index={}
    coverage_observations={}
    def add(item,passed,hints=0,unanswered=False):
        cid=item.get("concept")
        if cid not in by_concept:
            return
        b=counts[cid]
        if unanswered:
            b["unanswered"]+=1
        elif passed:
            b["correct"]+=1
            b["hinted"]+=int(hints>0)
        else:
            b["incorrect"]+=1
            b["hinted"]+=int(hints>0)
    for index,a in enumerate(state["attempts"]):
        if a["evidence"]=="original-quiz-key":
            item=by_item.get(a["item"],{})
            add(item,a["passed"],a["hints"])
            cid=item.get("concept")
            if cid in by_concept:
                if a["passed"] and a["hints"]==0:
                    last_independent_index[cid]=index
                day=a.get("day")
                if isinstance(day,str):
                    if last_ordinary_day.get(cid)!=day:
                        last_day_nonindependent[cid]=0
                    last_ordinary_day[cid]=day
                    if not a["passed"] or a["hints"]>0:
                        last_day_nonindependent[cid]+=1
                # Replay ordinary dated evidence; legacy undated records retain
                # their learning evidence but cannot establish a review date.
                if isinstance(day,str):
                    try:
                        valid=date.fromisoformat(day).isoformat()==day
                    except ValueError:
                        valid=False
                    schedule=schedules[cid]
                    if valid and day>=schedule.get("last_review_day",""):
                        counter=day_counts[cid]
                        if counter["day"]!=day:
                            counter.update(day=day,attempts=0,due_attempts=0)
                        counter["attempts"]+=1
                        if schedule.get("due") and schedule["due"]<=day:
                            counter["due_attempts"]+=1
                        update_review(schedule,a["item"],a["passed"],a["hints"],day)
                if not a["passed"]:
                    # A new unannotated wrong answer supersedes an old annotation.
                    last_choice_feedback[cid]=a.get("choice_feedback")
                elif a["hints"]==0:
                    last_choice_feedback.pop(cid,None)
                level=item.get("difficulty","basic")
                levels[cid][level]=bool(a["passed"] and a["hints"]==0)
                records=recent_quiz[cid]
                records[:]=[(i,v) for i,v in records if i!=a["item"]]
                records.append((a["item"],bool(a["passed"] and a["hints"]==0)))
                del records[:-2]
    for m in state.get("mock_history",[]):
        for item in m.get("concept_evidence",[]):
            add(item,item["passed"],unanswered=item["unanswered"])
            if item.get("concept") in by_concept and not item["unanswered"]:
                recent_mock[item["concept"]]=bool(item["passed"])
                marker=m.get("attempts_at_start")
                if m.get("assessment_bank") in ("coverage-v1","detail-v1","independent-full-v1") and type(marker) is int and 0<=marker<=len(state["attempts"]):
                    coverage_observations[item["concept"]]=(marker,bool(item["passed"]))
    result=[]
    for cid,c in by_concept.items():
        b=counts[cid]
        recent=[v for _,v in recent_quiz[cid]]
        # Prefer recent distinct ordinary practice over older diagnostic errors.
        # This is a teaching focus heuristic, not mastery.
        needs_review=(not all(recent)) if recent else (recent_mock.get(cid) is False)
        observation=coverage_observations.get(cid)
        coverage_weak=bool(observation and not observation[1] and last_independent_index.get(cid,-1)<observation[0])
        if coverage_weak:
            needs_review=True
        evidence=levels[cid]
        # A wrong/hinted upper-tier result returns to its prerequisite; no mastery claim.
        stage="basic"
        if evidence.get("basic"):
            stage="applied"
            if evidence.get("applied"):
                stage="reasoning"
            elif "applied" in evidence:
                stage="basic" if recent and not recent[-1] else "applied"
        if stage=="reasoning" and evidence.get("reasoning") is False and recent and not recent[-1]:
            stage="applied"
        if coverage_weak:
            stage="basic"
        result.append(dict(id=cid,topic=c["topic"],title=c["title"],study_priority=c.get("study_priority","core"),**b,
                           needs_review=needs_review,recent_distinct_independent=sum(recent),ordinary_distinct_seen=len(recent),
                           recent_independent_failures=len(recent)-sum(recent),
                           last_ordinary_day=last_ordinary_day.get(cid),
                           last_day_nonindependent=last_day_nonindependent[cid],
                           review_due=schedules[cid].get("due"),
                           review_interval_days=schedules[cid].get("interval_days"),
                           review_activity=dict(day_counts[cid]),
                           difficulty_evidence={k:("independent-pass" if v else "needs-practice") for k,v in evidence.items()},
                           suggested_difficulty=stage,
                           recent_choice_feedback=last_choice_feedback.get(cid),
                           coverage_review_needed=coverage_weak,
                           coverage_sample_correct=bool(observation and observation[1]),
                           independent_successes=None,
                           note="정답/오답 횟수는 관찰 증거이며 개념 숙련도 아님"))
    return result

def daily_review_activity(rows,day):
    """Classify ordinary dated attempts by whether that concept was due."""
    activity=[r.get("review_activity",{}) for r in rows]
    today=[r for r in activity if r.get("day")==day]
    return dict(attempts=sum(r.get("attempts",0) for r in today),
                due_attempts=sum(r.get("due_attempts",0) for r in today))


def focus(rows,topic,due_review=False):
    eligible=[r for r in rows if r["topic"]==topic]
    diagnostic_weak=[r for r in eligible if r.get("coverage_review_needed")]
    if diagnostic_weak:
        return min(diagnostic_weak,key=lambda r:(r.get("last_ordinary_day") or "",r["id"]))["id"]
    tagged_weak=[r for r in eligible if r.get("needs_review") and r.get("recent_choice_feedback")]
    if tagged_weak:
        return min(tagged_weak,key=lambda r:(-r.get("recent_independent_failures",1),r.get("last_ordinary_day") or "",r["id"]))["id"]
    unseen=[r for r in eligible if r.get("ordinary_distinct_seen",r["correct"]+r["incorrect"])==0]
    if unseen:
        return max(unseen,key=lambda r:bool(r.get("needs_review")))["id"]
    weak=[r for r in eligible if r.get("needs_review",r["incorrect"]+r["hinted"]>r["correct"])]
    if weak:
        return min(weak,key=lambda r:(-r.get("recent_independent_failures",1),r.get("last_ordinary_day") or "",r["id"]))["id"]
    if due_review and eligible:
        return min(eligible,key=lambda r:(r.get("last_ordinary_day") or "",r["id"]))["id"]
    return None
