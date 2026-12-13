"""Conservative spacing: advance only on a successful due-day review."""
from datetime import date,timedelta

INTERVALS=(1,3,7,14,30)

def update(progress,item,passed,hints,day):
    if type(hints) is not int or hints<0:
        raise ValueError("Hints must be nonnegative")
    current=date.fromisoformat(day)
    old_due=progress.get("due")
    old_level=progress.get("review_level",1 if progress.get("mastered") else 0)
    old_level=max(0,min(len(INTERVALS)-1,old_level))
    was_mastered=progress.get("mastered",False)
    streak=progress.setdefault("streak_items",[])
    if passed and hints==0:
        distinct=item not in streak
        if distinct:
            streak.append(item)
        progress["mastered"]=len(streak)>=2
        if not progress["mastered"]:
            level=0
        elif not was_mastered:
            level=1
        elif old_due and old_due<=day and progress.get("last_review_day")!=day:
            level=min(old_level+1,len(INTERVALS)-1)
        else:
            level=old_level
    else:
        progress["streak_items"]=[]
        progress["mastered"]=False
        level=0
    progress["review_level"]=level
    progress["interval_days"]=INTERVALS[level]
    # Same-day or early success should not defer a scheduled review.
    if passed and hints==0 and was_mastered and old_due and old_due>day:
        progress["due"]=old_due
    else:
        progress["due"]=(current+timedelta(days=INTERVALS[level])).isoformat()
    progress["last_review_day"]=day
    return progress
