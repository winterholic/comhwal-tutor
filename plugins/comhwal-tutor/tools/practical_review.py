"""Target exact failed practical templates, without treating diagnostics as mastery."""
import excel_practice as xp
import access_lab as al


def identity(topic,variant):
    if type(variant) is not int:
        return None
    if topic in xp.TOPICS and variant in xp.variants(topic):
        return ("limited-workbook-structure",f"ref-{variant}" if topic=="excel.references" else xp.item_id(topic,variant))
    if topic in al.TOPIC_VARIANTS and variant in al.TOPIC_VARIANTS[topic]:
        return ("portable-common-sql",f"access-sql-{variant}")
    return None


def outstanding(state,eligible_topics=None):
    # Marker is the ordinary attempt count at finalization. A later independent
    # pass on the exact template clears the flag; hinted/other-template passes do not.
    attempts=state["attempts"]
    passed={}
    for index,a in enumerate(attempts):
        if a.get("passed") is True and a.get("hints")==0:
            passed[(a.get("topic"),a.get("evidence"),a.get("item"))]=index
    observations={}
    for report in state.get("practical_history",[]):
        marker=report.get("attempts_at_finish")
        if type(marker) is not int or not 0<=marker<=len(attempts):
            continue
        for item in report.get("items",[]):
            topic,variant=item.get("topic"),item.get("variant")
            if eligible_topics is not None and topic not in eligible_topics:
                continue
            key=identity(topic,variant)
            if key is None or item.get("verdict") not in ("pass","fail"):
                continue
            evidence,item_id=key
            if item.get("evidence")!=evidence:
                continue
            failed_checks=sorted({c["kind"] for c in item.get("checks",[])
                                  if c.get("status")=="fail" and isinstance(c.get("kind"),str)})
            observations[(topic,evidence,item_id)]=dict(topic=topic,variant=variant,evidence=evidence,
                assessment_id=report["id"],number=item["number"],marker=marker,failed=item["verdict"]=="fail",
                failed_check_kinds=failed_checks[:8])
    result=[]
    for key,row in observations.items():
        if row["failed"] and passed.get(key,-1)<row["marker"]:
            result.append({k:v for k,v in row.items() if k not in ("marker","failed")})
    return result


def select(state,topic):
    return next((r["variant"] for r in outstanding(state,{topic})),None)


DAILY_TOPIC_FAILURE_LIMIT=3
PRACTICAL_EVIDENCE={"limited-workbook-structure","portable-common-sql"}


def paused_topics(state,day,eligible_topics):
    """Conservative topic-level automatic retry guard; not mastery or a ban.

    Count recorded wrong/hinted attempts today. Unverified submissions and
    self-reports are not graded evidence. A later independent success allows
    the topic back into automatic routing without clearing other review flags.
    """
    allowed=set(eligible_topics)
    failures={}
    latest={}
    for a in state["attempts"]:
        topic=a.get("topic")
        if topic not in allowed or a.get("day")!=day or a.get("evidence") not in PRACTICAL_EVIDENCE:
            continue
        if type(a.get("passed")) is not bool:
            continue
        independent=a["passed"] and a.get("hints")==0
        latest[topic]=independent
        if not independent:
            failures[topic]=failures.get(topic,0)+1
    return sorted(t for t,n in failures.items()
                  if n>=DAILY_TOPIC_FAILURE_LIMIT and not latest[t])
