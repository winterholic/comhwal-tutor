"""Portable Access preparation: CSV imports + constrained relational SQL checks.
SQLite is used only for the common SQL subset, never as an Access emulator.
"""
import csv
import random
import sqlite3
from pathlib import Path

MAX_SQL=2000
TOPIC="access.query"
INTEGRATED_TOPIC="access.integrated"
TOPIC_VARIANTS={TOPIC:(1,2,3,4,5,6),INTEGRATED_TOPIC:(7,8,9)}
VARIANTS=tuple(n for variants in TOPIC_VARIANTS.values() for n in variants)
CORE_VARIANTS={TOPIC:(1,3,4),INTEGRATED_TOPIC:(7,)}


def variant_evidence(state,topics):
    """Latest ordinary portable evidence, distinct from native mastery."""
    latest={}
    for index,a in enumerate(state["attempts"]):
        topic=a.get("topic")
        if topic not in topics or topic not in TOPIC_VARIANTS or a.get("evidence")!="portable-common-sql":
            continue
        for n in TOPIC_VARIANTS[topic]:
            if a.get("item")==f"access-sql-{n}" and type(a.get("passed")) is bool:
                latest[topic,n]=(index,a["passed"] and a.get("hints")==0)
    return [dict(topic=t,variant=n,core=n in CORE_VARIANTS[t],
                 observed=(t,n) in latest,independent_pass=latest.get((t,n),(-1,False))[1],
                 last_index=latest.get((t,n),(-1,False))[0])
            for t,variants in TOPIC_VARIANTS.items() if t in topics for n in variants]


def select_variant(state,topic,focused=False):
    rows=variant_evidence(state,{topic})
    weak=[r for r in rows if r["observed"] and not r["independent_pass"]]
    unseen=[r for r in rows if not r["observed"] and (not focused or r["core"])]
    if weak or unseen:
        return min(weak or unseen,key=lambda r:(r["last_index"],r["variant"]))["variant"]
    return min(rows,key=lambda r:(r["last_index"],r["variant"]))["variant"]

def fixture(seed):
    rng=random.Random(seed)
    students=[(i,f"학생{i}",rng.choice(("A","B","C"))) for i in range(1,9)]
    scores=[(i,rng.randint(40,99)) for i in range(1,8)]
    return {"Students":students,"Scores":scores}

GUIDED_QUERY_TOPICS=("access.parameter-query","access.crosstab-query","access.action-query")


def build_guided_query(path, card):
    """Original fixed boundary fixture for native-only guided practice."""
    if card["id"] not in GUIDED_QUERY_TOPICS:
        raise ValueError("Unknown guided query")
    path=Path(path)
    path.mkdir(parents=True,exist_ok=False)
    data={
        "Students":[(i,f"학생{i}",group) for i,group in enumerate(("A","A","A","B","B","C","C","C"),1)],
        "Scores":[(1,59),(2,70),(3,75),(4,90),(5,50),(6,85),(7,95)]
    }
    for table,headers in (("Students",("StudentID","StudentName","ClassCode")),
                          ("Scores",("StudentID","Score"))):
        with (path/(table+".csv")).open("w",encoding="utf-8-sig",newline="") as handle:
            writer=csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(data[table])
    (path/"README.txt").write_text(card["title"]+"\n"+"\n".join(card["steps"])+"\n",encoding="utf-8-sig")


GUIDED_OBJECT_TOPICS=("access.field-properties","access.subform","access.combo-box",
                      "access.search-form","access.event-procedure")


def build_guided_object(path,card):
    """Synthetic CSVs only; no ACCDB, SQL mutation, macro or VBA execution."""
    topic=card["id"]
    if topic not in GUIDED_OBJECT_TOPICS:
        raise ValueError("Unknown guided object")
    path=Path(path)
    path.mkdir(parents=True,exist_ok=False)
    students=(("StudentID","StudentName","ClassCode"),[(1,"학생1","A"),(2,"학생2","B"),(3,"학생3","A")])
    if topic=="access.field-properties":
        tables={"FieldPractice":(("StudentID","MemberCode","ClassCode","Score"),
                   [(1,"001234","A",0),(2,"002345","B",100),(3,"003456","C",70)])}
    elif topic=="access.subform":
        tables={"Students":students,"Results":(("ResultID","StudentID","SubjectName","Score"),
                    [(101,1,"필기",70),(102,1,"실기",90),(103,2,"필기",60)])}
    elif topic=="access.combo-box":
        tables={"Classes":(("ClassCode","ClassName"),[("A","기초반"),("B","응용반"),("C","심화반")]),
                "Members":(("MemberID","MemberName","ClassCode"),[(1,"회원1","A"),(2,"회원2","B"),(3,"회원3","C")])}
    else:
        tables={"Students":students}
    for name,(headers,rows) in tables.items():
        with (path/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as handle:
            writer=csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)
    (path/"README.txt").write_text(card["title"]+"\n"+"\n".join(card["steps"])+"\n",
                                  encoding="utf-8-sig")


def question_for(variant):
    if variant not in VARIANTS:
        raise ValueError("Unknown SQL task")
    if variant==1:
        question=("Students와 Scores를 StudentID로 내부 조인하고 Score가 70 이상인 학생의 "
                  "StudentID, StudentName, Score를 이 순서로 조회하세요. StudentID 오름차순으로 정렬하세요.")
    elif variant==2:
        question=("Students와 Scores를 StudentID로 내부 조인하고 ClassCode별 점수 합계를 "
                  "ClassCode, 합계 순서로 조회하세요. ClassCode 오름차순으로 정렬하세요.")
    elif variant==3:
        question="Students를 기준으로 Scores를 왼쪽 외부 조인하고 모든 학생의 StudentID, StudentName, Score를 조회하세요. 점수가 없는 학생도 포함하고 StudentID 오름차순으로 정렬하세요."
    elif variant==4:
        question="두 테이블을 내부 조인하고 ClassCode별 평균 점수가 70 이상인 그룹의 ClassCode, 평균 점수를 조회하세요. ClassCode 오름차순으로 정렬하세요."
    elif variant==5:
        question="두 테이블을 내부 조인하고 점수가 60 이상인 학생만 대상으로 ClassCode별 인원수를 조회하세요. ClassCode, 인원수 순서로 표시하고 ClassCode 오름차순으로 정렬하세요."
    elif variant==6:
        question="두 테이블을 내부 조인하고 점수 내림차순, StudentID 오름차순으로 StudentID, StudentName, Score를 조회하세요."
    elif variant==7:
        question="Students 기준 왼쪽 외부 조인으로 반별 전체 학생 수와 점수가 있는 학생 수를 계산하세요. 점수가 없는 학생만 있는 반도 포함하고 ClassCode, 전체 인원, 점수 있는 인원 순서로 반환하세요. ClassCode 오름차순 정렬."
    elif variant==8:
        question="두 테이블 내부 조인 후 점수 60 이상인 행만 대상으로 반별 인원수와 평균을 계산하세요. 평균 75 이상인 반의 ClassCode, 인원수, 평균 순서로 반환하고 평균 내림차순, ClassCode 오름차순 정렬."
    else:
        question="두 테이블 내부 조인 후 점수가 있는 학생이 2명 이상인 반의 ClassCode, 최저 점수, 최고 점수, 점수 합계를 반환하세요. Null 점수는 값 없음으로 제외하고 0점은 실제 점수로 포함하세요. 합계 내림차순, ClassCode 오름차순 정렬."
    return question


def build(path,variant,seed):
    if variant not in VARIANTS:
        raise ValueError("Unknown SQL task")
    path=Path(path)
    path.mkdir(parents=True,exist_ok=False)
    data=fixture(seed)
    for table,headers in (("Students",("StudentID","StudentName","ClassCode")),
                          ("Scores",("StudentID","Score"))):
        with (path/(table+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f)
            w.writerow(headers)
            w.writerows(data[table])
    question=question_for(variant)
    (path/"README.txt").write_text(
        "Access 새 빈 데이터베이스를 만든 뒤 두 CSV를 각각 Students, Scores 테이블로 가져오세요.\n"
        "첫 행은 필드명입니다. StudentID와 Score는 정수, StudentName과 ClassCode는 짧은 텍스트로 지정하세요.\n"
        "각 StudentID를 기본 키로 지정하고 Students의 StudentID와 Scores의 StudentID 관계를 확인하세요.\n"
        "쿼리 디자인/SQL 보기에서 문제를 푼 뒤 SELECT문을 제출하세요.\n"
        "이 연습의 자동 채점은 제한된 공통 SQL을 별도의 합성 데이터에서 검사하며 실제 Access 파일을 검사하지 않습니다.\n"
        +question+"\n",encoding="utf-8-sig")
    return dict(question=question,variant=variant,seed=seed,
                note="Access 가져오기용 CSV; ACCDB 생성 및 실제 Access 검증은 별도.")

def challenge_fixtures():
    # Different keys, names, missing positions and threshold ties deliberately
    # distinguish joins and predicates from accidental output agreement.
    return [
        {"Students":[(11,"가","C"),(19,"나","A"),(25,"다","B"),(31,"라","A"),(42,"마","C"),(56,"바","B")],
         "Scores":[(11,70),(25,59),(31,60),(42,70),(56,90)]},
        {"Students":[(2,"하","B"),(7,"늘","B"),(15,"별","A"),(21,"달","A"),(40,"해","C"),(61,"빛","C")],
         "Scores":[(2,69),(7,71),(15,60),(21,80),(40,59)]}
    ]

def expected(data,variant):
    students={row[0]:row for row in data["Students"]}
    if variant==1:
        return [(i,students[i][1],v) for i,v in sorted(data["Scores"]) if v>=70]
    if variant==3:
        scores=dict(data["Scores"])
        return [(i,row[1],scores.get(i)) for i,row in sorted(students.items())]
    if variant==6:
        return [(i,students[i][1],v) for i,v in sorted(data["Scores"],key=lambda r:(-r[1],r[0]))]
    if variant==7:
        score_ids={i for i,v in data["Scores"] if v is not None}
        groups={}
        for i,_,cls in data["Students"]:
            counts=groups.setdefault(cls,[0,0])
            counts[0]+=1
            counts[1]+=int(i in score_ids)
        return sorted((cls,n,m) for cls,(n,m) in groups.items())
    groups={}
    for i,v in data["Scores"]:
        if variant==9 and v is None:
            # Stored NULL score rows are not students with a score.
            continue
        if variant in (5,8) and v<60:
            continue
        groups.setdefault(students[i][2],[]).append(v)
    if variant==2:
        return sorted((cls,sum(v)) for cls,v in groups.items())
    if variant==4:
        return sorted((cls,sum(v)/len(v)) for cls,v in groups.items() if sum(v)/len(v)>=70)
    if variant==5:
        return sorted((cls,len(v)) for cls,v in groups.items())
    if variant==8:
        return sorted(((cls,len(v),sum(v)/len(v)) for cls,v in groups.items() if sum(v)/len(v)>=75),
                      key=lambda r:(-r[2],r[0]))
    if variant==9:
        return sorted(((cls,min(v),max(v),sum(v)) for cls,v in groups.items() if len(v)>=2),
                      key=lambda r:(-r[3],r[0]))
    raise ValueError("Unknown SQL task")

def evaluate_one(sql,data,variant):
    conn=sqlite3.connect(":memory:",cached_statements=0)
    # Bound returned values, SQL parser depth and intermediate allocation limits.
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 64*1024)
    conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL*4)
    conn.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 32)
    conn.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 16)
    conn.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 50)
    try:
        conn.executescript("CREATE TABLE Students(StudentID INTEGER PRIMARY KEY, StudentName TEXT, ClassCode TEXT);"
                           "CREATE TABLE Scores(StudentID INTEGER PRIMARY KEY, Score INTEGER);")
        conn.executemany("INSERT INTO Students VALUES (?,?,?)",data["Students"])
        conn.executemany("INSERT INTO Scores VALUES (?,?)",data["Scores"])
        allowed={"students":{"studentid","studentname","classcode"},
                 "scores":{"studentid","score"}}
        read_tables=set()
        def auth(action,a,b,db,source):
            if action==sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_READ and (a or "").lower() in allowed:
                table=a.lower()
                if db=="main" and ((b or "").lower() in allowed[table] or b==""):
                    read_tables.add(table)
                    return sqlite3.SQLITE_OK
                # SQLite may emit an additional columnless READ with db=None
                # for COUNT on a rowid alias. Permit only a known table already
                # authorized through a real main-schema read in this statement.
                if db is None and b=="" and source is None and table in read_tables:
                    return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_FUNCTION and (b or "").lower() in {"sum","count","avg","min","max"}:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        # Exercise the query under two physical scan orders. Explicit ORDER BY
        # must not be replaced by reliance on incidental SQLite row order.
        conn.execute("PRAGMA reverse_unordered_selects=OFF")
        conn.set_authorizer(auth)
        budget=[100]
        def progress():
            budget[0]-=1
            return int(budget[0]<=0)
        conn.set_progress_handler(progress,100)
        try:
            target=expected(data,variant)
            for reverse in (False,True):
                conn.set_authorizer(None)
                conn.execute("PRAGMA reverse_unordered_selects="+("ON" if reverse else "OFF"))
                read_tables.clear()
                budget[0]=100
                conn.set_authorizer(auth)
                cur=conn.execute(sql)
                rows=cur.fetchmany(100)
                if len(rows)>=100 or read_tables!={"students","scores"}:
                    return None
                if rows!=target:
                    return False
            return True
        except sqlite3.Error:
            return None
    finally:
        conn.close()

def grade(sql,task):
    if not isinstance(sql,str) or not sql.strip() or len(sql)>MAX_SQL:
        raise ValueError("SQL must be 1–2000 characters")
    if not sql.lstrip().split(None,1)[0].upper()=="SELECT":
        return {"passed":None,"evidence":"unsupported-sql","note":"SELECT 공통 SQL만 지원; Access 문법은 별도 확인."}
    # Visible data, seeded variations and fixed boundary/key challenges.
    datasets=[fixture(task["seed"]+offset) for offset in (0,101,503)]+challenge_fixtures()
    if task["variant"] in TOPIC_VARIANTS[INTEGRATED_TOPIC]:
        # All-missing group, exact threshold, tie and single-row group.
        datasets += [
            {"Students":[(1,"가","A"),(2,"나","A"),(3,"다","B"),(4,"라","B"),(5,"마","C"),(6,"바","D")],
             "Scores":[(1,60),(2,90),(3,59),(4,75),(6,99)]},
            {"Students":[(11,"가","B"),(12,"나","B"),(21,"다","A"),(22,"라","A"),(31,"마","C"),(32,"바","C")],
             "Scores":[(11,75),(12,75),(21,60),(22,90),(31,74)]}
        ]
    if task["variant"]==7:
        # Distinguish a stored NULL score from a missing score row.
        # Keep the fixture count stable and leave other variants unchanged.
        datasets[-1]={"Students":[(11,"가","B"),(12,"나","B"),(21,"다","A"),(22,"라","A"),(31,"마","C"),(32,"바","C")],
                      "Scores":[(11,75),(12,75),(21,60),(22,90),(31,None)]}
    if task["variant"]==9:
        # COUNT(*) is not COUNT(Score). Include a zero score, one valid
        # score plus a stored NULL, an all-NULL group, a missing score row,
        # and a tie in aggregate SUM order. Keep earlier challenges intact.
        datasets.append({
            "Students":[(1,"가","A"),(2,"나","A"),(3,"다","A"),
                        (4,"라","B"),(5,"마","B"),(6,"바","C"),(7,"사","C"),
                        (8,"아","D"),(9,"자","D"),(10,"차","E"),(11,"카","E")],
            "Scores":[(1,0),(2,90),(3,None),(4,75),(5,None),(6,None),
                      (7,None),(8,80),(10,45),(11,45)]
        })
    checks=[evaluate_one(sql,data,task["variant"]) for data in datasets]
    if None in checks:
        return {"passed":None,"evidence":"unsupported-sql","note":"지원하지 않는 문법 또는 안전 제한; 실제 Access에서 확인 필요."}
    return {"passed":all(checks),"evidence":"portable-common-sql",
            "fixtures_passed":sum(checks),"fixtures_total":len(checks),
            "native_access_verified":False,"note":"공통 SQL 결과만 검사; 실제 Access 파일·쿼리 속성은 미검증."}
