"""Deterministic recommendation; guided progression is not automatic mastery."""
from datetime import date,timedelta
from concept_progress import available_rows,retry_paused,daily_review_activity
PREREQUISITES = {
    "access.event-procedure": ("access.search-form",),
    "access.search-form": ("access.form",),
    "access.combo-box": ("access.form",),
    "access.subform": ("access.form",),
    "access.field-properties": ("access.table",),
    "excel.array-formulas": ("excel.advanced",),
    "excel.presentation-advanced": ("excel.conditional","excel.chart",),
    "excel.data-table": ("excel.functions",),
    "excel.consolidation": ("excel.analysis",),
    "excel.subtotal": ("excel.sort",),
    "excel.data-cleaning": ("excel.analysis",),
    "excel.basic-layout": ("excel.format",),
    "excel.lookup-text": ("excel.functions",),
    "excel.calculation-toolbox": ("excel.functions",),
    "excel.function-library": ("excel.calculation-toolbox",),
    "excel.validation": ("excel.analysis",),
    "excel.print-layout": ("excel.format",),
    "excel.goal-seek": ("excel.functions",),
    "excel.scenario": ("excel.goal-seek",),
    "access.parameter-query": ("access.query",),
    "access.crosstab-query": ("access.query",),
    "access.action-query": ("access.query",),
    "excel.functions": ("excel.references",),
    "excel.advanced": ("excel.functions",),
    "excel.conditional": ("excel.format",),
    "excel.sort": ("excel.analysis",),
    # The basic chart tasks use existing literal data, not formulas.
    "excel.chart": ("excel.analysis",),
    "excel.pivot": ("excel.analysis",),
    "excel.macro": ("excel.references",),
    "excel.vba": ("excel.macro",),
    "access.query": ("access.table",),
    "access.form": ("access.table",),
    "access.report": ("access.query",),
    "excel.integrated": ("excel.references","excel.functions","excel.format","excel.analysis","excel.chart","excel.conditional"),
    "excel.integrated-advanced": ("excel.integrated","excel.advanced"),
    "access.integrated": ("access.query","access.form","access.report"),
}

def final_review_window(profile,day):
    """Last two configured study days before exam; no review-date mutation."""
    prefs=profile.get("study_preferences") or {}
    weekdays=prefs.get("weekdays",[])
    exam=profile.get("exam_date")
    if not weekdays or not exam:
        return False
    current=date.fromisoformat(day)
    remaining=(date.fromisoformat(exam)-current).days
    if not 0<remaining<=14 or current.isoweekday() not in weekdays:
        return False
    study_days=sum((current+timedelta(days=i)).isoweekday() in weekdays
                   for i in range(remaining))
    return 0<study_days<=2


def recommend(status, day, concept_rows=(), practical_rows=(), portable_rows=()):
    topics=status["topics"]
    progress={t["id"]:t.get("progress",{}) for t in topics}
    supported=set(status["available_practice"])|set(status["available_quiz"])
    portable=set(status.get("available_access_sql",[]))
    unsupported=[t["id"] for t in topics if t["id"] not in supported]
    if status["pending"]:
        return {"action":"resume","topic":status["pending"]["topic"],
                "pending":status["pending"],"manual_topics":unsupported}
    concept_topics={r["topic"] for r in concept_rows}
    paused=[r for r in concept_rows if retry_paused(r,day)]
    concept_rows=available_rows(concept_rows,day)
    active_concept_topics={r["topic"] for r in concept_rows}
    practical_paused=set(status.get("paused_practical_topics",[]))
    def can_auto(t):
        return t not in practical_paused and (t not in concept_topics or t in active_concept_topics)
    completed=set(status.get("completed_guided_topics",[])) | {r["topic"] for r in status.get("guided_reports",[]) if r["outcome"]=="completed"}
    portable_done=set(status.get("portable_independent_topics",[]))
    exposed=completed|portable_done
    def unlocked(t):
        # A manual/portable prerequisite can enable another guided activity,
        # but never confers automatic sample mastery.
        return all(p not in progress or progress[p].get("mastered",False)
                   or (t not in supported and p not in supported and p in exposed)
                   for p in PREREQUISITES.get(t,()))
    def kind(t):
        return "practice" if t in status["available_practice"] else "quiz"
    def auto(t,reason):
        return {"action":kind(t),"topic":t,"reason":reason,"manual_topics":unsupported}
    # Theory spacing is per concept, not per subject. Legacy/manual callers
    # without dated concept rows retain the original topic-level route.
    scheduled_topics={r["topic"] for r in concept_rows+paused if "review_due" in r}
    concept_due=[r for r in concept_rows if r["topic"] in status["available_quiz"]
                 and r.get("review_due") and r["review_due"]<=day and unlocked(r["topic"])]
    final_window=final_review_window(status.get("profile",{}),day)
    core=[r for r in concept_rows+paused if r.get("study_priority","core")=="core"]
    # A review-heavy split must not crowd out first-pass core checks.
    core_applied=bool(core) and all(r.get("difficulty_evidence",{}).get("applied")=="independent-pass"
                                  for r in core)
    def concept_review():
        if final_window:
            row=min(concept_due,key=lambda r:(not r.get("needs_review",False),
                    r.get("study_priority","core")!="core",r["review_due"],r["id"]))
        else:
            row=min(concept_due,key=lambda r:(r["review_due"],not r.get("needs_review",False),r["id"]))
        tier=row["suggested_difficulty"]
        evidence=row.get("difficulty_evidence",{})
        # A due check can simultaneously cover an unfinished tier. Only use
        # an already passed applied tier when no tier advancement is offered.
        if not row.get("needs_review") and evidence.get(tier)=="independent-pass" and evidence.get("applied")=="independent-pass":
            tier="applied"
        return dict(auto(row["topic"],"concept-due-review"),suggested_concept=row["id"],
                    suggested_difficulty=tier,review_due=row["review_due"])
    activity=daily_review_activity(concept_rows+paused,day)
    # With a configured study plan, alternate due checks with available
    # first-pass work. Never drop due dates or pretend the backlog is cleared.
    balance=bool(status.get("profile",{}).get("study_preferences"))
    # Once every retained core concept has an applied pass, spend up to
    # two of three slots on due reviews in the final study window. This is
    # a soft scheduling heuristic, not a measured time/retention target.
    review_share_reached=(balance and activity["due_attempts"]>0 and
        (3*activity["due_attempts"]>=2*(activity["attempts"]+1)
         if final_window and core_applied else
         2*activity["due_attempts"]>=activity["attempts"]+1))
    if concept_due and not review_share_reached:
        return concept_review()
    due=[t for t in status["due"] if t in supported and t not in scheduled_topics and unlocked(t) and can_auto(t)]
    if due:
        return auto(min(due,key=lambda t:(progress[t].get("due",""),progress[t].get("mastered",False),t)),"due-review")
    diagnostic_weak=[r for r in concept_rows if r.get("coverage_review_needed") and r["topic"] in status["available_quiz"] and unlocked(r["topic"])]
    if diagnostic_weak:
        row=diagnostic_weak[0]
        return dict(auto(row["topic"],"coverage-diagnostic-review"),suggested_concept=row["id"],suggested_difficulty="basic")
    new=[t["id"] for t in topics if t["id"] in supported and not progress[t["id"]] and unlocked(t["id"]) and can_auto(t["id"])]
    if new:
        return auto(new[0],"new-topic")
    ready=[t for t in unsupported if t not in exposed and unlocked(t) and can_auto(t)]
    if ready:
        t=ready[0]
        result={"action":"access-practice" if t in portable else "manual","topic":t,
                "reason":"portable-sql" if t in portable else "no-automatic-rubric",
                "manual_topics":unsupported,"blocked_topics":[x for x in unsupported if not unlocked(x)]}
        if t not in portable:
            guide=next((g for g in status.get("unreported_guides",[]) if g["topic"]==t),None)
            if guide:
                result.update(action="resume-guide",guide_id=guide["id"])
        return result
    # Topic-level sample mastery cannot stand in for coverage of individual concepts.
    unpracticed=[r for r in concept_rows if r["topic"] in status["available_quiz"] and unlocked(r["topic"])
                and r.get("ordinary_distinct_seen",0)==0]
    if unpracticed:
        row=max(unpracticed,key=lambda r:bool(r.get("needs_review")))
        return dict(auto(row["topic"],"unpracticed-concept"),suggested_concept=row["id"])
    deeper=[r for r in concept_rows if r["topic"] in status["available_quiz"] and unlocked(r["topic"])
            and r.get("suggested_difficulty") in ("basic","applied","reasoning")
            and (r.get("needs_review") or r.get("difficulty_evidence",{}).get(r["suggested_difficulty"])!="independent-pass")]
    if deeper:
        # Do not spend the balanced first-pass slot on a concept already due
        # when other eligible concepts still need their first-pass tiers.
        due_ids={r["id"] for r in concept_due}
        non_due=[r for r in deeper if r["id"] not in due_ids]
        if non_due or not concept_due:
            row=(non_due or deeper)[0]
            return dict(auto(row["topic"],"deeper-concept-practice"),suggested_concept=row["id"],suggested_difficulty=row["suggested_difficulty"])
    # No further non-due theory work: use the remaining capacity for review,
    # even if the soft daily share was reached. Never return a false rest.
    if concept_due:
        return concept_review()
    # A single portable pass can unlock dependent guides but cannot finish
    # all distinct SQL skills. Focused mode retains attempted weak variants.
    for row in sorted(portable_rows,key=lambda r:(not r["observed"],r["last_index"],r["variant"])):
        t=row["topic"]
        if t in portable and unlocked(t) and can_auto(t) and not row["independent_pass"]:
            return {"action":"access-practice","topic":t,"reason":"portable-subskill-practice",
                    "suggested_variant":row["variant"],"manual_topics":unsupported}
    # Sample mastery at topic level must not hide an unobserved or weak family.
    for row in practical_rows:
        if row["topic"] in status["available_practice"] and unlocked(row["topic"]) and can_auto(row["topic"]) and not row["independent_pass"]:
            return dict(auto(row["topic"],"practical-subskill-practice"),suggested_practical_skill=row["skill"])
    # Concept routes are already checked above. Avoid a second topic-level quiz
    # loop after every retained concept has met its current study target.
    weak=[t["id"] for t in topics if t["id"] in supported and t["id"] not in concept_topics
          and not progress[t["id"]].get("mastered") and unlocked(t["id"]) and can_auto(t["id"])]
    if weak:
        return auto(min(weak,key=lambda t:(progress[t].get("due",""),t)),"independent-practice")
    blocked=[t["id"] for t in topics if not unlocked(t["id"]) and
             (not progress[t["id"]].get("mastered",False) if t["id"] in supported else t["id"] not in exposed)]
    # Include blocked structural topics, not just manual guides.
    dates=[p["due"] for t,p in progress.items() if t not in scheduled_topics and p.get("due") and p["due"]>day]
    dates.extend(r["review_due"] for r in concept_rows if r.get("review_due") and r["review_due"]>day)
    if paused:
        return {"action":"rest","reason":"concept-retry-paused",
                "next_review":(date.fromisoformat(day)+timedelta(days=1)).isoformat(),
                "manual_topics":unsupported,"blocked_topics":blocked,
                "paused_concept_count":len(paused),"paused_concepts":[r["id"] for r in paused[:10]],
                "official_completion":False}
    if practical_paused:
        return {"action":"rest","reason":"practical-retry-paused",
                "next_review":(date.fromisoformat(day)+timedelta(days=1)).isoformat(),
                "manual_topics":unsupported,"blocked_topics":blocked,
                "paused_practical_topics":sorted(practical_paused),
                "official_completion":False}
    return {"action":"rest","reason":"guided-prerequisites-blocked" if blocked else "sample-review-not-due",
            "next_review":min(dates) if dates else None,"manual_topics":unsupported,
            "blocked_topics":blocked,"official_completion":False}
