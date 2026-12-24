"""Timed Excel-only practice assessment. Structural evidence, not official exam scoring."""
import random
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import excel_practice as xp
import access_lab as al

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
       ("calculation","excel.advanced",xp.variants("excel.advanced")),
       ("calculation","excel.function-library",xp.variants("excel.function-library")),
       ("calculation","excel.calculation-toolbox",tuple(range(1,9))),
       ("analysis","excel.data-cleaning",(1,2,3,4)),
       ("analysis","excel.sort",(1,2)),
       ("chart","excel.presentation-advanced",(3,4))),
}
# Both grade levels already have original structural validation and print
# exercises. Rotate them through the existing two basic slots on repeat
# full forms instead of adding time/tasks or treating the criteria as scored.
FULL_SLOT_ALTERNATIVES={
    ("basic","excel.basic-layout"): (("excel.validation",xp.variants("excel.validation")),),
    ("basic","excel.presentation-advanced"): (("excel.print-layout",xp.variants("excel.print-layout")),),
}
FULL_LIMITATIONS=("separate-workbooks","no-native-recalculation","no-native-menu-verification",
                  "no-native-macro-vba","no-native-pivot-what-if-array","no-access-assessment")

ACCESS_LIMITATIONS=("csv-import-required","separate-from-excel","portable-select-only",
                    "manual-objects-self-report-only","no-native-accdb-inspection","no-native-macro-vba")


def exposures(history,grade):
    """Count prior completed-form exposures, not passes or mastery."""
    counts=Counter()
    for report in history:
        if report.get("grade")!=grade:
            continue
        for row in report.get("items",[]):
            variant=row.get("variant")
            topic=row.get("topic")
            if type(variant) is int and isinstance(topic,str):
                counts[topic,variant]+=1
    return counts


def choose_variant(topic,variants,counts,rng,first=None):
    minimum=min(counts[topic,v] for v in variants)
    candidates=[v for v in variants if counts[topic,v]==minimum]
    # Keep initial Access form compatible with earlier sample documentation.
    selected=first if minimum==0 and first in candidates else rng.choice(candidates)
    counts[topic,selected]+=1
    return selected


def choose_full_slot(section,topic,variants,counts,rng):
    """Rotate least-exposed basic topic, then least-exposed variant.

    Counts are completed-form exposures, including unsubmitted forms, not
    mastery. Stable tie preference retains the original first form.
    """
    options=((topic,variants),)+FULL_SLOT_ALTERNATIVES.get((section,topic),())
    chosen,pool=min(options,key=lambda option:sum(counts[option[0],v] for v in option[1]))
    return chosen,choose_variant(chosen,pool,counts,rng)


def create_access(grade,ident,inside,now,history=()):
    if grade!=1:
        raise ValueError("Access diagnostic is grade 1 only")
    rng=random.Random(int(ident,16))
    seed=rng.getrandbits(64)
    relative=f"practical-exams/{ident}/access"
    path=inside(relative)
    counts=exposures(history,grade)
    first_variant=choose_variant("access.query",al.TOPIC_VARIANTS["access.query"],counts,rng,first=1)
    second_variant=choose_variant("access.integrated",al.TOPIC_VARIANTS["access.integrated"],counts,rng,first=7)
    first=al.build(path,first_variant,seed)
    specs=(
        ("table","access.table","manual",
         "Students 및 Scores CSV를 새 연습용 Access DB로 가져오세요. StudentID와 Score는 정수, 이름과 반은 짧은 텍스트로 지정하고 각 StudentID를 기본 키로 설정하세요. 관계 및 참조 무결성을 설정하세요.",None),
        ("query","access.query","portable-sql",first["question"],first_variant),
        ("query","access.integrated","portable-sql",
         al.question_for(second_variant),second_variant),
        ("form","access.form","manual",
         "Students를 원본으로 폼 frmStudents를 만들고 StudentID, StudentName, ClassCode 필드의 연결 컨트롤을 배치하세요. 레코드 탐색으로 현재 레코드의 표시가 달라지는지 확인하세요.",None),
        ("report","access.report","manual",
         "Students와 Scores를 연결하는 조회 쿼리를 바탕으로 ClassCode별 그룹 보고서를 만드세요. StudentName 및 Score를 표시하고 그룹 바닥글에 점수 합계를 표시하세요. 인쇄 미리 보기를 확인하세요.",None),
        ("search","access.search-form","manual",
         "비연결 검색 폼 frmSearch에 txtClass를 만들고 열린 폼의 값으로 ClassCode를 제한하는 선택 쿼리를 작성하세요. A, B, Z로 바꾸어 다시 조회하고 원본 데이터를 변경하지 마세요.",None),
    )
    items=[dict(number=i,section=section,topic=topic,relative=relative,
                question=question,submission_kind=kind,variant=variant,seed=seed)
           for i,(section,topic,kind,question,variant) in enumerate(specs,1)]
    (path/"README.txt").write_text(
        "합성 CSV 전용 시간제 연습. 새 빈 DB를 이 실습 폴더 안에 생성하세요.\n"
        "다른 데이터베이스, 매크로, VBA, 외부 연결이나 보안 설정 변경은 금지합니다.\n"
        "공통 SELECT 제출은 별도 합성 데이터에서만 검사합니다. 객체 작업은 완료 보고이며 자동 채점하지 않습니다.\n"
        +"\n".join(f'{i["number"]}. {i["question"]}' for i in items)+"\n",
        encoding="utf-8-sig")
    started=now()
    return dict(id=ident,kind="practical-mock",topic="mock.access",grade=grade,items=items,
                submitted={},started=started.isoformat(),mode="full-access",planned_minutes=45,
                deadline=(started+timedelta(minutes=45)).isoformat())


def create(grade,ident,inside,now,mode="sample",history=()):
    if mode=="full-access":
        return create_access(grade,ident,inside,now,history)
    if mode not in ("sample","full-excel"):
        raise ValueError("Unsupported practical diagnostic mode")
    full=mode=="full-excel"
    minutes=FULL_MINUTES[grade] if full else MINUTES[grade]
    blueprint=FULL_BLUEPRINT[grade] if full else tuple(
        ("sample",topic,xp.variants(topic)) for topic in BLUEPRINT[grade])
    rng=random.Random(int(ident,16))
    items=[]
    counts=exposures(history,grade)
    for i,(section,topic,variants) in enumerate(blueprint,1):
        if full:
            topic,variant=choose_full_slot(section,topic,variants,counts,rng)
        else:
            variant=choose_variant(topic,variants,counts,rng)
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
    if task.get("mode")=="full-access":
        result.update(mode="full-access",planned_minutes=45,coverage="access-portable-and-manual",
                      limitations=list(ACCESS_LIMITATIONS))
        for public_item,item in zip(result["items"],task["items"]):
            public_item.update(section=item["section"],submission_kind=item["submission_kind"])
    if task.get("mode")=="full-excel":
        result.update(mode="full-excel",planned_minutes=task["planned_minutes"],
                      limitations=list(FULL_LIMITATIONS))
        for public_item,item in zip(result["items"],task["items"]):
            public_item["section"]=item["section"]
    return result

def submit(task,number,inside,now,sql=None,confirmed=None):
    if expired(task,now()):
        raise ValueError("Time expired; finish assessment")
    if type(number) is not int or not 1<=number<=len(task["items"]):
        raise ValueError("Invalid task number")
    key=str(number)
    if key in task["submitted"]:
        raise ValueError("Task already submitted")
    item=task["items"][number-1]
    if task.get("mode")=="full-access":
        return submit_access(task,item,inside,now,sql,confirmed)
    if sql is not None or confirmed is not None:
        raise ValueError("Excel submission takes no SQL or manual confirmation")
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

def submit_access(task,item,inside,now,sql,confirmed):
    if item["submission_kind"]=="portable-sql":
        if confirmed is not None or not isinstance(sql,str):
            raise ValueError("Submit the learner SELECT text only")
        grade=al.grade(sql,item)
        verdict="pass" if grade["passed"] is True else "fail" if grade["passed"] is False else "unverified"
        evidence=grade["evidence"]
        checks=[{k:grade[k] for k in ("passed","evidence","fixtures_passed","fixtures_total","note","native_access_verified") if k in grade}]
    else:
        if sql is not None or confirmed is not True:
            raise ValueError("Confirm only an actually performed manual task")
        verdict="unverified"
        evidence="learner-reported-manual"
        checks=[]
    at=now()
    if expired(task,at):
        raise ValueError("Time expired during inspection; submission not recorded")
    task["submitted"][str(item["number"])]=dict(verdict=verdict,checks=checks,at=at.isoformat(),evidence=evidence)
    return public(task,inside,at)


def finish(task,at):
    rows=[]
    for item in task["items"]:
        result=task["submitted"].get(str(item["number"]))
        rows.append(dict(number=item["number"],topic=item["topic"],
                         verdict=result["verdict"] if result else "unsubmitted",
                         checks=result["checks"] if result else []))
    for row,item in zip(rows,task["items"]):
        if type(item.get("variant")) is int:
            row["variant"]=item["variant"]
        if task.get("mode")!="full-access":
            row["evidence"]="limited-workbook-structure" if row["verdict"] in ("pass","fail") else None
    counts={status:sum(r["verdict"]==status for r in rows)
            for status in ("pass","fail","unverified","unsubmitted")}
    report=dict(id=task["id"],grade=task["grade"],kind="excel-practical-diagnostic",
                coverage="excel-only",total=len(rows),counts=counts,items=rows,
                expired=expired(task,at),finished=at.isoformat(),
                official_score=False,native_office_verified=False,mastery_updated=False,
                note="Excel 구조 기반 자체 진단. 실제 Excel 계산, Access, 공식 시험 점수는 검증하지 않음.")
    if task.get("mode")=="full-access":
        for row,item in zip(rows,task["items"]):
            result=task["submitted"].get(str(item["number"]),{})
            row.update(section=item["section"],submission_kind=item["submission_kind"],evidence=result.get("evidence"))
        portable=[r for r in rows if r["submission_kind"]=="portable-sql"]
        manual=[r for r in rows if r["submission_kind"]=="manual"]
        report.update(kind="access-practical-diagnostic",mode="full-access",planned_minutes=45,
                      coverage="access-portable-and-manual",limitations=list(ACCESS_LIMITATIONS),
                      portable_counts={k:sum(r["verdict"]==k for r in portable) for k in counts},
                      manual_summary=dict(total=len(manual),reported=sum(r["evidence"]=="learner-reported-manual" for r in manual),
                                          unsubmitted=sum(r["verdict"]=="unsubmitted" for r in manual),native_verified=False),
                      note="Access 45분 자체 진단. SELECT 공통 SQL만 검사하고 객체 작업은 자기보고로 분리; 실제 Access 채점 또는 공식 점수 아님.")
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
