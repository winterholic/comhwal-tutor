"""Local prototype CLI. No network access and no official exam scoring."""
import argparse
import json
import random
import os
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import excel_practice as xp
from learning_plan import recommend,PREREQUISITES
from study_budget import focus_row as budget_focus_row,theory_work
from study_budget import policy as budget_policy,restrict as budget_restrict,focus_rows as budget_focus_rows
import practical_skills as ps
import practical_review as pr
import theory_practice as tp
import access_lab as al
import mock_exam as me
import practical_exam as pe
from calendar_plan import settings,make_plan
import guided_excel as ge
from review_schedule import update as update_review
from learning_report import build_report
from workspace_lock import WorkspaceLock, locked
import state_backup as sb
from concept_progress import summarize, focus, available_rows, retry_paused, daily_review_activity
import context_view as cv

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

def edition_items(items,state):
    edition=state['profile']['edition']
    return [item for item in items if edition in item.get('editions',[edition])]

def theory_cards():
    return (load_json(ROOT/"knowledge/concepts.json")+load_json(ROOT/"knowledge/theory-expansion-concepts.json")
            +load_json(ROOT/"knowledge/theory-detail-concepts.json"))


def study_questions():
    return (load_json(ROOT/"knowledge/quiz.json")+load_json(ROOT/"knowledge/application-quiz.json")
            +load_json(ROOT/"knowledge/theory-expansion-quiz.json")
            +load_json(ROOT/"knowledge/theory-contrast-quiz.json")
            +load_json(ROOT/"knowledge/theory-detail-quiz.json")
            +load_json(ROOT/"knowledge/revision-2027-quiz.json"))


def eligible(state):
    profile = state["profile"]
    return [t for t in curriculum()["topics"] if profile["grade"] in t["grades"]
            and (profile["phase"] == "both" or profile["phase"] == t["phase"])]

class Tutor:
    def __init__(self, workspace):
        self.workspace = Path(workspace).expanduser().resolve()
        self.private = self.inside(".tutor")
        self.state_path = self.inside(".tutor/state.json")
        self.lock=WorkspaceLock(self.inside(".tutor/workspace.lock"))

    def inside(self, name):
        path = (self.workspace / name).resolve()
        if not path.is_relative_to(self.workspace):
            raise ValueError("Path escapes learner workspace")
        return path

    @locked
    def read(self):
        if not self.state_path.exists():
            raise ValueError("Workspace not initialized")
        s = load_json(self.state_path)
        if s.get("schema") != 1:
            raise ValueError("Unsupported state version")
        return s

    @locked
    def init(self, grade, phase, exam_date):
        if self.state_path.exists():
            raise ValueError("Workspace already initialized; use status")
        if type(grade) is not int or grade not in (1, 2) or phase not in ("theory", "practical", "both") or not isinstance(exam_date,str):
            raise ValueError("Invalid grade or phase")
        profile = dict(grade=grade, phase=phase, exam_date=exam_date,
                       edition=edition_for(exam_date))
        save_json(self.state_path, dict(schema=1, profile=profile, attempts=[], progress={}, pending=None))
        return self.status()

    @locked
    def status(self,compact=False):
        return self._status_view(self.read(),compact)

    def _status_view(self,s,compact=False,concept_rows=None):
        topics = eligible(s)
        progress = s["progress"]
        pending = s["pending"]
        quiz_topics={q["topic"] for q in edition_items(load_json(ROOT/"knowledge/quiz.json"),s)}
        result=dict(profile=s["profile"], curriculum_status="provisional",
                    topics=[dict(t, progress=cv.progress_view(progress.get(t["id"], {})) if compact else progress.get(t["id"], {})) for t in topics],
                    due=[t["id"] for t in topics if progress.get(t["id"], {}).get("due", "9999") <= today().isoformat()],
                    pending=self.public_task(pending) if pending else None,
                    available_practice=[t["id"] for t in topics if t["id"] in xp.TOPICS],
                    available_quiz=[t["id"] for t in topics if t["id"] in quiz_topics],
                    mastery_scope="sample-rubrics-only",
                    available_access_sql=[t["id"] for t in topics if t["id"] in al.TOPIC_VARIANTS],
                    portable_independent_topics=sorted({a["topic"] for a in s["attempts"] if a["evidence"]=="portable-common-sql" and a["passed"] and a["hints"]==0}),
                    unreported_guides=cv.unreported_guides(s),
                    attempts=len(s["attempts"]))
        if result["available_quiz"] and (not pending or s["profile"].get("study_preferences")):
            concepts=self._concept_view(s) if concept_rows is None else concept_rows
            current=today().isoformat()
            dated=[r for r in concepts if r.get("review_due")]
            due_concepts=[r for r in dated if r["review_due"]<=current]
            result["due"]=[t for t in result["due"] if t not in result["available_quiz"]]
            result["due"]=sorted(set(result["due"])|{r["topic"] for r in due_concepts})
            result["concept_review"]=dict(scheduled=len(dated),due=len(due_concepts),
                overdue=sum(r["review_due"]<current for r in due_concepts),
                due_today=sum(r["review_due"]==current for r in due_concepts),
                weak_due=sum(bool(r.get("needs_review")) for r in due_concepts),
                next_due=min((r["review_due"] for r in dated),default=None),
                today=daily_review_activity(concepts,current))
            if s["profile"].get("study_preferences"):
                result["theory_work"]=theory_work(concepts)
        if result["available_practice"]:
            families=ps.evidence(s,set(result["available_practice"]))
            focused_families=ps.retained(families,True)
            result["workbook_work"]={t:dict(total=sum(r["topic"]==t for r in families),
                remaining=sum(r["topic"]==t and not r["independent_pass"] for r in families),
                focused_remaining=sum(r["topic"]==t and not r["independent_pass"] for r in focused_families))
                for t in sorted({r["topic"] for r in families})}
            weak=sorted({r["topic"] for r in families if r["observed"] and not r["independent_pass"]})
            if weak:
                result["workbook_weak_topics"]=weak
        if result["available_access_sql"]:
            portable_rows=al.variant_evidence(s,set(result["available_access_sql"]))
            result["portable_work"]={t:dict(total=sum(r["topic"]==t for r in portable_rows),
                remaining=sum(r["topic"]==t and not r["independent_pass"] for r in portable_rows))
                for t in result["available_access_sql"]}
            result["portable_focused_remaining"]={t:sum(r["topic"]==t and not r["independent_pass"] and (r["core"] or r["observed"]) for r in portable_rows)
                for t in result["available_access_sql"]}
            weak=sorted({r["topic"] for r in portable_rows if r["observed"] and not r["independent_pass"]})
            if weak:
                result["portable_weak_topics"]=weak
        allowed={t["id"] for t in topics}
        paused=pr.paused_topics(s,today().isoformat(),allowed)
        if paused:
            result["paused_practical_topics"]=paused
        review=pr.outstanding(s,allowed)
        if review:
            result["practical_review_topics"]=sorted({r["topic"] for r in review})
        if not pending:
            bridge=tp.outstanding(s,allowed)
            ready=[r for r in bridge if r["ready"]]
            if ready:
                result["theory_practice_topics"]=sorted({r["topic"] for r in ready})
                active=[r for r in ready if r["topic"] not in paused]
                if active:
                    result["next_theory_practice"]=active[0]
        if compact:
            result.update(cv.recent_history(s))
            result["study_activity"]=cv.session_summary(s,today().isoformat(),allowed)
        else:
            result.update(mock_history=[{k:v for k,v in m.items() if k!="missed"} for m in s.get("mock_history",[])],
                          practical_history=[{k:v for k,v in m.items() if k!="items"} for m in s.get("practical_history",[])],
                          guided_reports=[dict(id=k,topic=g["topic"],outcome=g.get("outcome"),day=g.get("day")) for k,g in s.get("guides",{}).items()])
        return result

    @locked
    def assessment_review(self,assessment_id,offset=0,limit=5):
        return cv.review_page(self.read(),assessment_id,offset,limit)

    @locked
    def configure_study(self,minutes,weekdays):
        s=self.read()
        if s["pending"]:
            raise ValueError("Finish or abandon pending activity first")
        cfg=settings(minutes,weekdays)
        s["profile"]["study_preferences"]=cfg
        save_json(self.state_path,s)
        return self.study_plan()

    @locked
    def study_plan(self):
        status=self.status(compact=True)
        return make_plan(status,today().isoformat(),status["profile"].get("study_preferences"))

    @locked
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
        if topic in al.GUIDED_QUERY_TOPICS:
            al.build_guided_query(path,card)
        elif topic in al.GUIDED_OBJECT_TOPICS:
            al.build_guided_object(path,card)
        else:
            al.build(path,1,int(ident,16))
            (path/"README.txt").write_text(card["title"]+"\n"+"\n".join(card["steps"])+"\n",encoding="utf-8-sig")
        self.register_guide(s,ident,topic,card)
        return dict(card,guide_id=ident,path=str(path),native_access_verified=False,graded=False,
                    note="수동 실습 가이드. 학생 파일은 자동 검사하지 않으며 숙련도에 반영하지 않음.")

    @locked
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
                                                   issued=today().isoformat(),card=card)
        save_json(self.state_path,state)

    def _guide_context(self,s,guide_id):
        if not isinstance(guide_id,str) or not sb.ID.fullmatch(guide_id):
            raise ValueError("Invalid guide ID")
        g=s.get("guides",{}).get(guide_id)
        if not g or "outcome" in g:
            raise ValueError("Unknown or already reported guide")
        topic=g["topic"]
        self.check_topic(s,topic)
        access=topic.startswith("access.")
        source="access-guides.json" if access else "excel-guides.json"
        card=g.get("card") or next((c for c in load_json(ROOT/"knowledge"/source) if c["id"]==topic),None)
        if card is None or card["id"]!=topic or len(card["checks"])!=g["check_count"]:
            raise ValueError("Guide version unavailable; generate a new guide")
        path=self.inside(("access-guides/" if access else "excel-guides/")+guide_id+("" if access else ".xlsx"))
        if not (path.is_dir() if access else path.is_file()):
            raise ValueError("Guide artifact missing; generate a new guide")
        return g,card,path

    @locked
    def resume_guide(self,guide_id):
        from guide_coaching import checkpoint
        s=self.read()
        g,card,path=self._guide_context(s,guide_id)
        return dict(card,guide_id=guide_id,path=str(path),graded=False,
                    checkpoint=checkpoint(g,card["checks"]),
                    native_office_verified=False,note="기존 수동 실습 재개. 자동 검증 및 숙련도 갱신 없음.")

    @locked
    def guide_coach(self,guide_id,confirmed_checks=None,check=None):
        from guide_coaching import checkpoint
        s=self.read()
        g,card,_=self._guide_context(s,guide_id)
        result=checkpoint(g,card["checks"],confirmed_checks,check)
        if confirmed_checks is not None and g.get("checkpoint_checks",[])!=result["confirmed_checks"]:
            g["checkpoint_checks"]=result["confirmed_checks"]
            save_json(self.state_path,s)
        return dict(result,guide_id=guide_id,topic=g["topic"])

    @locked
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

    @locked
    def learning_report(self):
        s=self.read()
        if s["pending"] and s["pending"]["kind"] in ("mock","practical-mock"):
            raise ValueError("Finish current assessment before reviewing learning history")
        return build_report(s,eligible(s),today().isoformat(),self._concept_view(s) if s["profile"]["phase"]!="practical" else [])

    @locked
    def backup_state(self):
        s=self.read()
        data=sb.snapshot(s)
        path=self.inside(".tutor/backups/"+data["id"]+".json")
        if path.exists():
            raise ValueError("Snapshot ID collision")
        save_json(path,data)
        return sb.metadata(data)

    @locked
    def list_backups(self):
        directory=self.inside(".tutor/backups")
        rows=[]
        if directory.is_dir():
            for path in sorted(directory.glob("*.json")):
                if not sb.ID.fullmatch(path.stem):
                    continue
                try:
                    rows.append(sb.metadata(sb.load(self.inside(".tutor/backups/"+path.name),path.stem)))
                except (ValueError,OSError,KeyError,TypeError):
                    rows.append(dict(id=path.stem,invalid=True))
        return dict(backups=rows,state_only=True)

    @locked
    def restore_state(self,ident,confirm):
        if confirm is not True:
            raise ValueError("Explicit restore confirmation required")
        if not isinstance(ident,str) or not sb.ID.fullmatch(ident):
            raise ValueError("Invalid snapshot ID")
        data=sb.load(self.inside(".tutor/backups/"+ident+".json"),ident)
        restored=data["state"]
        p=restored["profile"]
        if edition_for(p["exam_date"])!=p["edition"]:
            raise ValueError("Snapshot exam edition mismatch")
        preserved=None
        if self.state_path.exists():
            raw=self.state_path.read_bytes()
            if len(raw)>sb.MAX_STATE_BYTES*2:
                raise ValueError("Current state too large; preserve it manually first")
            try:
                current=self.read()
            except (ValueError,UnicodeError):
                current=None
            if current is not None:
                if current["pending"] is not None:
                    raise ValueError("Finish or abandon current activity before restore")
                if any(current["profile"].get(k)!=p.get(k) for k in ("grade","phase","exam_date","edition")):
                    raise ValueError("Snapshot belongs to a different profile")
            # Preserve exact prior bytes, even if invalid JSON. Never delete on failure.
            preserved=self.inside(".tutor/recovery/"+uuid.uuid4().hex+".json")
            preserved.parent.mkdir(parents=True,exist_ok=True)
            with preserved.open("xb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
        save_json(self.state_path,restored)
        return dict(restored=ident,prior_state_preserved=preserved is not None,
                    state_only=True,files_restored=False,official_readiness=False)

    @locked
    def next_activity(self):
        s=self.read()
        raw_rows=self._concept_view(s) if s["profile"]["phase"]!="practical" and (not s["pending"] or s["profile"].get("study_preferences")) else []
        status=self._status_view(s,compact=True,concept_rows=raw_rows)
        rows=raw_rows if not status["pending"] else []
        day=today().isoformat()
        budget=budget_policy(status,day,PREREQUISITES)
        rows=budget_focus_rows(rows,budget)
        view=budget_restrict(status,budget)
        practical_rows=ps.evidence(s,set(view["available_practice"])) if not status["pending"] else []
        portable_rows=al.variant_evidence(s,set(view["available_access_sql"])) if not status["pending"] else []
        if budget["mode"]=="focused":
            portable_rows=[r for r in portable_rows if r["core"] or r["observed"]]
            practical_rows=ps.retained(practical_rows,True)
        result=recommend(view,day,rows,practical_rows,portable_rows)
        # A completed assessment is explicit exposure to the failed template.
        # Offer targeted review without requiring all normal prerequisites first.
        if not status["pending"]:
            paused=set(status.get("paused_practical_topics",[]))
            review=pr.outstanding(s,(set(view["available_practice"])|set(view["available_access_sql"]))-paused)
            if review:
                r=review[0]
                result=dict(action="practice" if r["topic"] in view["available_practice"] else "access-practice",
                            topic=r["topic"],reason="practical-diagnostic-review",
                            suggested_variant=r["variant"],assessment_id=r["assessment_id"],
                            failed_check_kinds=r.get("failed_check_kinds",[]),
                            manual_topics=result["manual_topics"])
            elif status.get("next_theory_practice") and result.get("reason") not in ("coverage-diagnostic-review","concept-due-review"):
                r=status["next_theory_practice"]
                if r["topic"] in set(view["available_practice"])|set(view["available_access_sql"]):
                    result=dict(action="practice" if r["topic"] in view["available_practice"] else "access-practice",
                                topic=r["topic"],reason="theory-to-practice-transfer",
                                source_concept=r["concept"],connection=r["connection"],
                                suggested_variant=r["variant"],manual_topics=result["manual_topics"])
        if result["action"]=="practice":
            selected=pr.select(s,result["topic"])
            if selected is None:
                selected=tp.select(s,result["topic"],{t["id"] for t in eligible(s)})
            if selected is None:
                selected=ps.select_variant(s,result["topic"],xp.variants(result["topic"]),focused=budget["mode"]=="focused")
            card=ps.card_for(result["topic"],selected)
            if card:
                result["suggested_practical_skill"]=card["id"]
        if result["action"]=="access-practice" and "suggested_variant" not in result:
            result["suggested_variant"]=al.select_variant(s,result["topic"],budget["mode"]=="focused")
        if budget["mode"]!="unconfigured":
            result["study_budget"]=budget
            if result["action"]=="rest" and (budget["deferred_topics"] or budget.get("deferred_practical_units",0)) and result.get("reason") not in ("concept-retry-paused","practical-retry-paused"):
                result["reason"]="budget-limited-review"
        if result["action"]=="quiz" and "suggested_concept" not in result:
            result["suggested_concept"]=focus(available_rows(rows,day),result["topic"],due_review=result.get("reason")=="due-review")
        if result["action"]=="quiz" and result.get("suggested_concept"):
            selected_row=next(r for r in rows if r["id"]==result["suggested_concept"])
            result.setdefault("suggested_difficulty",selected_row["suggested_difficulty"])
            if selected_row.get("basic_deferred_by_coverage"):
                result["basic_deferred_by_coverage"]=True
            if selected_row.get("recent_choice_feedback"):
                result["recent_choice_feedback"]=selected_row["recent_choice_feedback"]
        if not status["pending"]:
            if status.get("paused_practical_topics"):
                result["paused_practical_topics"]=status["paused_practical_topics"]
            paused=[r["id"] for r in rows if retry_paused(r,day)]
            if paused:
                result.update(paused_concept_count=len(paused),paused_concepts=paused[:10])
        return result

    @locked
    def concept_status(self):
        return self._concept_view(self.read())

    def _concept_view(self,s):
        return summarize(s,edition_items(study_questions(),s),edition_items(theory_cards(),s),
                         {t["id"] for t in eligible(s)})

    @locked
    def lesson(self,concept):
        s=self.read()
        allowed={r["id"] for r in self._concept_view(s)}
        if concept not in allowed:
            raise ValueError("Concept outside selected grade/phase")
        if s["pending"] and s["pending"]["kind"] in ("mock","practical-mock"):
            raise ValueError("Finish diagnostic before loading teaching material")
        card=next(c for c in theory_cards() if c["id"]==concept)
        if s["profile"]["edition"]=="2027-2029":
            supplement=load_json(ROOT/"knowledge/revision-2027-lessons.json")
            sections=supplement["lessons"].get(concept)
            if sections:
                card=dict(card,edition_supplement=sections,
                          supplement_scope_status=supplement["scope_status"])
        return card

    @locked
    def hint(self,task_id,level):
        from teaching_support import scaffold
        s=self.read()
        task=s["pending"]
        if not task or task["id"]!=task_id:
            raise ValueError("No matching pending task")
        before=task.get("hint_level",0)
        result=scaffold(task,level)
        if task["hint_level"]!=before:
            save_json(self.state_path,s)
        return result

    def public_task(self, task):
        if task["kind"]=="mock":
            return me.public(task,me.now())
        if task["kind"]=="practical-mock":
            return pe.public(task,self.inside,me.now())
        allowed = ("id", "topic", "kind", "question", "choices", "path", "note", "difficulty", "skill_id", "hint_level")
        return {k: task[k] for k in allowed if k in task}

    def check_topic(self, state, topic):
        if topic not in {t["id"] for t in eligible(state)}:
            raise ValueError("Topic outside selected grade/phase")
        if state["pending"]:
            raise ValueError("Submit or abandon current task before issuing another")

    @locked
    def quiz(self, topic, concept=None, difficulty="basic"):
        s = self.read()
        self.check_topic(s, topic)
        if difficulty not in ("basic","applied","reasoning","auto"):
            raise ValueError("Unknown learning difficulty")
        if difficulty=="auto":
            if concept is None:
                raise ValueError("Auto difficulty requires a concept")
            rows=self._concept_view(s)
            row=next((r for r in rows if r["id"]==concept and r["topic"]==topic),None)
            if row is None:
                raise ValueError("No verified sample for topic/concept")
            if s["profile"].get("study_preferences"):
                budget=budget_policy(self._status_view(s,compact=True,concept_rows=rows),today().isoformat(),PREREQUISITES)
                row=budget_focus_row(row,budget)
            difficulty=row["suggested_difficulty"]
        bank = [q for q in edition_items(study_questions(),s) if q["topic"] == topic and q.get("difficulty","basic")==difficulty]
        if concept is not None:
            bank=[q for q in bank if q.get("concept")==concept]
        if not bank:
            raise ValueError("No verified sample for topic/concept")
        last = {a["item"]: i for i, a in enumerate(s["attempts"])}
        # On a concept-specific retry, prefer a fresh annotated alternative
        # over an equally fresh unannotated item. Do not repeat seen material
        # merely to obtain feedback, or change the requested difficulty.
        retry=False
        if concept is not None:
            concept_items={q["id"] for q in study_questions() if q["concept"]==concept}
            previous=next((a for a in reversed(s["attempts"])
                           if a["evidence"]=="original-quiz-key" and a["item"] in concept_items),None)
            retry=bool(previous and (not previous["passed"] or previous["hints"]>0))
        q = min(bank, key=lambda q: (last.get(q["id"], -1),
                       0 if retry and q.get("choice_feedback") else 1))
        ident=uuid.uuid4().hex
        order=list(range(len(q["choices"])))
        random.Random(int(ident,16)).shuffle(order)
        task = dict(q, item=q["id"], id=ident, kind="quiz", difficulty=difficulty,
                    choices=[q["choices"][i] for i in order],answer=order.index(q["answer"]-1)+1)
        if "choice_feedback" in q:
            task["choice_feedback"]=[q["choice_feedback"][i] for i in order]
        s["pending"] = task
        save_json(self.state_path, s)
        return self.public_task(task)

    def pending(self, state, task_id, kind):
        task = state["pending"]
        if not task or task["id"] != task_id or task["kind"] != kind:
            raise ValueError("No matching pending task")
        return task

    def record(self, state, task, passed, hints, evidence, feedback, choice_feedback=None):
        from teaching_support import effective_hints
        hints=effective_hints(task,hints)
        p = state["progress"].setdefault(task["topic"], {"streak_items": [], "mastered": False})
        update_review(p,task["item"],passed,hints,today().isoformat())
        attempt=dict(id=task["id"], item=task["item"], topic=task["topic"],
                     passed=passed, hints=hints, evidence=evidence, day=today().isoformat())
        if choice_feedback is not None:
            attempt["choice_feedback"]=choice_feedback
        state["attempts"].append(attempt)
        state["pending"] = None
        save_json(self.state_path, state)
        result=dict(passed=passed, evidence=evidence, feedback=feedback, progress=p, official_score=False,
                    hints=hints,independent=bool(passed and hints==0))
        if choice_feedback is not None:
            result["choice_feedback"]=choice_feedback
        return result

    @locked
    def submit_quiz(self, task_id, answer, hints):
        s = self.read()
        task = self.pending(s, task_id, "quiz")
        if type(answer) is not int or not 1 <= answer <= len(task["choices"]):
            raise ValueError("Answer out of range")
        passed=answer==task["answer"]
        choice_feedback=None if passed else task.get("choice_feedback",[None]*len(task["choices"]))[answer-1]
        return self.record(s,task,passed,hints,"original-quiz-key",task["explanation"],choice_feedback)

    def _focused_practice(self,s):
        return bool(s["profile"].get("study_preferences") and
            budget_policy(self._status_view(s,compact=True),today().isoformat(),PREREQUISITES)["mode"]=="focused")

    @locked
    def practice(self, topic):
        s = self.read()
        self.check_topic(s, topic)
        if topic not in xp.TOPICS:
            raise ValueError("No supported structural workbook rubric for this topic")
        last = {a["item"]: i for i,a in enumerate(s["attempts"])}
        def item(n):
            # Preserve item identity across the first prototype.
            return f"ref-{n}" if topic=="excel.references" else xp.item_id(topic,n)
        variant=pr.select(s,topic)
        if variant is None:
            variant=tp.select(s,topic,{t["id"] for t in eligible(s)})
        if variant is None:
            focused=self._focused_practice(s)
            variant=ps.choose(s,topic,xp.variants(topic),focused=focused)
        if variant is None:
            variant=min(xp.variants(topic),key=lambda n:last.get(item(n),-1))
        task_id = uuid.uuid4().hex
        path = self.inside("exercises/"+task_id+".xlsx")
        if path.exists():
            raise ValueError("Exercise path already exists")
        payload = xp.build(topic,variant,int(task_id,16),path)
        task = dict(id=task_id,item=item(variant),topic=topic,kind="excel",
                    path=str(path),variant=variant,**payload)
        card=ps.card_for(topic,variant)
        if card:
            task["skill_id"]=card["id"]
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    @locked
    def demo(self, topic):
        s=self.read()
        self.check_topic(s,topic)
        if topic not in xp.TOPICS:
            raise ValueError("No supported demonstration")
        ident=uuid.uuid4().hex
        path=self.inside("demos/"+ident+".xlsx")
        if path.exists():
            raise ValueError("Demo path already exists")
        variant=pr.select(s,topic)
        if variant is None:
            variant=tp.select(s,topic,{t["id"] for t in eligible(s)})
        if variant is None:
            variant=ps.select_variant(s,topic,xp.variants(topic),focused=self._focused_practice(s)) if ps.card_for(topic,1) else 1
        payload=xp.build(topic,variant,int(ident,16),path,solved=True)
        result=dict(kind="demo",topic=topic,path=str(path),question=payload["question"],
                    graded=False,note="시연용 예시. 학생 제출 파일 아님.")
        card=ps.card_for(topic,variant)
        if card:
            result["teaching"]={k:card[k] for k in ("id","title","principle","example","mistake")}
        return result

    @locked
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

    @locked
    def access_practice(self,topic=al.TOPIC):
        s=self.read()
        self.check_topic(s,topic)
        if topic not in al.TOPIC_VARIANTS:
            raise ValueError("No portable SQL rubric for topic")
        last={a["item"]:i for i,a in enumerate(s["attempts"])}
        variant=pr.select(s,topic)
        if variant is None:
            variant=tp.select(s,topic,{t["id"] for t in eligible(s)})
        if variant is None:
            budget=budget_policy(self._status_view(s,compact=True),today().isoformat(),PREREQUISITES) if s["profile"].get("study_preferences") else {"mode":"unconfigured"}
            variant=al.select_variant(s,topic,budget["mode"]=="focused")
        ident=uuid.uuid4().hex
        path=self.inside("access-exercises/"+ident)
        payload=al.build(path,variant,int(ident,16))
        task=dict(id=ident,kind="access-sql",topic=topic,item=f"access-sql-{variant}",
                  path=str(path),**payload)
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    @locked
    def submit_access_sql(self,task_id,sql,hints):
        if type(hints) is not int or hints<0:
            raise ValueError("Hints must be nonnegative")
        s=self.read()
        task=self.pending(s,task_id,"access-sql")
        from teaching_support import effective_hints
        hints=effective_hints(task,hints)
        result=al.grade(sql,task)
        if result["passed"] is None:
            return dict(result,pending=True,official_score=False)
        # Track portable SQL evidence separately: it is not native Access mastery.
        s["attempts"].append(dict(id=task_id,item=task["item"],topic=task["topic"],
                                  passed=result["passed"],hints=hints,evidence=result["evidence"],
                                  day=today().isoformat()))
        s["pending"]=None
        save_json(self.state_path,s)
        return dict(result,official_score=False,mastery_updated=False,hints=hints,
                    independent=bool(result["passed"] and hints==0))

    @locked
    def mock_start(self, mode="mini"):
        s=self.read()
        if s["profile"]["phase"]=="practical":
            raise ValueError("Theory diagnostic outside selected phase")
        if s["pending"]:
            raise ValueError("Submit or abandon current task before starting diagnostic")
        if mode in ("pilot-pre","pilot-post"):
            started=s.get("pilot_started",{})
            if mode in started:
                raise ValueError("Pilot form already exposed; do not repeat")
            if mode=="pilot-post" and not any(m["id"]==started.get("pilot-pre") for m in s.get("mock_history",[])):
                raise ValueError("Complete the baseline form first")
            if mode=="pilot-post" and not any(m["id"]==started.get("pilot-pre") and m.get("form_version")==2 for m in s.get("mock_history",[])):
                raise ValueError("Baseline uses a different pilot form version; comparison unavailable")
            bank_file="pilot-assessment.json"
        elif mode in ("coverage","coverage-core"):
            bank_file="coverage-assessment.json"
        elif mode=="coverage-detail":
            bank_file="detail-assessment.json"
        else:
            bank_file="assessment.json" if mode=="independent" else "quiz.json"
        if mode=="independent-full":
            bank=[q for name in ("assessment.json","coverage-assessment.json","detail-assessment.json","full-assessment-extra.json")
                  for q in load_json(ROOT/"knowledge"/name)]
        else:
            bank=study_questions() if mode in ("mini","extended") else load_json(ROOT/"knowledge"/bank_file)
        task=me.create(s["profile"]["grade"],edition_items(bank,s),uuid.uuid4().hex,me.now(),mode=mode)
        if mode in ("coverage","coverage-core","coverage-detail","independent-full"):
            task["attempts_at_start"]=len(s["attempts"])
        if mode in ("pilot-pre","pilot-post"):
            s.setdefault("pilot_started",{})[mode]=task["id"]
            task["attempts_at_start"]=len(s["attempts"])
            task["edition"]=s["profile"]["edition"]
            task["form_version"]=2
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    @locked
    def mock_answer(self,task_id,number,choice):
        s=self.read()
        task=self.pending(s,task_id,"mock")
        result=me.answer(task,number,choice,me.now())
        save_json(self.state_path,s)
        return result

    @locked
    def mock_finish(self,task_id):
        s=self.read()
        task=self.pending(s,task_id,"mock")
        result=me.finish(task,me.now())
        if task.get("mode") in ("pilot-pre","pilot-post"):
            result.update(edition=task["edition"],attempts_at_start=task["attempts_at_start"],form_version=task.get("form_version",1))
        s.setdefault("mock_history",[]).append(result)
        s["pending"]=None
        save_json(self.state_path,s)
        return result

    @locked
    def practical_start(self,mode="sample"):
        s=self.read()
        if s["profile"]["phase"]=="theory":
            raise ValueError("Practical diagnostic outside selected phase")
        if s["pending"]:
            raise ValueError("Finish or abandon current task first")
        task=pe.create(s["profile"]["grade"],uuid.uuid4().hex,self.inside,me.now,mode,history=s.get("practical_history",[]))
        s["pending"]=task
        save_json(self.state_path,s)
        return self.public_task(task)

    @locked
    def practical_submit(self,task_id,number,sql=None,confirmed=None):
        s=self.read()
        task=self.pending(s,task_id,"practical-mock")
        result=pe.submit(task,number,self.inside,me.now,sql,confirmed)
        save_json(self.state_path,s)
        return result

    @locked
    def practical_finish(self,task_id):
        s=self.read()
        task=self.pending(s,task_id,"practical-mock")
        result=pe.finish(task,me.now())
        result["attempts_at_finish"]=len(s["attempts"])
        s.setdefault("practical_history",[]).append(result)
        s["pending"]=None
        save_json(self.state_path,s)
        return result

    @locked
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
    sub.add_parser("status").add_argument("--compact",action="store_true")
    ar=sub.add_parser("assessment-review")
    ar.add_argument("--id",required=True)
    ar.add_argument("--offset",type=int,default=0)
    ar.add_argument("--limit",type=int,default=5)
    sub.add_parser("backup-state")
    sub.add_parser("list-backups")
    rs=sub.add_parser("restore-state")
    rs.add_argument("--id",required=True)
    rs.add_argument("--confirm",action="store_true")
    sub.add_parser("next")
    sub.add_parser("study-plan")
    cfg=sub.add_parser("configure-study")
    cfg.add_argument("--minutes",required=True,type=int)
    cfg.add_argument("--weekdays",required=True,nargs="+",type=int)
    sub.add_parser("access-guide").add_argument("--topic",required=True)
    sub.add_parser("excel-guide").add_argument("--topic",required=True)
    sub.add_parser("resume-guide").add_argument("--id",required=True)
    gc=sub.add_parser("guide-coach")
    gc.add_argument("--id",required=True)
    gc.add_argument("--checks",nargs="*",type=int,default=None)
    gc.add_argument("--check",type=int)
    gr=sub.add_parser("report-guide")
    gr.add_argument("--id",required=True)
    gr.add_argument("--outcome",choices=("completed","needs-help","not-completed"),required=True)
    gr.add_argument("--checks",nargs="*",type=int,default=[])
    sub.add_parser("learning-report")
    sub.add_parser("practical-start").add_argument("--mode",choices=("sample","full-excel","full-access"),default="sample")
    ps=sub.add_parser("practical-submit")
    ps.add_argument("--id",required=True)
    ps.add_argument("--number",required=True,type=int)
    ps.add_argument("--sql")
    ps.add_argument("--confirmed",action="store_true",default=None)
    sub.add_parser("practical-finish").add_argument("--id",required=True)
    sub.add_parser("access-practice").add_argument("--topic",default=al.TOPIC)
    ac=sub.add_parser("submit-access-sql")
    ac.add_argument("--id",required=True)
    ac.add_argument("--sql",required=True)
    ac.add_argument("--hints",required=True,type=int)
    sub.add_parser("mock-start").add_argument("--mode",choices=("mini","extended","independent","independent-full","pilot-pre","pilot-post","coverage","coverage-core","coverage-detail"),default="mini")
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
            cmd.add_argument("--difficulty",choices=("basic","applied","reasoning","auto"),default="basic")
    for name in ("submit-quiz", "submit-excel"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--id", required=True)
        cmd.add_argument("--hints", required=True, type=int)
        if name == "submit-quiz":
            cmd.add_argument("--answer", required=True, type=int)
    hint=sub.add_parser("hint")
    hint.add_argument("--id",required=True)
    hint.add_argument("--level",required=True,type=int,choices=(1,2,3))
    sub.add_parser("abandon").add_argument("--id", required=True)
    a = p.parse_args()
    try:
        t = Tutor(a.workspace)
        if a.command == "init":
            out = t.init(a.grade, a.phase, a.exam_date)
        elif a.command == "backup-state":
            out=t.backup_state()
        elif a.command == "list-backups":
            out=t.list_backups()
        elif a.command == "restore-state":
            out=t.restore_state(a.id,a.confirm)
        elif a.command == "assessment-review":
            out=t.assessment_review(a.id,a.offset,a.limit)
        elif a.command == "status":
            out = t.status(compact=a.compact)
        elif a.command == "study-plan":
            out=t.study_plan()
        elif a.command == "configure-study":
            out=t.configure_study(a.minutes,a.weekdays)
        elif a.command == "guide-coach":
            out=t.guide_coach(a.id,a.checks,a.check)
        elif a.command == "report-guide":
            out=t.report_guide(a.id,a.outcome,a.checks)
        elif a.command == "learning-report":
            out=t.learning_report()
        elif a.command == "resume-guide":
            out=t.resume_guide(a.id)
        elif a.command == "excel-guide":
            out=t.excel_guide(a.topic)
        elif a.command == "access-guide":
            out=t.access_guide(a.topic)
        elif a.command == "next":
            out = t.next_activity()
        elif a.command == "practical-start":
            out=t.practical_start(a.mode)
        elif a.command == "practical-submit":
            out=t.practical_submit(a.id,a.number,a.sql,a.confirmed)
        elif a.command == "practical-finish":
            out=t.practical_finish(a.id)
        elif a.command == "access-practice":
            out=t.access_practice(a.topic)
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
            out = t.quiz(a.topic,a.concept,a.difficulty)
        elif a.command == "practice":
            out = t.practice(a.topic)
        elif a.command == "demo":
            out = t.demo(a.topic)
        elif a.command == "hint":
            out=t.hint(a.id,a.level)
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
