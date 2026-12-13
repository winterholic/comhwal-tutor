"""Concept-level evidence from ordinary quiz and completed mock; no inferred mastery."""
from collections import defaultdict

def summarize(state, bank, concepts, allowed_topics):
    by_item={q["id"]:q for q in bank}
    by_concept={c["id"]:c for c in concepts if c["topic"] in allowed_topics}
    counts=defaultdict(lambda:dict(correct=0,incorrect=0,hinted=0,unanswered=0))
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
            add(by_item.get(a["item"],{}),a["passed"],a["hints"])
    for m in state.get("mock_history",[]):
        for item in m.get("concept_evidence",[]):
            add(item,item["passed"],unanswered=item["unanswered"])
    result=[]
    for cid,c in by_concept.items():
        b=counts[cid]
        result.append(dict(id=cid,topic=c["topic"],title=c["title"],**b,
                           independent_successes=None,
                           note="정답/오답 횟수는 관찰 증거이며 개념 숙련도 아님"))
    return result

def focus(rows,topic):
    eligible=[r for r in rows if r["topic"]==topic]
    weak=[r for r in eligible if r["incorrect"]>0 or r["hinted"]>0]
    if weak:
        return max(weak,key=lambda r:(r["incorrect"]+r["hinted"]-r["correct"],r["incorrect"],r["id"]))["id"]
    unseen=[r for r in eligible if r["correct"]+r["incorrect"]==0]
    return unseen[0]["id"] if unseen else None
