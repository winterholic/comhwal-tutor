"""Original portable Excel exercises. Structural evidence only; no formula execution."""
import random
from pathlib import Path
from zipfile import ZipFile

TOPICS = ("excel.references", "excel.functions", "excel.format", "excel.analysis",
          "excel.chart", "excel.advanced")
MAX_BYTES = 16 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024

def item_id(topic, variant):
    return f"{topic}-{variant}"

def build(topic, variant, seed, path, solved=False):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.chart import BarChart, LineChart, Reference
    if topic not in TOPICS or variant not in (1, 2):
        raise ValueError("Unsupported exercise")
    rng = random.Random(seed)
    wb = Workbook()
    ws = wb.active
    ws.title = "실습"
    checks = []
    def formula(cell, *accepted):
        checks.append(dict(kind="formula", cell=cell, accepted=list(accepted)))
        if solved:
            ws[cell] = accepted[0]
    def style(cell, prop, value):
        checks.append(dict(kind="style", cell=cell, prop=prop, value=value))
        if solved:
            if prop == "bold":
                ws[cell].font = Font(bold=value)
            else:
                ws[cell].number_format = value
    if topic == "excel.references":
        ws.append(["상품", "수량", "단가", "합계"])
        for i in range(3):
            ws.append([f"상품{i+1}",rng.randint(1,9),rng.randint(10,100)*100,None])
        if variant == 1:
            question = "D2:D4에 각 행의 수량 × 단가를 셀 참조 수식으로 계산하세요."
            for i in range(2,5):
                formula(f"D{i}", f"=B{i}*C{i}", f"=C{i}*B{i}")
        else:
            ws["F1"],ws["F2"] = "할인율",0.1
            question = "D2:D4에 수량 × 단가 × (1-할인율)을 계산하세요. F2는 절대 참조로 고정하세요."
            for i in range(2,5):
                formula(f"D{i}",f"=B{i}*C{i}*(1-$F$2)",f"=C{i}*B{i}*(1-$F$2)")
    elif topic == "excel.functions":
        ws.append(["이름","점수"])
        for i in range(5):
            ws.append([f"학생{i+1}",rng.randint(40,99)])
        ws["D1"],ws["D2"] = "기준",70
        if variant == 1:
            ws["A8"] = "합계"
            question = "B8에 SUM 함수로 B2:B6의 합계를 구하세요."
            formula("B8","=SUM(B2:B6)","=SUM($B$2:$B$6)")
        else:
            ws["A8"] = "기준 이상 인원"
            question = "B8에 COUNTIF 함수를 사용해 D2 이상인 점수의 개수를 구하세요."
            formula("B8",'=COUNTIF(B2:B6,">="&D2)','=COUNTIF(B2:B6,">="&$D$2)',
                    '=COUNTIF($B$2:$B$6,">="&$D$2)')
    elif topic == "excel.advanced":
        ws.append(["상품코드","상품","가격"])
        for i in range(4):
            ws.append([101+i,f"상품{i+1}",rng.randint(10,99)*100])
        ws["E1"],ws["E2"],ws["F1"] = "검색 코드",rng.randint(101,104),"가격"
        if variant == 1:
            question = "F2에 VLOOKUP의 정확 일치 방식으로 E2 코드의 가격을 구하세요."
            formula("F2","=VLOOKUP(E2,A2:C5,3,FALSE)","=VLOOKUP(E2,A2:C5,3,0)",
                    "=VLOOKUP(E2,$A$2:$C$5,3,FALSE)","=VLOOKUP(E2,$A$2:$C$5,3,0)")
        else:
            question = "F2에 INDEX와 MATCH(정확 일치)를 함께 사용해 E2 코드의 가격을 구하세요."
            formula("F2","=INDEX(C2:C5,MATCH(E2,A2:A5,0))",
                    "=INDEX($C$2:$C$5,MATCH(E2,$A$2:$A$5,0))")
    elif topic == "excel.format":
        ws.append(["상품","값"])
        for i in range(3):
            ws.append([f"상품{i+1}",rng.randint(1,99)/100 if variant==2 else rng.randint(1,99)/4])
        question = ("A1:B1을 굵게, B2:B4의 표시 형식을 소수 둘째 자리(0.00)로 설정하세요."
                    if variant==1 else "A1:B1을 굵게, B2:B4의 표시 형식을 백분율 소수 한 자리(0.0%)로 설정하세요.")
        for c in ("A1","B1"):
            style(c,"bold",True)
        for i in range(2,5):
            style(f"B{i}","number_format","0.00" if variant==1 else "0.0%")
    elif topic == "excel.analysis":
        cols = 3 if variant == 1 else 4
        ws.append(["지역","상품","수량","단가"][:cols])
        for i in range(4):
            ws.append(["서울" if i%2 else "수원",f"상품{i+1}",rng.randint(1,9),1000][:cols])
        ref = "A1:C5" if variant==1 else "A1:D5"
        question = f"원본 값을 변경하지 말고 {ref} 전체에 자동 필터를 설정하세요. 필터 조건은 설정하지 마세요."
        checks.append(dict(kind="autofilter",ref=ref))
        if solved:
            ws.auto_filter.ref = ref
    elif topic == "excel.chart":
        ws.append(["월","매출"])
        for i in range(4):
            ws.append([f"{i+1}월",rng.randint(10,99)*100])
        chart_kind = "bar" if variant==1 else "line"
        question = ("A1:B5를 사용해 묶은 세로 막대형 차트 1개를 만드세요."
                    if variant==1 else "A1:B5를 사용해 기본 꺾은선형 차트 1개를 만드세요.")
        checks.append(dict(kind="chart",chart=chart_kind,values="B2:B5",categories="A2:A5"))
        if solved:
            chart = BarChart() if variant==1 else LineChart()
            if variant==1:
                chart.type = "col"
                chart.grouping = "clustered"
            else:
                chart.grouping = "standard"
            chart.add_data(Reference(ws,min_col=2,min_row=1,max_row=5),titles_from_data=True)
            chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=5))
            ws.add_chart(chart,"D2")
    formula_cells = {c["cell"] for c in checks if c["kind"]=="formula"}
    inputs = {c.coordinate:c.value for row in ws.iter_rows() for c in row
              if c.value is not None and c.coordinate not in formula_cells}
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        wb.save(path)
    finally:
        wb.close()
    return dict(question=question,checks=checks,inputs=inputs)

def safe_zip(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Workbook missing or too large")
    with ZipFile(path) as z:
        entries = z.infolist()
        if len(entries)>2048 or sum(i.file_size for i in entries)>MAX_EXPANDED:
            raise ValueError("Workbook archive exceeds limits")
        for i in entries:
            name=i.filename.lower()
            if ("vbaproject" in name or name.startswith(("xl/externallinks/","xl/embeddings/","xl/activex/"))):
                raise ValueError("Unsupported active or external workbook content")

def normalize_formula(s):
    # Only case and outer whitespace, never strip spaces inside string literals.
    return s.strip().upper()

def local_ref(ref):
    if not isinstance(ref,str) or "!" not in ref:
        return None
    sheet, cells = ref.rsplit("!",1)
    if sheet.strip("'") != "실습":
        return None
    return cells.replace("$","").upper()

def chart_matches(ws,c):
    from openpyxl.chart import BarChart, LineChart
    charts=ws._charts
    if len(charts)!=1:
        return False
    chart=charts[0]
    if c["chart"]=="bar":
        if not isinstance(chart,BarChart) or chart.type!="col" or chart.grouping!="clustered":
            return False
    elif not isinstance(chart,LineChart) or chart.grouping!="standard":
        return False
    if len(chart.series)!=1:
        return False
    series=chart.series[0]
    val=getattr(getattr(series.val,"numRef",None),"f",None)
    cat=getattr(series,"cat",None)
    cat_ref=getattr(getattr(cat,"strRef",None),"f",None) or getattr(getattr(cat,"numRef",None),"f",None)
    return local_ref(val)==c["values"] and local_ref(cat_ref)==c["categories"]

def inspect(path, task):
    from openpyxl import load_workbook
    from zipfile import BadZipFile
    from openpyxl.utils.exceptions import InvalidFileException
    path=Path(path)
    try:
        safe_zip(path)
        wb=load_workbook(path,read_only=False,data_only=False,keep_links=False)
    except (BadZipFile,InvalidFileException,KeyError,TypeError,IndexError) as exc:
        raise ValueError("Unreadable or unsupported workbook") from exc
    try:
        if "실습" not in wb.sheetnames:
            raise ValueError("Practice sheet missing")
        ws=wb["실습"]
        if any(ws[cell].value != val for cell,val in task["inputs"].items()):
            raise ValueError("Original input cells changed; restore before grading")
        results=[]
        for check in task["checks"]:
            kind=check["kind"]
            cell=check.get("cell")
            if kind=="formula":
                actual=ws[cell].value
                if isinstance(actual,str) and actual.startswith("="):
                    matched=normalize_formula(actual) in {normalize_formula(a) for a in check["accepted"]}
                    status="pass" if matched else "unverified"
                else:
                    status="fail"
            elif kind=="style":
                obj=ws[cell]
                value=obj.font.bold if check["prop"]=="bold" else obj.number_format
                status="pass" if value==check["value"] else "fail"
            elif kind=="autofilter":
                status="pass" if ws.auto_filter.ref==check["ref"] and not ws.auto_filter.filterColumn else "fail"
            elif kind=="chart":
                status="pass" if chart_matches(ws,check) else "fail"
            else:
                raise ValueError("Unsupported rubric")
            results.append(dict(kind=kind,target=cell or check.get("ref") or "chart",status=status))
        return results
    finally:
        wb.close()
