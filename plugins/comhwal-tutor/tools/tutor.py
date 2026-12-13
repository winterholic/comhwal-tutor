"""Local prototype CLI. No network access and no official exam scoring."""
import argparse
import json
import os
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import excel_practice as xp
from learning_plan import recommend
import access_lab as al
import mock_exam as me
import practical_exam as pe
from calendar_plan import settings,make_plan
import guided_excel as ge
from review_schedule import update as update_review
from learning_report import build_report
from concept_progress import summarize, focus

ROOT = Path(__file__).resolve().parents[1]
KST = timezone(timedelta(hours=9))

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def today():
    return datetime.now(KST).date()

def curriculum():
    return load_json(ROOT / "knowledge" / "curriculum.json")

def edition_for(exam_date):
    day = date.fromisoformat(exam_date)
    for edition in curriculum()["editions"]:
        if date.fromisoformat(edition["from"]) <= day <= date.fromisoformat(edition["to"]):
            return edition["id"]
    raise ValueError("Unsupported exam edition; verify official criteria first")

def eligible(state):
    profile = state["profile"]
    return [t for t in curriculum()["topics"] if profile["grade"] in t["grades"]
            and (profile["phase"] == "both" or profile["phase"] == t["phase"])]

class Tutor:
    def __init__(self, workspace):
        self.workspace = Path(workspace).expanduser().resolve()
        self.private = self.inside(".tutor")
        self.state_path = self.inside(".tutor/state.json")

    def inside(self, name):
        path = (self.workspace / name).resolve()
        if not path.is_relative_to(self.workspace):
            raise ValueError("Path escapes learner workspace")
        return path

    def read(self):
        if not self.state_path.exists():
            raise ValueError("Workspace not initialized")
        s = load_json(self.state_path)
        if s.get("schema") != 1:
            raise ValueError("Unsupported state version")
        return s

    def init(self, grade, phase, exam_date):
        if self.state_path.exists():
            raise ValueError("Workspace already initialized; use status")
        if grade not in (1, 2) or phase not in ("theory", "practical", "both"):
            raise ValueError("Invalid grade or phase")
        profile = dict(grade=grade, phase=phase, exam_date=exam_date,
                       edition=edition_for(exam_date))
        save_json(self.state_path, dict(schema=1, profile=profile, attempts=[], progress={}, pending=None))
        return self.status()

    def status(self):
        s = self.read()
        topics = eligible(s)
        progress = s["progress"]
        pending = s["pending"]
        quiz_topics={q["topic"] for q in load_json(ROOT/"knowledge/quiz.json")}
        return dict(profile=s["profile"], curriculum_status="provisional",
                    topics=[dict(t, progress=progress.get(t["id"], {})) for t in topics],
                    due=[t["id"] for t in topics if progress.get(t["id"], {}).get("due", "9999") <= today().isoformat()],
                    pending=self.public_task(pending) if pending else None,
                    available_practice=[t["id"] for t in topics if t["id"] in xp.TOPICS],
                    available_quiz=[t["id"] for t in topics if t["id"] in quiz_topics],
                    mastery_scope="sample-rubrics-only",
                    available_access_sql=[t["id"] for t in topics if t["id"]==al.TOPIC],
                    mock_history=[{k:v for k,v in m.items() if k!="missed"} for m in s.get("mock_history",[])],
                    practical_history=[{k:v for k,v in m.items() if k!="items"} for m in s.get("practical_history",[])],
                    guided_reports=[dict(id=k,topic=g["topic"],outcome=g.get("outcome"),day=g.get("day")) for k,g in s.get("guides",{}).items()],
                    attempts=len(s["attempts"]))

    def configure_study(self,minutes,weekdays):
        s=self.read()
        if s["pending"]:
            raise ValueError("Finish or abandon pending activity first")
        cfg=settings(minutes,weekdays)
        s["profile"]["study_preferences"]=cfg
        save_json(self.state_path,s)
        return self.study_plan()

    def study_plan(self):
        status=self.status()
        return make_plan(status,today().isoformat(),status["profile"].get("study_preferences"))

    def access_guide(self,topic):
        s=self.read()
        self.check_topic(s,topic)
        cards=load_json(ROOT/"knowledge/access-guides.json")
        card=next((c for c in cards if c["id"]==topic),None)
        if card is None:
            raise ValueError("No guided Access task for topic")
        ident=uuid.uuid4().hex
        path=self.inside("access-guides/"+ident)
        # Reuse synthetic CSV generator; remove unrelated query exercise instructions.
        al.build(path,1,int(ident,16))
        (path/"README.txt").write_text(card["title"]+"\n"+"\n".join(card["steps"])+"\n",encoding="utf-8-sig")
        self.register_guide(s,ident,topic,card)
        return dict(card,guide_id=ident,path=str(path),native_access_verified=False,graded=False,
                    note="수동 실습 가이드. 학생 파일은 자동 검사하지 않으며 숙련도에 반영하지 않음.")

    def excel_guide(self,topic):
        s=self.read()
        self.check_topic(s,topic)
        cards=load_json(ROOT/"knowledge/excel-guides.json")
        card=next((c for c in cards if c["id"]==topic),None)
        if card is None:
            raise ValueError("No guided Excel task for topic")
        ident=uuid.uuid4().hex
        path=self.inside("excel-guides/"+ident+".xlsx")
        result=ge.build(path,topic,int(ident,16),card)
        self.register_guide(s,ident,topic,card)
        return dict(result,guide_id=ident)

    def register_guide(self,state,ident,topic,card):
        state.setdefault("guides",{})[ident]=dict(topic=topic,check_count=len(card["checks"]),
                                                   issued=today().isoformat())
        save_json(self.state_path,state)

    def report_guide(self,guide_id,outcome,confirmed_checks):
        s=self.read()
        if s["pending"]:
            raise ValueError("Finish pending activity before recording guided practice")
        g=s.get("guides",{}).get(guide_id)
        if not g or "outcome" in g:
            raise ValueError("Unknown or already reported guide")
        if outcome not in ("completed","needs-help","not-completed"):
            raise ValueError("Unknown guide outcome")
        if not isinstance(confirmed_checks,list) or any(type(n) is not int or not 1<=n<=g["check_count"] for n in confirmed_checks):
            raise ValueError("Invalid checklist index")
        if len(set(confirmed_checks))!=len(confirmed_checks):
            raise ValueError("Duplicate checklist index")
        if outcome=="completed" and len(confirmed_checks)!=g["check_count"]:
            raise ValueError("Completed requires all checklist items confirmed by learner")
        g.update(outcome=outcome,confirmed_checks=sorted(confirmed_checks),day=today().isoformat())
        save_json(self.state_path,s)
        return dict(guide_id=guide_id,topic=g["topic"],outcome=outcome,
                    confirmed_checks=g["confirmed_checks"],evidence="learner-self-report",
                    graded=False,mastery_updated=False,native_office_verified=False)

    def learning_report(self):
        s=self.read()
        return build_report(s,eligible(s),today().isoformat())

    def next_activity(self):
        result=recommend(self.status(),today().isoformat())
        if result["action"]=="quiz":
            result["suggested_concept"]=focus(self.concept_status(),result["topic"])
        return result

    def concept_status(self):
        s=self.read()
        return summarize(s,load_json(ROOT/"knowledge/quiz.json"),load_json(ROOT/"knowledge/concepts.json"),
                         {t["id"] for t in eligible(s)})

    def lesson(self,concept):
        allowed={r["id"] for r in self.concept_status()}
        if concept not in allowed:
            raise ValueError("Concept outside selected grade/phase")
        s=self.read()
        if s["pending"] and s["pending"]["kind"] in ("mock","practical-mock"):
            raise ValueError("Finish diagnostic before loading teaching material")
        return next(c for c in load_json(ROOT/"knowledge/concepts.json") if c["id"]==concept)

    def public_task(self, task):
        if task["kind"]=="mock":
            return me.public(task,me.now())
        if task["kind"]=="practical-mock":
            return pe.public(task,self.inside,me.now())
        allowed = ("id", "topic", "kind", "question", "choices", "path", "note")
        return {k: task[k] for k in allowed if k in task}

    def check_topic(self, state, topic):
        if topic not in {t["id"] for t in eligible(state)}:
            raise ValueError("Topic outside selected grade/phase")
        if state["pending"]:
            raise ValueError("Submit or abandon current task before issuing another")

    def quiz(self, topic, concept=None):
        s = self.read()
        self.check_topic(s, topic)
        bank = [q for q in load_json(ROOT / "knowledge" / "quiz.json") if q["topic"] == topic]
        if concept is not None:
            bank=[q for q in bank if q.get("concept")==concept]
        if not bank:
            raise ValueError("No verified sample for topic/concept")
        last = {a["item"]: i for i, a in enumerate(s["attempts"])}
        q = min(bank, key=lambda q: last.get(q["id"], -1))
        task = dict(q, item=q["id"], id=uuid.uuid4().hex, kind="quiz")
        s["pending"] = task
        save_json(self.state_path, s)
        return self.public_task(task)

    def pending(self, state, task_id, kind):
        task = state["pending"]
        if not task or task["id"] != task_id or task["kind"] != kind:
            raise ValueError("No matching pending task")
        return task

    def record(self, state, task, passed, hints, evidence, feedback):
        if type(hints) is not int or hints < 0:
            raise ValueError("Hints must be nonnegative")
        p = state["progress"].setdefault(task["topic"], {"streak_items": [], "mastered": False})
        update_review(p,task["item"],passed,hints,today().isoformat())
        state["attempts"].append(dict(id=task["id"], item=task["item"], topic=task["topic"],
                                      passed=passed, hints=hints, evidence=evidence, day=today().isoformat()))
        state["pending"] = None
        save_json(self.state_path, state)
        return dict(passed=passed, evidence=evidence, feedback=feedback, progress=p, official_score=False)

    def submit_quiz(self, task_id, answer, hints):
        s = self.read()
        task = self.pending(s, task_id, "quiz")
        if not 1 <= answer <= len(task["choices"]):
            raise ValueError("Answer out of range")
        return self.record(s, task, answer == task["answer"], hints, "original-quiz-key", task["explanation"])

    def practice(self, topic):
        s = self.read()
        self.check_topic(s, topic)
        if topic not in xp.TOPICS:
            raise ValueError("No supported structural workbook rubric for this topic")
        last = {a["item"]: i for i,a in enumerate(s["attempts"])}
        def item(n):
            # Preserve item identity across the first prototype.
            return f"ref-{n}" if topic=="excel.references" else xp.item_id(topic,n)
        variant = min(xp.variants(topic),key=lambda n:last.get(item(n),-1))
        task_id = uuid.uuid4().hex
        path = self.inside("exercises/"+task_id+".xlsx")
        if path.exists():
            raise ValueError("Exercise path already exists")
        payload = xp.build(topic,variant,int(task_id,16),path)
        task = dict(id=task_id,item=item(variant),topic=topic,kind="excel",
                    path=str(path),variant=variant,**payload)
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    def demo(self, topic):
        s=self.read()
        self.check_topic(s,topic)
        if topic not in xp.TOPICS:
            raise ValueError("No supported demonstration")
        ident=uuid.uuid4().hex
        path=self.inside("demos/"+ident+".xlsx")
        if path.exists():
            raise ValueError("Demo path already exists")
        payload=xp.build(topic,1,int(ident,16),path,solved=True)
        return dict(kind="demo",topic=topic,path=str(path),question=payload["question"],
                    graded=False,note="시연용 예시. 학생 제출 파일 아님.")

    def submit_excel(self, task_id, hints):
        if type(hints) is not int or hints < 0:
            raise ValueError("Hints must be nonnegative")
        s=self.read()
        task=self.pending(s,task_id,"excel")
        path=self.inside("exercises/"+task_id+".xlsx")
        # Accept pending tasks generated by 0.1.0 without rewriting state.
        if "checks" not in task:
            checks=[]
            for cell,expected in task["formulas"].items():
                row=cell[1:]
                alternate=f"=C{row}*B{row}" if task["variant"]==1 else f"=C{row}*B{row}*(1-$F$2)"
                checks.append(dict(kind="formula",cell=cell,accepted=[expected,alternate]))
            task=dict(task,checks=checks)
        results=xp.inspect(path,task)
        feedback={"checks":results,"note":"파일 구조만 검사; 재계산 및 공식 점수 미검증"}
        if any(r["status"]=="unverified" for r in results):
            return dict(passed=None,evidence="unverified-alternative-formula",feedback=feedback,
                        pending=True,official_score=False)
        return self.record(s,task,all(r["status"]=="pass" for r in results),hints,
                           "limited-workbook-structure",feedback)

    def access_practice(self):
        s=self.read()
        self.check_topic(s,al.TOPIC)
        last={a["item"]:i for i,a in enumerate(s["attempts"])}
        variant=min(al.VARIANTS,key=lambda n:last.get(f"access-sql-{n}",-1))
        ident=uuid.uuid4().hex
        path=self.inside("access-exercises/"+ident)
        payload=al.build(path,variant,int(ident,16))
        task=dict(id=ident,kind="access-sql",topic=al.TOPIC,item=f"access-sql-{variant}",
                  path=str(path),**payload)
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    def submit_access_sql(self,task_id,sql,hints):
        if type(hints) is not int or hints<0:
            raise ValueError("Hints must be nonnegative")
        s=self.read()
        task=self.pending(s,task_id,"access-sql")
        result=al.grade(sql,task)
        if result["passed"] is None:
            return dict(result,pending=True,official_score=False)
        # Track portable SQL evidence separately: it is not native Access mastery.
        s["attempts"].append(dict(id=task_id,item=task["item"],topic=task["topic"],
                                  passed=result["passed"],hints=hints,evidence=result["evidence"],
                                  day=today().isoformat()))
        s["pending"]=None
        save_json(self.state_path,s)
        return dict(result,official_score=False,mastery_updated=False)

    def mock_start(self, mode="mini"):
        s=self.read()
        if s["profile"]["phase"]=="practical":
            raise ValueError("Theory diagnostic outside selected phase")
        if s["pending"]:
            raise ValueError("Submit or abandon current task before starting diagnostic")
        bank_file="assessment.json" if mode=="independent" else "quiz.json"
        task=me.create(s["profile"]["grade"],load_json(ROOT/"knowledge"/bank_file),uuid.uuid4().hex,me.now(),mode=mode)
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    def mock_answer(self,task_id,number,choice):
        s=self.read()
        task=self.pending(s,task_id,"mock")
        result=me.answer(task,number,choice,me.now())
        save_json(self.state_path,s)
        return result

    def mock_finish(self,task_id):
        s=self.read()
        task=self.pending(s,task_id,"mock")
        result=me.finish(task,me.now())
        s.setdefault("mock_history",[]).append(result)
        s["pending"]=None
        save_json(self.state_path,s)
        return result

    def practical_start(self):
        s=self.read()
        if s["profile"]["phase"]=="theory":
            raise ValueError("Practical diagnostic outside selected phase")
        if s["pending"]:
            raise ValueError("Finish or abandon current task first")
        task=pe.create(s["profile"]["grade"],uuid.uuid4().hex,self.inside,me.now)
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    def practical_submit(self,task_id,number):
        s=self.read()
        task=self.pending(s,task_id,"practical-mock")
        result=pe.submit(task,number,self.inside,me.now)
        save_json(self.state_path,s)
        return result

    def practical_finish(self,task_id):
        s=self.read()
        task=self.pending(s,task_id,"practical-mock")
        result=pe.finish(task,me.now())
        s.setdefault("practical_history",[]).append(result)
        s["pending"]=None
        save_json(self.state_path,s)
        return result

    def abandon(self, task_id):
        s = self.read()
        if not s["pending"] or s["pending"]["id"] != task_id:
            raise ValueError("No matching pending task")
        s["pending"] = None
        save_json(self.state_path, s)
        return {"abandoned": task_id, "graded": False}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workspace", required=True)
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--grade", type=int, choices=[1,2], required=True)
    init.add_argument("--phase", choices=["theory","practical","both"], required=True)
    init.add_argument("--exam-date", required=True)
    sub.add_parser("status")
    sub.add_parser("next")
    sub.add_parser("study-plan")
    cfg=sub.add_parser("configure-study")
    cfg.add_argument("--minutes",required=True,type=int)
    cfg.add_argument("--weekdays",required=True,nargs="+",type=int)
    sub.add_parser("access-guide").add_argument("--topic",required=True)
    sub.add_parser("excel-guide").add_argument("--topic",required=True)
    gr=sub.add_parser("report-guide")
    gr.add_argument("--id",required=True)
    gr.add_argument("--outcome",choices=("completed","needs-help","not-completed"),required=True)
    gr.add_argument("--checks",nargs="*",type=int,default=[])
    sub.add_parser("learning-report")
    sub.add_parser("practical-start")
    ps=sub.add_parser("practical-submit")
    ps.add_argument("--id",required=True)
    ps.add_argument("--number",required=True,type=int)
    sub.add_parser("practical-finish").add_argument("--id",required=True)
    sub.add_parser("access-practice")
    ac=sub.add_parser("submit-access-sql")
    ac.add_argument("--id",required=True)
    ac.add_argument("--sql",required=True)
    ac.add_argument("--hints",required=True,type=int)
    sub.add_parser("mock-start").add_argument("--mode",choices=("mini","extended","independent"),default="mini")
    sub.add_parser("concepts")
    sub.add_parser("lesson").add_argument("--concept",required=True)
    ma=sub.add_parser("mock-answer")
    ma.add_argument("--id",required=True)
    ma.add_argument("--number",required=True,type=int)
    ma.add_argument("--answer",required=True,type=int)
    sub.add_parser("mock-finish").add_argument("--id",required=True)
    for name in ("quiz", "practice", "demo"):
        cmd=sub.add_parser(name)
        cmd.add_argument("--topic", required=True)
        if name=="quiz":
            cmd.add_argument("--concept")
    for name in ("submit-quiz", "submit-excel"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--id", required=True)
        cmd.add_argument("--hints", required=True, type=int)
        if name == "submit-quiz":
            cmd.add_argument("--answer", required=True, type=int)
    sub.add_parser("abandon").add_argument("--id", required=True)
    a = p.parse_args()
    try:
        t = Tutor(a.workspace)
        if a.command == "init":
            out = t.init(a.grade, a.phase, a.exam_date)
        elif a.command == "status":
            out = t.status()
        elif a.command == "study-plan":
            out=t.study_plan()
        elif a.command == "configure-study":
            out=t.configure_study(a.minutes,a.weekdays)
        elif a.command == "report-guide":
            out=t.report_guide(a.id,a.outcome,a.checks)
        elif a.command == "learning-report":
            out=t.learning_report()
        elif a.command == "excel-guide":
            out=t.excel_guide(a.topic)
        elif a.command == "access-guide":
            out=t.access_guide(a.topic)
        elif a.command == "next":
            out = t.next_activity()
        elif a.command == "practical-start":
            out=t.practical_start()
        elif a.command == "practical-submit":
            out=t.practical_submit(a.id,a.number)
        elif a.command == "practical-finish":
            out=t.practical_finish(a.id)
        elif a.command == "access-practice":
            out=t.access_practice()
        elif a.command == "submit-access-sql":
            out=t.submit_access_sql(a.id,a.sql,a.hints)
        elif a.command == "mock-start":
            out=t.mock_start(a.mode)
        elif a.command == "mock-answer":
            out=t.mock_answer(a.id,a.number,a.answer)
        elif a.command == "mock-finish":
            out=t.mock_finish(a.id)
        elif a.command == "concepts":
            out=t.concept_status()
        elif a.command == "lesson":
            out=t.lesson(a.concept)
        elif a.command == "quiz":
            out = t.quiz(a.topic,a.concept)
        elif a.command == "practice":
            out = t.practice(a.topic)
        elif a.command == "demo":
            out = t.demo(a.topic)
        elif a.command == "submit-quiz":
            out = t.submit_quiz(a.id, a.answer, a.hints)
        elif a.command == "submit-excel":
            out = t.submit_excel(a.id, a.hints)
        else:
            out = t.abandon(a.id)
        print(json.dumps(out, ensure_ascii=True))
        return 0
    except (ValueError, OSError, ImportError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=True), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
