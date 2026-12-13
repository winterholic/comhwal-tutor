"""Concept-level evidence from ordinary quiz and completed mock; no inferred mastery."""
from collections import defaultdict

def summarize(state, bank, concepts, allowed_topics):
    by_item={q["id"]:q for q in bank}
    by_concept={c["id"]:c for c in concepts if c["topic"] in allowed_topics}
    counts=defaultdict(lambda:dict(correct=0,incorrect=0,hinted=0,unanswered=0))
    recent_quiz=defaultdict(list)
    recent_mock={}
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
    for a in state["attempts"]:
        if a["evidence"]=="original-quiz-key":
            item=by_item.get(a["item"],{})
            add(item,a["passed"],a["hints"])
            cid=item.get("concept")
            if cid in by_concept:
                records=recent_quiz[cid]
                records[:]=[(i,v) for i,v in records if i!=a["item"]]
                records.append((a["item"],bool(a["passed"] and a["hints"]==0)))
                del records[:-2]
    for m in state.get("mock_history",[]):
        for item in m.get("concept_evidence",[]):
            add(item,item["passed"],unanswered=item["unanswered"])
            if item.get("concept") in by_concept and not item["unanswered"]:
                recent_mock[item["concept"]]=bool(item["passed"])
    result=[]
    for cid,c in by_concept.items():
        b=counts[cid]
        recent=[v for _,v in recent_quiz[cid]]
        # Prefer recent distinct ordinary practice over older diagnostic errors.
        # This is a teaching focus heuristic, not mastery.
        needs_review=(not all(recent)) if recent else (recent_mock.get(cid) is False)
        result.append(dict(id=cid,topic=c["topic"],title=c["title"],**b,
                           needs_review=needs_review,recent_distinct_independent=sum(recent),ordinary_distinct_seen=len(recent),
                           independent_successes=None,
                           note="정답/오답 횟수는 관찰 증거이며 개념 숙련도 아님"))
    return result

def focus(rows,topic):
    eligible=[r for r in rows if r["topic"]==topic]
    unseen=[r for r in eligible if r.get("ordinary_distinct_seen",r["correct"]+r["incorrect"])==0]
    if unseen:
        return max(unseen,key=lambda r:bool(r.get("needs_review")))["id"]
    weak=[r for r in eligible if r.get("needs_review",r["incorrect"]+r["hinted"]>r["correct"])]
    if weak:
        return max(weak,key=lambda r:(r["incorrect"]+r["hinted"]-r["correct"],r["incorrect"],r["id"]))["id"]
    return None
