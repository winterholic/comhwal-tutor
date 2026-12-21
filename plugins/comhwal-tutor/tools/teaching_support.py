"""Staged ordinary-task scaffolds; never inspect private answers."""
import json
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def concept_hints():
    path=Path(__file__).resolve().parents[1]/"knowledge/concept-hints.json"
    return json.loads(path.read_text(encoding="utf-8"))["hints"]

@lru_cache(maxsize=1)
def practical_hints():
    path=Path(__file__).resolve().parents[1]/"knowledge/practical-hints.json"
    return json.loads(path.read_text(encoding="utf-8"))["hints"]

HINTS={
    "quiz":(
        "문제의 대상과 조건을 구분하세요. 어떤 원리를 확인해야 할까요?",
        "각 선택지가 원리에 맞는지 비교하세요. 조건이 바뀌어도 성립하는지 생각하세요.",
        "별도 작은 예시에 원리를 적용하고 맞지 않는 선택지를 제외하세요. 선택 이유를 한 문장으로 말해 보세요.",
    ),
    "excel":(
        "입력 데이터, 바꿀 대상, 요구 결과를 구분하세요. 무엇을 유지해야 하나요?",
        "대상 범위와 조건을 표시하고 필요한 함수나 메뉴의 역할을 생각하세요.",
        "별도 작은 예시로 원리를 적용한 뒤 첫 셀 또는 설정을 직접 처리하세요. 나머지 범위와 경계값을 확인하세요.",
    ),
    "access-sql":(
        "어떤 테이블에서 어떤 열과 행을 가져와야 하나요?",
        "조회 열, 테이블 연결, 행 조건, 그룹 계산, 정렬 중 필요한 부분을 구분하세요.",
        "별도 작은 데이터에서 조건을 만족하는 행을 찾으세요. SELECT의 필요한 구성 요소를 순서대로 적어 직접 적용하세요.",
    ),
}


def effective_hints(task,reported):
    if type(reported) is not int or reported<0:
        raise ValueError("Hints must be nonnegative")
    return max(reported,task.get("hint_level",0))


def scaffold(task,level):
    if task["kind"] not in HINTS:
        raise ValueError("Hints unavailable during assessments")
    if type(level) is not int or not 1<=level<=3:
        raise ValueError("Hint level must be 1, 2 or 3")
    previous=task.get("hint_level",0)
    if level>previous+1:
        raise ValueError("Request the next hint level only")
    task["hint_level"]=max(previous,level)
    # Concept identity only; never inspect private answer, choices or rubric.
    source="generic"
    specific=None
    if task["kind"]=="quiz":
        specific=concept_hints().get(task.get("concept"))
        if specific:
            source="concept"
    elif task["kind"] in ("excel","access-sql"):
        topic=task.get("topic","")
        prefix="excel." if task["kind"]=="excel" else "access."
        variant=task.get("variant")
        if isinstance(topic,str) and topic.startswith(prefix) and type(variant) is int:
            specific=practical_hints().get(topic,{}).get(str(variant))
        if specific:
            source="practical-variant"
    return dict(task_id=task["id"],level=level,hint_level=task["hint_level"],
                hint=(specific or HINTS[task["kind"]])[level-1],independent=False,
                hint_source=source,
                next_level=task["hint_level"]+1 if task["hint_level"]<3 else None,
                note="단계별 도움입니다. 정답이나 파일 수정이 아닙니다.")
