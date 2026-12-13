"""Timed Excel-only practice assessment. Structural evidence, not official exam scoring."""
import random
from datetime import datetime, timedelta
from pathlib import Path
import excel_practice as xp

BLUEPRINT={
    2:("excel.references","excel.functions","excel.format","excel.analysis","excel.chart"),
    1:("excel.references","excel.functions","excel.advanced","excel.conditional","excel.sort","excel.chart"),
}
MINUTES={1:30,2:25}

def create(grade,ident,inside,now):
    rng=random.Random(int(ident,16))
    items=[]
    for i,topic in enumerate(BLUEPRINT[grade],1):
        variant=rng.choice(xp.variants(topic))
        relative=f"practical-exams/{ident}/{i:02d}.xlsx"
        path=inside(relative)
        if path.exists():
            raise ValueError("Assessment file already exists")
        rubric=xp.build(topic,variant,rng.getrandbits(64),path)
        items.append(dict(number=i,topic=topic,relative=relative,question=rubric["question"],
                          checks=rubric["checks"],inputs=rubric["inputs"]))
    started=now()
    return dict(id=ident,kind="practical-mock",topic="mock.excel",grade=grade,items=items,
                submitted={},started=started.isoformat(),
                deadline=(started+timedelta(minutes=MINUTES[grade])).isoformat())

def expired(task,at):
    return at>=datetime.fromisoformat(task["deadline"])

def public(task,inside,at):
    return dict(id=task["id"],kind=task["kind"],topic=task["topic"],grade=task["grade"],
                deadline=task["deadline"],remaining_seconds=max(0,int((datetime.fromisoformat(task["deadline"])-at).total_seconds())),
                expired=expired(task,at),complete=len(task["submitted"])==len(task["items"]),
                items=[dict(number=i["number"],topic=i["topic"],question=i["question"],
                            path=str(inside(i["relative"])),submitted=str(i["number"]) in task["submitted"])
                       for i in task["items"]],
                coverage="excel-only",official_score=False,native_office_verified=False)

def submit(task,number,inside,now):
    if expired(task,now()):
        raise ValueError("Time expired; finish assessment")
    if type(number) is not int or not 1<=number<=len(task["items"]):
        raise ValueError("Invalid task number")
    key=str(number)
    if key in task["submitted"]:
        raise ValueError("Task already submitted")
    item=task["items"][number-1]
    # Inspect only the dedicated generated file; never accept a caller-supplied path.
    path=inside(item["relative"])
    if path.suffix.lower()!=".xlsx":
        raise ValueError("Unexpected file type")
    try:
        checks=xp.inspect(path,item)
        statuses=[r["status"] for r in checks]
        if "unverified" in statuses:
            verdict="unverified"
        elif all(s=="pass" for s in statuses):
            verdict="pass"
        else:
            verdict="fail"
    except (ValueError,OSError) as e:
        # No diagnostic details before finalization; technical failures are not wrong answers.
        checks=[]
        verdict="unverified"
    at=now()
    if expired(task,at):
        raise ValueError("Time expired during inspection; submission not recorded")
    task["submitted"][key]=dict(verdict=verdict,checks=checks,at=at.isoformat())
    return public(task,inside,at)

def finish(task,at):
    rows=[]
    for item in task["items"]:
        result=task["submitted"].get(str(item["number"]))
        rows.append(dict(number=item["number"],topic=item["topic"],
                         verdict=result["verdict"] if result else "unsubmitted",
                         checks=result["checks"] if result else []))
    counts={status:sum(r["verdict"]==status for r in rows)
            for status in ("pass","fail","unverified","unsubmitted")}
    return dict(id=task["id"],grade=task["grade"],kind="excel-practical-diagnostic",
                coverage="excel-only",total=len(rows),counts=counts,items=rows,
                expired=expired(task,at),finished=at.isoformat(),
                official_score=False,native_office_verified=False,mastery_updated=False,
                note="Excel 구조 기반 자체 진단. 실제 Excel 계산, Access, 공식 시험 점수는 검증하지 않음.")
