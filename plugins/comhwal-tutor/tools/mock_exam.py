"""Timed original-question mini diagnostic. Not an official exam simulator."""
import random
from datetime import datetime, timedelta, timezone

SUBJECTS={1:("computer.general","excel.theory","access.theory"),
          2:("computer.general","excel.theory")}
PER_SUBJECT=4
SECONDS_PER_ITEM=60

def now():
    return datetime.now(timezone.utc)

def diverse_sample(candidates,count,rng):
    """Sample concepts without repetition until all available concepts appear.

    Within each concept, randomly choose a distinct item. Repeat only when
    the requested subject length exceeds its available concept count.
    """
    groups={}
    for q in candidates:
        groups.setdefault(q.get("concept") or q["id"],[]).append(q)
    for group in groups.values():
        rng.shuffle(group)
    selected=[]
    while len(selected)<count:
        active=[group for group in groups.values() if group]
        if not active:
            raise ValueError("Insufficient distinct questions")
        rng.shuffle(active)
        for group in active:
            selected.append(group.pop())
            if len(selected)==count:
                break
    return selected


def create(grade, bank, ident, started, mode="mini"):
    if mode not in ("mini","extended","independent","independent-full","pilot-pre","pilot-post","coverage","coverage-core","coverage-detail"):
        raise ValueError("Unsupported diagnostic mode")
    pilot=mode in ("pilot-pre","pilot-post")
    coverage=mode in ("coverage","coverage-core","coverage-detail")
    per_subject=None if pilot or coverage else {"mini":PER_SUBJECT,"extended":20,"independent":10,"independent-full":20}[mode]
    rng=random.Random(int(ident,16))
    items=[]
    for topic in SUBJECTS[grade]:
        candidates=[q for q in bank if q["topic"]==topic]
        if pilot:
            candidates=[q for q in candidates if q.get("form")==mode]
            count=len(candidates)
            if not count or len({q["concept"] for q in candidates})!=count:
                raise ValueError("Invalid pilot form coverage")
        elif coverage:
            if mode=="coverage-core":
                candidates=[q for q in candidates if q.get("study_priority","core")=="core"]
            count=len(candidates)
            if not count or len({q["concept"] for q in candidates})!=count:
                raise ValueError("Invalid coverage diagnostic bank")
        else:
            count=per_subject
        if len({q["id"] for q in candidates})<count:
            raise ValueError("Insufficient distinct questions")
        selected=(diverse_sample(candidates,count,rng) if mode in ("mini","extended","independent-full")
                  else rng.sample(candidates,count))
        for q in selected:
            # Freeze selected items so later bank updates cannot alter a running exam.
            order=list(range(len(q["choices"])))
            rng.shuffle(order)
            items.append(dict(item=q["id"],topic=topic,concept=q.get("concept"),question=q["question"],
                              choices=[q["choices"][i] for i in order],
                              answer=order.index(q["answer"]-1)+1,explanation=q["explanation"]))
            if "choice_feedback" in q:
                items[-1]["choice_feedback"]=[q["choice_feedback"][i] for i in order]
    return dict(id=ident,kind="mock",topic="mock.theory",grade=grade,mode=mode,items=items,answers={},
                started=started.isoformat(),
                deadline=(started+timedelta(seconds=len(items)*SECONDS_PER_ITEM)).isoformat())

def remaining(task, at):
    return max(0,int((datetime.fromisoformat(task["deadline"])-at).total_seconds()))

def public(task, at):
    expired=at>=datetime.fromisoformat(task["deadline"])
    unanswered=[i for i in range(len(task["items"])) if str(i) not in task["answers"]]
    out=dict(id=task["id"],kind="mock",topic=task["topic"],grade=task["grade"],
             mode=task.get("mode","mini"),total=len(task["items"]),answered=len(task["answers"]),remaining_seconds=remaining(task,at),
             deadline=task["deadline"],expired=expired,complete=not unanswered,
             official_score=False)
    if unanswered and not expired:
        i=unanswered[0]
        q=task["items"][i]
        out["current"]=dict(number=i+1,topic=q["topic"],question=q["question"],choices=q["choices"])
    return out

def answer(task, number, choice, at):
    visible=public(task,at)
    current=visible.get("current")
    if current is None:
        raise ValueError("Diagnostic expired or complete; finish instead")
    if type(number) is not int or number!=current["number"]:
        raise ValueError("Answer does not match the current question")
    if type(choice) is not int or not 1<=choice<=len(current["choices"]):
        raise ValueError("Answer out of range")
    task["answers"][str(number-1)]=choice
    return public(task,at)

def finish(task, at):
    breakdown={}
    missed=[]
    concept_evidence=[]
    for i,q in enumerate(task["items"]):
        b=breakdown.setdefault(q["topic"],dict(correct=0,total=0,unanswered=0))
        b["total"]+=1
        given=task["answers"].get(str(i))
        concept_evidence.append(dict(concept=q.get("concept"),passed=given==q["answer"],unanswered=given is None))
        if given==q["answer"]:
            b["correct"]+=1
        else:
            b["unanswered"]+=int(given is None)
            missed.append(dict(number=i+1,topic=q["topic"],question=q["question"],
                               selected=given,correct_choice=q["answer"],choices=q["choices"],
                               explanation=q["explanation"]))
            # Expose only the selected distractor after the assessment closes.
            if given is not None and q.get("choice_feedback"):
                feedback=q["choice_feedback"][given-1]
                if feedback is not None:
                    missed[-1]["choice_feedback"]=feedback
    for b in breakdown.values():
        b["percent"]=round(100*b["correct"]/b["total"],2)
    total=len(task["items"])
    correct=sum(b["correct"] for b in breakdown.values())
    result=dict(id=task["id"],grade=task["grade"],kind=task.get("mode","mini")+"-theory-diagnostic",
                correct=correct,total=total,percent=round(100*correct/total,2),
                subjects=breakdown,missed=missed,concept_evidence=concept_evidence,answered=len(task["answers"]),
                expired=at>=datetime.fromisoformat(task["deadline"]),
                finished=at.isoformat(),official_score=False,
                note=("학습 전후 비교용 공개 자체 제작 진단. 난이도 동등성 미검증; 공식 점수 아님." if task.get("mode") in ("pilot-pre","pilot-post") else "별도 평가 문제은행 통합 표본. 기존 평가 문항 재등장 가능; 공식 점수·합격 판정 아님." if task.get("mode")=="independent-full" else "분리된 자체 평가 문제은행. 반복 응시 시 독립성 제한. 공식 점수·합격 판정 아님." if task.get("mode") in ("independent","coverage","coverage-core","coverage-detail") else "자체 제작 진단(학습 문제은행 공유). 공식 모의고사 점수·합격 판정 아님."))
    if task.get("mode") in ("coverage","coverage-core","coverage-detail"):
        result.update(coverage_summary=dict(assessed=len(task["answers"]),scheduled=total,
                              correct=correct,unanswered=total-len(task["answers"]),
                              official_readiness=False),assessment_bank="detail-v1" if task.get("mode")=="coverage-detail" else "coverage-v1",
                      attempts_at_start=task["attempts_at_start"])
    if task.get("mode")=="independent-full":
        result.update(assessment_bank="independent-full-v1",attempts_at_start=task["attempts_at_start"])
    return result
