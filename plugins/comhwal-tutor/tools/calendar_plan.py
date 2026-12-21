"""Calendar budget planning; suggestions, never official readiness or verified attendance."""
from datetime import date,timedelta
from study_budget import policy as budget_policy,restrict as budget_restrict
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
    for t in eligible:
        p=t.get("progress",{})
        mode="automatic-sample" if t["id"] in auto else ("portable-sql" if t["id"] in portable else "guided-manual")
        priority=0 if t["id"] in status["due"] or t["id"] in status.get("practical_review_topics",[]) or t["id"] in status.get("theory_practice_topics",[]) else (1 if not p.get("mastered",False) else 2)
        topics.append(dict(topic=t["id"],title=t["title"],phase=t["phase"],mode=mode,priority=priority))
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
        # 20-minute default blocks, last remainder folded into last block if under 10.
        while budget and ordered:
            duration=min(20,budget)
            if 0<budget-duration<10:
                duration=budget
            item=ordered[cursor%len(ordered)]
            cursor+=1
            blocks.append(dict(topic=item["topic"],title=item["title"],mode=item["mode"],minutes=duration))
            budget-=duration
        days.append(dict(date=day_date.isoformat(),minutes=cfg["daily_minutes"]-budget,blocks=blocks))
    scheduled={b["topic"] for d in days for b in d["blocks"]}
    return dict(configured=True,study_budget=budget_policy_result,days_until_exam=remaining,study_days_until_exam=len(dates),
                available_minutes=len(dates)*cfg["daily_minutes"],days=days,horizon_study_days=MAX_DAYS,
                not_in_preview=[t["topic"] for t in topics if t["topic"] not in scheduled],
                pending=status.get("pending") is not None,
                note="예상 학습 일정. 실제 출석·숙련도·시험 합격을 보장하지 않음. 진행 중 과제부터 재개하고 선수 지식은 next 추천으로 조정.",
                official_readiness=False)
