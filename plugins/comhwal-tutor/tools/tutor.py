"""Local prototype CLI. No network access and no official exam scoring."""
import argparse
import json
import os
import random
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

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
        return dict(profile=s["profile"], curriculum_status="provisional",
                    topics=[dict(t, progress=progress.get(t["id"], {})) for t in topics],
                    due=[t["id"] for t in topics if progress.get(t["id"], {}).get("due", "9999") <= today().isoformat()],
                    pending=self.public_task(pending) if pending else None,
                    attempts=len(s["attempts"]))

    def public_task(self, task):
        allowed = ("id", "topic", "kind", "question", "choices", "path")
        return {k: task[k] for k in allowed if k in task}

    def check_topic(self, state, topic):
        if topic not in {t["id"] for t in eligible(state)}:
            raise ValueError("Topic outside selected grade/phase")
        if state["pending"]:
            raise ValueError("Submit or abandon current task before issuing another")

    def quiz(self, topic):
        s = self.read()
        self.check_topic(s, topic)
        bank = [q for q in load_json(ROOT / "knowledge" / "quiz.json") if q["topic"] == topic]
        if not bank:
            raise ValueError("No verified sample for topic")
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
        if passed and hints == 0:
            if task["item"] not in p["streak_items"]:
                p["streak_items"].append(task["item"])
        else:
            p["streak_items"] = []
        p["mastered"] = len(p["streak_items"]) >= 2
        p["due"] = (today() + timedelta(days=3 if p["mastered"] else 1)).isoformat()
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
        from openpyxl import Workbook
        s = self.read()
        self.check_topic(s, topic)
        if topic != "excel.references":
            raise ValueError("No supported structural workbook rubric for this topic")
        # Two different reference structures. Repeating a variant cannot increase mastery.
        last = {a["item"]: i for i, a in enumerate(s["attempts"])}
        variant = min((1, 2), key=lambda n: last.get(f"ref-{n}", -1))
        task_id = uuid.uuid4().hex
        path = self.inside("exercises/" + task_id + ".xlsx")
        path.parent.mkdir(parents=True, exist_ok=True)
        wb = Workbook()
        ws = wb.active
        ws.title = "실습"
        rng = random.Random(int(task_id, 16))
        ws.append(["상품", "수량", "단가", "합계"])
        for idx in range(3):
            ws.append(["상품" + str(idx+1), rng.randint(1, 9), rng.randint(10, 100)*100, None])
        if variant == 1:
            question = "D2:D4에 각 행의 수량 × 단가를 셀 참조 수식으로 계산하세요."
            formulas = {f"D{i}": f"=B{i}*C{i}" for i in range(2,5)}
        else:
            ws["F1"] = "할인율"
            ws["F2"] = 0.1
            question = "D2:D4에 수량 × 단가 × (1-할인율)을 계산하세요. F2는 절대 참조로 고정하세요."
            formulas = {f"D{i}": f"=B{i}*C{i}*(1-$F$2)" for i in range(2,5)}
        inputs = {cell.coordinate:cell.value for row in ws.iter_rows() for cell in row if cell.value is not None}
        wb.save(path)
        wb.close()
        task = dict(id=task_id, item=f"ref-{variant}", topic=topic, kind="excel", path=str(path),
                    question=question, formulas=formulas, inputs=inputs, variant=variant)
        s["pending"] = task
        save_json(self.state_path, s)
        return self.public_task(task)

    def submit_excel(self, task_id, hints):
        from openpyxl import load_workbook
        s = self.read()
        task = self.pending(s, task_id, "excel")
        path = self.inside("exercises/" + task_id + ".xlsx")
        if not path.is_file():
            raise ValueError("Workbook missing")
        wb = load_workbook(path, read_only=True, data_only=False)
        try:
            if "실습" not in wb.sheetnames:
                raise ValueError("Practice sheet missing")
            ws = wb["실습"]
            if any(ws[cell].value != val for cell, val in task["inputs"].items()):
                raise ValueError("Original input cells changed; restore before grading")
            results = {}
            for cell, expected in task["formulas"].items():
                row = cell[1:]
                variants = {expected.upper()}
                if task["variant"] == 1:
                    variants.add(f"=C{row}*B{row}")
                else:
                    variants.add(f"=C{row}*B{row}*(1-$F$2)")
                actual = ws[cell].value
                results[cell] = isinstance(actual, str) and actual.upper().replace(" ", "") in variants
        finally:
            wb.close()
        # A structural mismatch is not proof that an alternative formula is mathematically wrong.
        return self.record(s, task, all(results.values()), hints, "limited-formula-structure",
                           {"cells": results, "note": "지원 수식 패턴만 검사; 다른 정답 가능, 재계산/공식 점수 미검증"})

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
    for name in ("quiz", "practice"):
        sub.add_parser(name).add_argument("--topic", required=True)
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
        elif a.command == "quiz":
            out = t.quiz(a.topic)
        elif a.command == "practice":
            out = t.practice(a.topic)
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
