"""Deterministic recommendation, not a full official exam curriculum."""
PREREQUISITES = {
    "excel.functions": ("excel.references",),
    "excel.advanced": ("excel.functions",),
    "excel.conditional": ("excel.format",),
    "excel.sort": ("excel.analysis",),
    "excel.chart": ("excel.references",),
    "excel.pivot": ("excel.analysis",),
    "excel.macro": ("excel.references",),
    "excel.vba": ("excel.macro",),
    "access.query": ("access.table",),
    "access.form": ("access.table",),
    "access.report": ("access.query",),
}

def recommend(status, day):
    topics=status["topics"]
    progress={t["id"]:t.get("progress",{}) for t in topics}
    supported=set(status["available_practice"])|set(status["available_quiz"])
    unsupported=[t["id"] for t in topics if t["id"] not in supported]
    if status["pending"]:
        return {"action":"resume","topic":status["pending"]["topic"],
                "pending":status["pending"],"manual_topics":unsupported}
    def unlocked(t):
        # Only gate on prerequisites eligible for this profile. Unavailable
        # automatic graders are not evidence of missing learner knowledge.
        return all(p not in progress or progress[p].get("mastered",False)
                   for p in PREREQUISITES.get(t,()))
    def kind(t):
        return "practice" if t in status["available_practice"] else "quiz"
    due=[t for t in status["due"] if t in supported and unlocked(t)]
    if due:
        t=min(due,key=lambda t:(progress[t].get("due",""),progress[t].get("mastered",False),t))
        return {"action":kind(t),"topic":t,"reason":"due-review","manual_topics":unsupported}
    # Spread first exposures across unlocked topics before extra same-day drills.
    new=[t["id"] for t in topics if t["id"] in supported and not progress[t["id"]] and unlocked(t["id"])]
    if new:
        t=new[0]
        return {"action":kind(t),"topic":t,"reason":"new-topic","manual_topics":unsupported}
    weak=[t["id"] for t in topics if t["id"] in supported and not progress[t["id"]].get("mastered") and unlocked(t["id"])]
    if weak:
        t=min(weak,key=lambda t:(progress[t].get("due",""),t))
        return {"action":kind(t),"topic":t,"reason":"independent-practice","manual_topics":unsupported}
    if unsupported:
        completed=set(status.get("completed_guided_topics",[])) | {r["topic"] for r in status.get("guided_reports",[]) if r["outcome"]=="completed"}
        ready=[t for t in unsupported if unlocked(t)]
        # Prefer new/uncompleted manual work; self-report never unlocks mastery gates.
        ready.sort(key=lambda t:t in completed)
        # Manual practice cannot be declared mastered by this engine; surface
        # blocked topics explicitly instead of fabricating completion.
        return {"action":"manual","topic":(ready or unsupported)[0],
                "reason":"no-automatic-rubric","manual_topics":unsupported,
                "blocked_topics":[t for t in unsupported if not unlocked(t)]}
    dates=[p["due"] for p in progress.values() if p.get("due") and p["due"]>day]
    return {"action":"rest","reason":"sample-review-not-due","next_review":min(dates) if dates else None,
            "manual_topics":[],"official_completion":False}
