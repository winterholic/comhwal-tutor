"""Calendar budget planning; suggestions, never official readiness or verified attendance."""
from datetime import date,timedelta
from study_budget import policy as budget_policy,restrict as budget_restrict,priorities,remaining_minutes
from learning_plan import PREREQUISITES

MAX_DAYS=14

def settings(minutes,weekdays):
    if type(minutes) is not int or not 10<=minutes<=480:
        raise ValueError("Daily minutes must be 10–480")
    if not isinstance(weekdays,list) or not weekdays or any(type(d) is not int or d not in range(1,8) for d in weekdays):
        raise ValueError("Weekdays must be a nonempty list of ISO days 1–7")
    if len(set(weekdays))!=len(weekdays):
        raise ValueError("Duplicate study weekday")
    return {"daily_minutes":minutes,"weekdays":sorted(weekdays)}

def make_plan(status,day,preferences):
    current=date.fromisoformat(day)
    exam=date.fromisoformat(status["profile"]["exam_date"])
    remaining=max(0,(exam-current).days)
    if preferences is None:
        return dict(configured=False,days_until_exam=remaining,days=[],official_readiness=False)
    cfg=settings(preferences["daily_minutes"],preferences["weekdays"])
    dates=[current+timedelta(days=i) for i in range(remaining)
           if (current+timedelta(days=i)).isoweekday() in cfg["weekdays"]]
    budget_policy_result=budget_policy(status,day,PREREQUISITES)
    status=budget_restrict(status,budget_policy_result)
    eligible=status["topics"]
    auto=set(status["available_practice"])|set(status["available_quiz"])
    portable=set(status.get("available_access_sql",[]))
    topics=[]
    completed=set(status.get("completed_guided_topics",[]))|{r["topic"] for r in status.get("guided_reports",[]) if r.get("outcome")=="completed"}
    portable_done=set(status.get("portable_independent_topics",[]))
    urgent=set(status.get("due",[]))|set(status.get("practical_review_topics",[]))|set(status.get("theory_practice_topics",[]))|set(status.get("portable_weak_topics",[]))|set(status.get("workbook_weak_topics",[]))
    metadata=priorities()
    for t in eligible:
        p=t.get("progress",{})
        mode="automatic-sample" if t["id"] in auto else ("portable-sql" if t["id"] in portable else "guided-manual")
        tid=t["id"]
        is_urgent=tid in urgent
        # Theory topic mastery is not concept coverage; leave it in the first-pass
        # plan. Structural topics may still have unobserved families, too.
        if not is_urgent and (tid in completed or (tid in portable_done and not status.get("portable_work",{}).get(tid,{}).get("remaining",0))):
            continue
        priority=0 if is_urgent else (1 if not p.get("mastered",False) else 2)
        estimate=metadata.get(tid,{"estimated_minutes":20})["estimated_minutes"]
        if tid in status.get("theory_work",{}) or tid in status.get("portable_work",{}) or tid in status.get("workbook_work",{}):
            estimate=remaining_minutes(status,tid,metadata,focused=budget_policy_result["mode"]=="focused")
            if is_urgent:
                estimate=max(estimate,10)
            if not estimate:
                continue
        topics.append(dict(topic=tid,title=t["title"],phase=t["phase"],mode=mode,priority=priority,
                           remaining_minutes=estimate))
    topics.sort(key=lambda t:t["priority"])
    # Interleave theory/practical within priority to avoid postponing one subject indefinitely.
    ordered=[]
    for priority in (0,1,2):
        group=[t for t in topics if t["priority"]==priority]
        theory=[t for t in group if t["phase"]=="theory"]
        practice=[t for t in group if t["phase"]=="practical"]
        while theory or practice:
            if theory: ordered.append(theory.pop(0))
            if practice: ordered.append(practice.pop(0))
    days=[]
    cursor=0
    for day_date in dates[:MAX_DAYS]:
        budget=cfg["daily_minutes"]
        blocks=[]
        # Rotate between unfinished allocations only. A short final block is
        # allowed instead of inventing extra work to fill the calendar.
        while budget and ordered:
            cursor%=len(ordered)
            item=ordered[cursor]
            duration=min(20,budget,item["remaining_minutes"])
            if 0<budget-duration<10 and item["remaining_minutes"]>=budget:
                duration=budget
            blocks.append(dict(topic=item["topic"],title=item["title"],mode=item["mode"],minutes=duration))
            budget-=duration
            item["remaining_minutes"]-=duration
            if item["remaining_minutes"]==0:
                ordered.pop(cursor)
            else:
                cursor+=1
        days.append(dict(date=day_date.isoformat(),minutes=cfg["daily_minutes"]-budget,blocks=blocks,
                         unallocated_minutes=budget))
    scheduled={b["topic"] for d in days for b in d["blocks"]}
    return dict(configured=True,study_budget=budget_policy_result,days_until_exam=remaining,study_days_until_exam=len(dates),
                available_minutes=len(dates)*cfg["daily_minutes"],days=days,horizon_study_days=MAX_DAYS,
                not_in_preview=[t["topic"] for t in topics if t["topic"] not in scheduled],
                pending=status.get("pending") is not None,
                note="예상 첫 학습량의 상한을 적용한 일정. 남는 시간은 추가 과제로 채우지 않음. 실제 소요 시간·숙련도·합격 미검증. 진행 중 과제와 선수 지식은 next로 조정.",
                official_readiness=False)
