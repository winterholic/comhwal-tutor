"""Guided Excel exercises; no VBA generated, enabled, or executed."""
import random
from pathlib import Path
from openpyxl import Workbook

TOPICS=("excel.pivot","excel.macro","excel.vba")

def build(path,topic,seed,card):
    if topic not in TOPICS or card["id"]!=topic:
        raise ValueError("Unknown guided Excel topic")
    path=Path(path)
    if path.exists():
        raise ValueError("Guided file already exists")
    path.parent.mkdir(parents=True,exist_ok=True)
    rng=random.Random(seed)
    wb=Workbook()
    try:
        ws=wb.active
        ws.title="실습"
        ws.append(["지역","상품","매출"])
        for i in range(8):
            ws.append(["서울" if i%2==0 else "수원",f"상품{i+1}",rng.randint(5,20)*10])
        wb.save(path)
    finally:
        wb.close()
    return dict(card,path=str(path),graded=False,native_office_verified=False,
                note="수동 실습. 자동 채점이나 매크로 실행은 하지 않음. 보안 설정을 변경하지 마세요.")
