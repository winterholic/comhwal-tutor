"""Guided Excel exercises; no VBA generated, enabled, or executed."""
import random
from pathlib import Path
from openpyxl import Workbook

TOPICS=("excel.pivot","excel.macro","excel.vba","excel.goal-seek","excel.scenario","excel.subtotal","excel.consolidation","excel.data-table","excel.worksheet","excel.array-formulas")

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
        if topic=="excel.goal-seek":
            unit=rng.randint(5,20)*100
            quantity=rng.randint(8,15)
            target_quantity=quantity+rng.randint(3,10)
            for row in (("항목","값"),("단가",unit),("수량",quantity),
                        ("매출","=B2*B3"),("목표 매출",unit*target_quantity)):
                ws.append(row)
        elif topic=="excel.scenario":
            quantity=rng.randint(10,20)
            unit=rng.randint(5,20)*100
            for row in (("항목","값"),("수량",quantity),("단가",unit),("매출","=B2*B3")):
                ws.append(row)
            for r,row in enumerate((("시나리오","수량","단가"),("기준",quantity,unit),
                       ("보수",quantity-3,unit-100),("낙관",quantity+5,unit+200)),1):
                for c,value in enumerate(row,4):
                    ws.cell(r,c,value)
        elif topic=="excel.subtotal":
            ws.append(["지역","상품","매출"])
            for i,group in enumerate(("서울","수원","서울","수원","서울","수원"),1):
                ws.append([group,f"상품{i}",rng.randint(5,20)*10])
        elif topic=="excel.consolidation":
            for start,order in ((1,("A","B","C")),(4,("C","A","B"))):
                ws.cell(1,start,"상품")
                ws.cell(1,start+1,"매출")
                for i,name in enumerate(order,2):
                    ws.cell(i,start,name)
                    ws.cell(i,start+1,rng.randint(10,99)*10)
        elif topic=="excel.data-table":
            for row in (("항목","값"),("단가",rng.randint(5,20)*100),("수량",3),("매출","=B2*B3")):
                ws.append(row)
            for i,value in enumerate((1,2,4,5,8),2):
                ws.cell(i,4,value)
        elif topic=="excel.worksheet":
            ws.append(["상품","수량","단가"])
            for i in range(4):
                ws.append([f"상품{i+1}",rng.randint(1,9),rng.randint(10,99)*100])
            ref=wb.create_sheet("참고")
            ref.append(["구분","메모"])
            ref.append(["연습","원본 유지"])
        elif topic=="excel.array-formulas":
            ws.append(["지역","매출","상태"])
            for region,amount,status in (("서울",70,"완료"),("서울",69,"완료"),("수원",90,"완료"),
                                          ("서울",80,"대기"),("서울",rng.randint(71,99),"완료")):
                ws.append([region,amount,status])
            ws["E1"],ws["E2"]="조건 지역","서울"
            ws["F1"],ws["F2"]="최소 매출",70
            ws["H1"],ws["H2"],ws["H3"]="결과","조건 합계","조건 개수"
        else:
            ws.append(["지역","상품","매출"])
            for i in range(8):
                ws.append(["서울" if i%2==0 else "수원",f"상품{i+1}",rng.randint(5,20)*10])
        wb.save(path)
    finally:
        wb.close()
    return dict(card,path=str(path),graded=False,native_office_verified=False,
                note="수동 실습. 자동 채점이나 매크로 실행은 하지 않음. 보안 설정을 변경하지 마세요.")
