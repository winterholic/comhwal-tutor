"""Connect observed theory errors to related, limited practical samples."""
import json
from pathlib import Path
from practical_review import identity

ROOT=Path(__file__).resolve().parents[1]/"knowledge"
STUDY_BANKS=("quiz.json","application-quiz.json","theory-expansion-quiz.json",
             "theory-contrast-quiz.json","theory-detail-quiz.json")


def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def links():
    return load("theory-practice-links.json")["links"]


def outstanding(state,eligible_topics):
    # Do not impose practical work on theory-only learners or vice versa.
    if state["profile"]["phase"]!="both":
        return []
    allowed=set(eligible_topics)
    registry={r["concept"]:r for r in links() if r["topic"] in allowed}
    if not registry:
        return []
    bank={q["id"]:q for name in STUDY_BANKS for q in load(name)
          if q["concept"] in registry and q["topic"] in allowed
          and state["profile"]["edition"] in q.get("editions",[state["profile"]["edition"]])}
    wrong={}
    recovered={}
    practical_pass={}
    attempts=state["attempts"]
    # Use 1-based attempt positions; diagnostic markers are attempt counts.
    for pos,a in enumerate(attempts,1):
        if a.get("evidence")=="original-quiz-key":
            q=bank.get(a.get("item"))
            if not q or a.get("topic")!=q["topic"]:
                continue
            cid=q["concept"]
            if a.get("passed") is False:
                wrong[cid]=(pos,"ordinary-quiz")
            elif a.get("passed") is True and a.get("hints")==0:
                recovered[cid]=pos
        elif a.get("passed") is True and a.get("hints")==0:
            practical_pass[(a.get("topic"),a.get("evidence"),a.get("item"))]=pos
    # Only separately versioned completed coverage/full diagnostics have chronology.
    # Unanswered and unverified results do not create errors.
    for m in state.get("mock_history",[]):
        marker=m.get("attempts_at_start")
        bank_name=m.get("assessment_bank")
        if bank_name not in ("coverage-v1","detail-v1","independent-full-v1") or type(marker) is not int or not 0<=marker<=len(attempts):
            continue
        for row in m.get("concept_evidence",[]):
            cid=row.get("concept")
            if cid in registry and row.get("unanswered") is False and row.get("passed") is False and marker>=wrong.get(cid,(-1,None))[0]:
                source="independent-full-diagnostic" if bank_name=="independent-full-v1" else "coverage-diagnostic"
                wrong[cid]=(marker,source)
    # A later verified practical diagnostic pass is also sufficient for this
    # sample link. At equal attempt counts, chronology is ambiguous, so only
    # use an assessment marker strictly greater than the error marker.
    practical_diagnostic_pass={}
    for m in state.get("practical_history",[]):
        marker=m.get("attempts_at_finish")
        if type(marker) is not int or not 0<=marker<=len(attempts):
            continue
        for r in m.get("items",[]):
            key=identity(r.get("topic"),r.get("variant"))
            if key and r.get("verdict")=="pass" and r.get("evidence")==key[0]:
                k=(r["topic"],*key)
                practical_diagnostic_pass[k]=max(marker,practical_diagnostic_pass.get(k,-1))
    result=[]
    for cid,(marker,source) in wrong.items():
        r=registry[cid]
        key=identity(r["topic"],r["variant"])
        if key is None:
            continue
        k=(r["topic"],*key)
        if max(practical_pass.get(k,-1),practical_diagnostic_pass.get(k,-1))>marker:
            continue
        result.append(dict(r,source=source,ready=recovered.get(cid,-1)>marker,
                           native_verified=False))
    # Stable order, oldest observed error first. One recommendation per turn.
    return sorted(result,key=lambda r:(wrong[r["concept"]][0],r["concept"]))


def select(state,topic,eligible_topics):
    return next((r["variant"] for r in outstanding(state,eligible_topics)
                 if r["ready"] and r["topic"]==topic),None)
