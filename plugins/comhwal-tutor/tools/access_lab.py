"""Portable Access preparation: CSV imports + constrained relational SQL checks.
SQLite is used only for the common SQL subset, never as an Access emulator.
"""
import csv
import random
import sqlite3
from pathlib import Path

MAX_SQL=2000
TOPIC="access.query"

def fixture(seed):
    rng=random.Random(seed)
    students=[(i,f"학생{i}",rng.choice(("A","B","C"))) for i in range(1,9)]
    scores=[(i,rng.randint(40,99)) for i in range(1,8)]
    return {"Students":students,"Scores":scores}

def build(path,variant,seed):
    if variant not in (1,2):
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
    if variant==1:
        question=("Students와 Scores를 StudentID로 내부 조인하고 Score가 70 이상인 학생의 "
                  "StudentID, StudentName, Score를 이 순서로 조회하세요. StudentID 오름차순으로 정렬하세요.")
    else:
        question=("Students와 Scores를 StudentID로 내부 조인하고 ClassCode별 점수 합계를 "
                  "ClassCode, 합계 순서로 조회하세요. ClassCode 오름차순으로 정렬하세요.")
    (path/"README.txt").write_text(
        "Access 새 빈 데이터베이스를 만든 뒤 두 CSV를 각각 Students, Scores 테이블로 가져오세요.\n"
        "첫 행은 필드명입니다. StudentID와 Score는 정수, StudentName과 ClassCode는 짧은 텍스트로 지정하세요.\n"
        "각 StudentID를 기본 키로 지정하고 Students의 StudentID와 Scores의 StudentID 관계를 확인하세요.\n"
        "쿼리 디자인/SQL 보기에서 문제를 푼 뒤 SELECT문을 제출하세요.\n"
        "이 연습의 자동 채점은 제한된 공통 SQL을 별도의 합성 데이터에서 검사하며 실제 Access 파일을 검사하지 않습니다.\n"
        +question+"\n",encoding="utf-8-sig")
    return dict(question=question,variant=variant,seed=seed,
                note="Access 가져오기용 CSV; ACCDB 생성 및 실제 Access 검증은 별도.")

def expected(data,variant):
    students={row[0]:row for row in data["Students"]}
    if variant==1:
        return [(i,students[i][1],v) for i,v in data["Scores"] if v>=70]
    totals={}
    for i,v in data["Scores"]:
        cls=students[i][2]
        totals[cls]=totals.get(cls,0)+v
    return sorted(totals.items())

def evaluate_one(sql,data,variant):
    conn=sqlite3.connect(":memory:")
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
            if action==sqlite3.SQLITE_READ and db=="main" and (a or "").lower() in allowed:
                if (b or "").lower() in allowed[a.lower()] or b=="":
                    read_tables.add(a.lower())
                    return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_FUNCTION and (b or "").lower() in {"sum","count","avg","min","max"}:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        conn.set_authorizer(auth)
        budget=[100]
        def progress():
            budget[0]-=1
            return int(budget[0]<=0)
        conn.set_progress_handler(progress,100)
        try:
            cur=conn.execute(sql)
            rows=cur.fetchmany(100)
            if len(rows)>=100 or read_tables!={"students","scores"}:
                return None
            return rows==expected(data,variant)
        except sqlite3.Error:
            return None
    finally:
        conn.close()

def grade(sql,task):
    if not isinstance(sql,str) or not sql.strip() or len(sql)>MAX_SQL:
        raise ValueError("SQL must be 1–2000 characters")
    if not sql.lstrip().upper().startswith("SELECT "):
        return {"passed":None,"evidence":"unsupported-sql","note":"SELECT 공통 SQL만 지원; Access 문법은 별도 확인."}
    # Check the visible data plus two hidden, deterministic variations.
    checks=[evaluate_one(sql,fixture(task["seed"]+offset),task["variant"])
            for offset in (0,101,503)]
    if None in checks:
        return {"passed":None,"evidence":"unsupported-sql","note":"지원하지 않는 문법 또는 안전 제한; 실제 Access에서 확인 필요."}
    return {"passed":all(checks),"evidence":"portable-common-sql",
            "fixtures_passed":sum(checks),"fixtures_total":len(checks),
            "native_access_verified":False,"note":"공통 SQL 결과만 검사; 실제 Access 파일·쿼리 속성은 미검증."}
