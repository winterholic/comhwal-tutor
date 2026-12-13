"""Local stdio MCP adapter. One explicitly selected workspace; no arbitrary shell or Office calls."""
import argparse
import threading
from pathlib import Path
from mcp.server import MCPServer
from tutor import Tutor
from office_probe import probe
from context_view import finish_summary,progress_view

def create_server(workspace):
    path=Path(workspace).expanduser()
    if not path.is_absolute():
        raise ValueError("An absolute learner workspace is required")
    path=path.resolve()
    if not path.is_dir() or path==Path(path.anchor) or path==Path.home().resolve():
        raise ValueError("Choose an existing dedicated learner directory")
    t=Tutor(path)
    lock=threading.RLock()
    mcp=MCPServer("comhwal-tutor")
    def call(method,*args):
        with lock:
            return method(*args)

    @mcp.tool()
    def environment() -> dict:
        """Read-only capability hints; not native Office verification."""
        return probe()

    @mcp.tool()
    def initialize(grade:int,phase:str,exam_date:str) -> dict:
        """Initialize the dedicated learner workspace after asking grade, phase, and date."""
        with lock:
            t.init(grade,phase,exam_date)
            return t.status(compact=True)

    @mcp.tool()
    def status() -> dict:
        """Read learner progress and resume pending activity without answer keys."""
        return call(t.status,True)

    @mcp.tool()
    def next_activity() -> dict:
        """Recommend the next activity based on learning evidence."""
        return call(t.next_activity)

    @mcp.tool()
    def concepts() -> list[dict]:
        """Return observed theory concept counts, not mastery."""
        return call(t.concept_status)

    @mcp.tool()
    def lesson(concept:str) -> dict:
        """Load one eligible theory card outside a pending exam."""
        return call(t.lesson,concept)

    @mcp.tool()
    def quiz(topic:str,concept:str|None=None) -> dict:
        """Issue one original question without the answer key."""
        return call(t.quiz,topic,concept)

    @mcp.tool()
    def submit_quiz(task_id:str,answer:int,hints:int) -> dict:
        """Grade the learner's answer to the pending quiz."""
        result=call(t.submit_quiz,task_id,answer,hints)
        result["progress"]=progress_view(result["progress"])
        return result

    @mcp.tool()
    def demo(topic:str) -> dict:
        """Generate a separate solved demonstration before issuing practice."""
        return call(t.demo,topic)

    @mcp.tool()
    def practice(topic:str) -> dict:
        """Generate an unsolved workbook inside the learner workspace."""
        return call(t.practice,topic)

    @mcp.tool()
    def submit_excel(task_id:str,hints:int) -> dict:
        """Inspect only the pending workbook; structure only, never execute formulas."""
        result=call(t.submit_excel,task_id,hints)
        if "progress" in result:
            result["progress"]=progress_view(result["progress"])
        return result

    @mcp.tool()
    def access_practice() -> dict:
        """Generate grade-one CSV import and SQL practice, not a native Access DB."""
        return call(t.access_practice)

    @mcp.tool()
    def submit_access_sql(task_id:str,sql:str,hints:int) -> dict:
        """Evaluate restricted SELECT using isolated synthetic fixtures, never native Access."""
        return call(t.submit_access_sql,task_id,sql,hints)

    @mcp.tool()
    def mock_start(mode:str="mini") -> dict:
        """Start mini, extended, independent, pilot-pre or pilot-post theory diagnostic."""
        return call(t.mock_start,mode)

    @mcp.tool()
    def mock_answer(task_id:str,number:int,answer:int) -> dict:
        """Submit only the current diagnostic question without correctness feedback."""
        return call(t.mock_answer,task_id,number,answer)

    @mcp.tool()
    def mock_finish(task_id:str) -> dict:
        """Finalize diagnostic, including unanswered questions, with feedback."""
        return finish_summary(call(t.mock_finish,task_id))

    @mcp.tool()
    def practical_start() -> dict:
        """Start timed Excel-only structural diagnostic, not a full official exam."""
        return call(t.practical_start)

    @mcp.tool()
    def practical_submit(task_id:str,number:int) -> dict:
        """Freeze structural result for one numbered task before expiry without feedback."""
        return call(t.practical_submit,task_id,number)

    @mcp.tool()
    def practical_finish(task_id:str) -> dict:
        """Finalize Excel diagnostic and reveal per-task results, including unsubmitted tasks."""
        return finish_summary(call(t.practical_finish,task_id))

    @mcp.tool()
    def configure_study(minutes:int,weekdays:list[int]) -> dict:
        """Set confirmed daily minutes and ISO weekdays 1–7. No active task."""
        return call(t.configure_study,minutes,weekdays)

    @mcp.tool()
    def study_plan() -> dict:
        """Return a bounded calendar preview based on actual profile and topic evidence."""
        return call(t.study_plan)

    @mcp.tool()
    def access_guide(topic:str) -> dict:
        """Generate CSV and one guided Access table, form or report exercise; ungraded."""
        return call(t.access_guide,topic)

    @mcp.tool()
    def excel_guide(topic:str) -> dict:
        """Generate an ungraded pivot, macro-recording or VBA reading exercise without active content."""
        return call(t.excel_guide,topic)

    @mcp.tool()
    def resume_guide(guide_id:str) -> dict:
        """Read existing unreported guided exercise and path; no new file or grade."""
        return call(t.resume_guide,guide_id)

    @mcp.tool()
    def report_guide(guide_id:str,outcome:str,confirmed_checks:list[int]) -> dict:
        """Record learner-confirmed guided practice only; indices are 1-based, no grading."""
        return call(t.report_guide,guide_id,outcome,confirmed_checks)

    @mcp.tool()
    def learning_report() -> dict:
        """Summarize distinct evidence types and recent assessments; not official readiness."""
        return call(t.learning_report)

    @mcp.tool()
    def assessment_review(assessment_id:str,offset:int=0,limit:int=5) -> dict:
        """Read a page (1–10 items) of a completed assessment; forbidden during live assessment."""
        return call(t.assessment_review,assessment_id,offset,limit)

    @mcp.tool()
    def abandon(task_id:str) -> dict:
        """Cancel pending activity without score, only at learner request."""
        return call(t.abandon,task_id)
    return mcp

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",required=True)
    args=p.parse_args()
    create_server(args.workspace).run(transport="stdio")

if __name__=="__main__":
    main()
