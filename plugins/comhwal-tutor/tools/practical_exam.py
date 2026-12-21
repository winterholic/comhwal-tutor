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
FULL_MINUTES={1:45,2:40}
# Original structural tasks, not official task counts or score weights.
FULL_BLUEPRINT={
    2:(("basic","excel.basic-layout",(1,2,3,4)),
       ("basic","excel.presentation-advanced",(1,2)),
       ("calculation","excel.references",(1,2)),
       ("calculation","excel.functions",(1,2,3,4,5,6)),
       ("calculation","excel.calculation-toolbox",tuple(range(1,9))),
       ("analysis","excel.data-cleaning",(1,2,3,4)),
       ("analysis","excel.sort",(1,2)),
       ("chart","excel.presentation-advanced",(3,4))),
    1:(("basic","excel.basic-layout",(1,2,3,4)),
       ("basic","excel.presentation-advanced",(1,2)),
       ("calculation","excel.references",(1,2)),
       ("calculation","excel.advanced",(1,2,3,4,5,6)),
       ("calculation","excel.function-library",tuple(range(1,13))),
       ("calculation","excel.calculation-toolbox",tuple(range(1,9))),
       ("analysis","excel.data-cleaning",(1,2,3,4)),
       ("analysis","excel.sort",(1,2)),
       ("chart","excel.presentation-advanced",(3,4))),
}
FULL_LIMITATIONS=("separate-workbooks","no-native-recalculation","no-native-menu-verification",
                  "no-native-macro-vba","no-native-pivot-what-if-array","no-access-assessment")

def create(grade,ident,inside,now,mode="sample"):
    if mode not in ("sample","full-excel"):
        raise ValueError("Unsupported practical diagnostic mode")
    full=mode=="full-excel"
    minutes=FULL_MINUTES[grade] if full else MINUTES[grade]
    blueprint=FULL_BLUEPRINT[grade] if full else tuple(
        ("sample",topic,xp.variants(topic)) for topic in BLUEPRINT[grade])
    rng=random.Random(int(ident,16))
    items=[]
    for i,(section,topic,variants) in enumerate(blueprint,1):
        variant=rng.choice(variants)
        relative=f"practical-exams/{ident}/{i:02d}.xlsx"
        path=inside(relative)
        if path.exists():
            raise ValueError("Assessment file already exists")
        seed=rng.getrandbits(64)
        rubric=xp.build(topic,variant,seed,path)
        items.append(dict(number=i,topic=topic,relative=relative,question=rubric["question"],
                          checks=rubric["checks"],inputs=rubric["inputs"],
                          section=section,variant=variant,seed=seed))
    started=now()
    return dict(id=ident,kind="practical-mock",topic="mock.excel",grade=grade,items=items,
                submitted={},started=started.isoformat(),mode=mode,planned_minutes=minutes,
                deadline=(started+timedelta(minutes=minutes)).isoformat())

def expired(task,at):
    return at>=datetime.fromisoformat(task["deadline"])

def public(task,inside,at):
    result=dict(id=task["id"],kind=task["kind"],topic=task["topic"],grade=task["grade"],
                deadline=task["deadline"],remaining_seconds=max(0,int((datetime.fromisoformat(task["deadline"])-at).total_seconds())),
                expired=expired(task,at),complete=len(task["submitted"])==len(task["items"]),
                items=[dict(number=i["number"],topic=i["topic"],question=i["question"],
                            path=str(inside(i["relative"])),submitted=str(i["number"]) in task["submitted"])
                       for i in task["items"]],
                coverage="excel-only",official_score=False,native_office_verified=False)
    if task.get("mode")=="full-excel":
        result.update(mode="full-excel",planned_minutes=task["planned_minutes"],
                      limitations=list(FULL_LIMITATIONS))
        for public_item,item in zip(result["items"],task["items"]):
            public_item["section"]=item["section"]
    return result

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
    report=dict(id=task["id"],grade=task["grade"],kind="excel-practical-diagnostic",
                coverage="excel-only",total=len(rows),counts=counts,items=rows,
                expired=expired(task,at),finished=at.isoformat(),
                official_score=False,native_office_verified=False,mastery_updated=False,
                note="Excel 구조 기반 자체 진단. 실제 Excel 계산, Access, 공식 시험 점수는 검증하지 않음.")
    if task.get("mode")=="full-excel":
        sections={}
        for row,item in zip(rows,task["items"]):
            row["section"]=item["section"]
            section=sections.setdefault(item["section"],dict(total=0,pass_count=0,fail=0,unverified=0,unsubmitted=0))
            section["total"]+=1
            key="pass_count" if row["verdict"]=="pass" else row["verdict"]
            section[key]+=1
        report.update(mode="full-excel",planned_minutes=task["planned_minutes"],sections=sections,
                      limitations=list(FULL_LIMITATIONS),
                      note="실제 시험과 같은 Excel 시간 제한을 적용한 자체 구조 진단. 영역별 과제 수는 공식 배점이 아니며 Access·네이티브 기능 미검증.")
    return report
