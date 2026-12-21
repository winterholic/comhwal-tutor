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
            observations[(topic,evidence,item_id)]=dict(topic=topic,variant=variant,evidence=evidence,
                assessment_id=report["id"],number=item["number"],marker=marker,failed=item["verdict"]=="fail")
    result=[]
    for key,row in observations.items():
        if row["failed"] and passed.get(key,-1)<row["marker"]:
            result.append({k:v for k,v in row.items() if k not in ("marker","failed")})
    return result


def select(state,topic):
    return next((r["variant"] for r in outstanding(state,{topic})),None)
