"""Original portable Excel exercises. Structural evidence only; no formula execution."""
import random
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from xml.parsers import expat
from xml.etree import ElementTree as ET
from math import isfinite
from formula_signature import equivalent as structurally_equivalent

TOPICS = ("excel.references", "excel.functions", "excel.format", "excel.analysis",
          "excel.chart", "excel.advanced", "excel.conditional", "excel.sort",
          "excel.integrated", "excel.integrated-advanced", "excel.lookup-text",
          "excel.validation", "excel.print-layout", "excel.calculation-toolbox", "excel.function-library", "excel.basic-layout", "excel.data-cleaning", "excel.presentation-advanced")

def variants(topic):
    if topic in ("excel.basic-layout","excel.data-cleaning","excel.presentation-advanced"):
        return (1,2,3,4)
    if topic == "excel.function-library":
        return tuple(range(1,27))
    if topic == "excel.calculation-toolbox":
        return tuple(range(1,9))
    if topic == "excel.lookup-text":
        return (1,2,3,4)
    if topic=="excel.advanced":
        return tuple(range(1,23))
    return (1,2,3,4,5,6) if topic=="excel.functions" else (1,2)
MAX_BYTES = 16 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024

def item_id(topic, variant):
    return f"{topic}-{variant}"

def build(topic, variant, seed, path, solved=False):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.chart import BarChart, LineChart, Reference
    if topic not in TOPICS or variant not in variants(topic):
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
        elif variant==2:
            ws["A8"] = "기준 이상 인원"
            question = "B8에 COUNTIF 함수를 사용해 D2 이상인 점수의 개수를 구하세요."
            formula("B8",'=COUNTIF(B2:B6,">="&D2)','=COUNTIF(B2:B6,">="&$D$2)',
                    '=COUNTIF($B$2:$B$6,">="&$D$2)')
        elif variant==3:
            ws["A8"]="평균"
            question="B8에 AVERAGE 함수로 B2:B6의 평균을 구하세요."
            formula("B8","=AVERAGE(B2:B6)","=AVERAGE($B$2:$B$6)")
        elif variant==4:
            ws["C1"]="판정"
            question="C2:C6에 IF 함수로 D2 이상이면 합격, 미만이면 재시험을 표시하세요. D2는 절대 참조로 고정하세요."
            for i in range(2,7):
                formula(f"C{i}",f'=IF(B{i}>=$D$2,"합격","재시험")')
        elif variant==5:
            ws["A8"]="기준 이상 점수 합계"
            question="B8에 SUMIF 함수로 D2 이상인 점수의 합계를 구하세요."
            formula("B8",'=SUMIF(B2:B6,">="&D2)','=SUMIF(B2:B6,">="&D2,B2:B6)',
                    '=SUMIF(B2:B6,">="&$D$2)','=SUMIF($B$2:$B$6,">="&$D$2,$B$2:$B$6)')
        else:
            ws["A8"]="최고 점수"
            question="B8에 MAX 함수로 B2:B6 중 최고 점수를 구하세요."
            formula("B8","=MAX(B2:B6)","=MAX($B$2:$B$6)")
    elif topic == "excel.lookup-text":
        if variant in (1,2):
            ws.append(["코드","상품","가격"])
            for i in range(4):
                ws.append([101+i,f"상품{i+1}",rng.randint(10,99)*100])
            ws["E1"],ws["E2"],ws["F1"]="조회 코드",rng.randint(101,104),"가격"
            if variant==1:
                question="F2에 VLOOKUP 정확 일치로 E2 코드의 가격을 조회하세요."
                formula("F2","=VLOOKUP(E2,A2:C5,3,FALSE)","=VLOOKUP(E2,A2:C5,3,0)",
                        "=VLOOKUP(E2,$A$2:$C$5,3,FALSE)","=VLOOKUP(E2,$A$2:$C$5,3,0)")
            else:
                question="F2에 INDEX와 MATCH 정확 일치로 E2 코드의 가격을 조회하세요."
                formula("F2","=INDEX(C2:C5,MATCH(E2,A2:A5,0))",
                        "=INDEX($C$2:$C$5,MATCH(E2,$A$2:$A$5,0))")
        elif variant==3:
            ws.append(["상품코드","분류"])
            for i in range(2,7):
                ws.append([f"{rng.choice(['AB','CD','EF'])}-{rng.randint(100,999)}"])
            question="B2:B6에 LEFT 함수로 상품코드의 처음 두 글자를 추출하세요."
            for i in range(2,7):
                formula(f"B{i}",f"=LEFT(A{i},2)",f"=LEFT($A{i},2)")
        else:
            ws.append(["연","월","일","날짜"])
            for i in range(2,7):
                ws.append([2026,rng.randint(1,12),rng.randint(1,28)])
            question="D2:D6에 DATE 함수로 날짜를 만들고 yyyy-mm-dd 표시 형식을 적용하세요."
            for i in range(2,7):
                formula(f"D{i}",f"=DATE(A{i},B{i},C{i})",f"=DATE($A{i},$B{i},$C{i})")
                style(f"D{i}","number_format","yyyy-mm-dd")
    elif topic == "excel.calculation-toolbox":
        if variant in (1,2,3):
            name=("ROUND","ROUNDUP","ROUNDDOWN")[variant-1]
            ws.append(["금액","계산 결과"])
            for i in range(5):
                ws.append([rng.choice((-1,1))*rng.randint(101,999)/10])
            question=f"B2:B6에 {name} 함수로 A열 값을 정수 자리까지 계산하세요."
            for i in range(2,7):
                formula(f"B{i}",f"={name}(A{i},0)",f"={name}($A{i},0)")
        elif variant==4:
            ws.append(["수량","묶음 수","남는 수량"])
            # Append the five input rows before writing the row-2 helper;
            # otherwise append starts at row 3 and the last input is ungraded.
            for i in range(5):
                ws.append([rng.randint(5,40)])
            ws["E1"],ws["E2"]="묶음 크기",4
            question="B2:B6에 INT로 완성 묶음 수, C2:C6에 MOD로 남는 수량을 구하세요. 묶음 크기 E2는 절대참조로 고정하세요."
            for i in range(2,7):
                formula(f"B{i}",f"=INT(A{i}/$E$2)")
                formula(f"C{i}",f"=MOD(A{i},$E$2)")
        elif variant in (5,6,7):
            name={5:"RIGHT",6:"MID",7:"LEN"}[variant]
            ws.append(["상품 코드","계산 결과"])
            for i in range(5):
                ws.append([f"{rng.choice(('AB','CD','EF'))}-{rng.randint(100,999)}"])
            question={5:"B2:B6에 RIGHT로 코드의 마지막 세 글자를 추출하세요.",
                      6:"B2:B6에 MID로 코드의 네 번째 글자부터 두 글자를 추출하세요.",
                      7:"B2:B6에 LEN으로 코드의 전체 문자 수를 구하세요."}[variant]
            for i in range(2,7):
                args={5:",3",6:",4,2",7:""}[variant]
                formula(f"B{i}",f"={name}(A{i}{args})",f"={name}($A{i}{args})")
        else:
            ws.append(["필기","실기","둘 다 통과","하나라도 통과"])
            for row in ((70,69),(69,70),(70,70),(60,60),(90,85)):
                ws.append(row)
            ws["F1"],ws["F2"]="기준",70
            question='C2:C6에 IF와 AND로 두 점수가 기준 이상이면 "통과", 아니면 "미통과", D2:D6에 IF와 OR로 하나라도 기준 이상이면 "통과", 아니면 "미통과"를 표시하세요. F2는 절대참조로 고정하세요.'
            for i in range(2,7):
                for col,fn in (("C","AND"),("D","OR")):
                    formula(f"{col}{i}",f'=IF({fn}(A{i}>=$F$2,B{i}>=$F$2),"통과","미통과")')
    elif topic == "excel.function-library":
        if variant==1:
            ws.append(["입력"])
            rows=[(0,),("문자",),(None,),(rng.randint(1,99),),("X",)]
            rng.shuffle(rows)
            for row in rows:
                ws.append(row)
            ws["C1"],ws["C2"],ws["C3"]="항목","숫자 개수","비어 있지 않은 개수"
            question="D2에 COUNT로 A2:A6의 숫자 개수, D3에 COUNTA로 비어 있지 않은 셀 개수를 구하세요."
            formula("D2","=COUNT(A2:A6)","=COUNT($A$2:$A$6)")
            formula("D3","=COUNTA(A2:A6)","=COUNTA($A$2:$A$6)")
        elif variant==2:
            ws.append(["점수"])
            tied=rng.randint(70,85)
            values=[rng.randint(50,65),tied,tied,rng.randint(90,99),rng.randint(66,69)]
            rng.shuffle(values)
            for v in values:
                ws.append([v])
            ws["C1"],ws["C2"],ws["C3"],ws["C4"]="항목","최솟값","두 번째 큰 값","두 번째 작은 값"
            question="D2에 MIN, D3에 LARGE, D4에 SMALL로 A2:A6의 최솟값, 두 번째 큰 값, 두 번째 작은 값을 각각 구하세요."
            formula("D2","=MIN(A2:A6)","=MIN($A$2:$A$6)")
            formula("D3","=LARGE(A2:A6,2)","=LARGE($A$2:$A$6,2)")
            formula("D4","=SMALL(A2:A6,2)","=SMALL($A$2:$A$6,2)")
        elif variant==3:
            ws.append(["반","점수"])
            for group in ("A","B","A","B","A"):
                ws.append([group,rng.randint(50,95)])
            ws["D1"],ws["D2"]="대상 반","A"
            question="E2에 AVERAGEIF를 사용하여 D2의 반에 속하는 학생의 평균 점수를 구하세요."
            formula("E2","=AVERAGEIF(A2:A6,D2,B2:B6)","=AVERAGEIF($A$2:$A$6,$D$2,$B$2:$B$6)")
        elif variant==4:
            ws.append(["수량","단가"])
            for i in range(5):
                ws.append([rng.randint(1,10),rng.randint(10,99)*100])
            question="D2에 SUMPRODUCT로 각 행 수량과 단가를 곱한 총 매출을 구하세요."
            formula("D2","=SUMPRODUCT(A2:A6,B2:B6)","=SUMPRODUCT($A$2:$A$6,$B$2:$B$6)")
        elif variant==5:
            ws.append(["코드",101,102,103,104])
            ws.append(["가격",*rng.sample(range(1000,10000,100),4)])
            ws["A4"],ws["B4"]="조회 코드",rng.randint(101,104)
            question="C4에 HLOOKUP 정확 일치로 B4의 코드 가격을 B1:E2 표에서 조회하세요."
            formula("C4","=HLOOKUP(B4,B1:E2,2,FALSE)","=HLOOKUP(B4,B1:E2,2,0)",
                    "=HLOOKUP(B4,$B$1:$E$2,2,FALSE)","=HLOOKUP(B4,$B$1:$E$2,2,0)")
        elif variant in (6,7):
            # Store genuine Excel date serials as integers (no locale parsing).
            ws.append(["날짜 일련번호","연" if variant==6 else "요일 번호","월","일"] if variant==6 else ["날짜 일련번호","요일 번호"])
            start=46023+rng.randint(0,350)
            for offset in (0,1,2,6,7):
                ws.append([start+offset])
            question=("A열은 Excel 날짜 일련번호입니다. B2:D6에 YEAR, MONTH, DAY로 연·월·일을 각각 구하세요."
                      if variant==6 else "A열은 Excel 날짜 일련번호입니다. B2:B6에 WEEKDAY로 월요일=1, 일요일=7인 요일 번호를 구하세요.")
            for i in range(2,7):
                if variant==6:
                    for col,fn in (("B","YEAR"),("C","MONTH"),("D","DAY")):
                        formula(f"{col}{i}",f"={fn}(A{i})")
                else:
                    formula(f"B{i}",f"=WEEKDAY(A{i},2)")
        elif variant==8:
            ws.append(["코드 번호","세 자리 문자"])
            for i in (rng.randint(1,9),rng.randint(1,9),rng.randint(10,99),rng.randint(10,99),rng.randint(100,999)):
                ws.append([i])
            question='B2:B6에 TEXT로 A열 번호를 "000" 형식의 세 자리 텍스트로 변환하세요.'
            for i in range(2,7):
                formula(f"B{i}",f'=TEXT(A{i},"000")')
        elif variant==9:
            ws.append(["코드","대소문자 구분","대소문자 무시"])
            for prefix in ("aA","AA","baA","zzAa","aabA"):
                ws.append([f"{prefix}-{rng.randint(1,999)}"])
            question='B2:B6에 FIND로 대문자 A의 첫 위치, C2:C6에 SEARCH로 대소문자 구분 없이 A의 첫 위치를 구하세요.'
            for i in range(2,7):
                formula(f"B{i}",f'=FIND("A",A{i})')
                formula(f"C{i}",f'=SEARCH("A",A{i})')
        elif variant in (10,11):
            ws.append(["지역","매출"])
            rows=[("서울",rng.randint(100,199)),("수원",rng.randint(50,99)),("서울",0),("서울",None),("수원",rng.randint(100,199))]
            rng.shuffle(rows)
            for group,value in rows:
                ws.append([group,value])
            ws["D1"],ws["D2"]="지역","서울"
            fn="DSUM" if variant==10 else "DCOUNT"
            question=f"F2에 {fn}으로 A1:B6 데이터베이스의 매출 필드에 대해 D1:D2 조건을 적용하세요. {'합계' if variant==10 else '숫자 개수'}를 구하세요."
            formula("F2",f'={fn}(A1:B6,"매출",D1:D2)',f"={fn}(A1:B6,2,D1:D2)",
                    f'={fn}($A$1:$B$6,"매출",$D$1:$D$2)',f"={fn}($A$1:$B$6,2,$D$1:$D$2)")
        elif variant==12:
            ws.append(["상품 코드","변환 코드"])
            for prefix in ("AB","C-D","EF","GH","I-J"):
                ws.append([f"{prefix}-{rng.randint(0,999):03d}"])
            question='B2:B6에 SUBSTITUTE로 A열 코드에 있는 모든 "-"를 "/"로 바꾸세요.'
            for i in range(2,7):
                formula(f"B{i}",f'=SUBSTITUTE(A{i},"-","/")')
        elif variant==13:
            ws.append(["반","점수","출석"])
            for group,score,attendance in (("A",70,90),("A",69,95),("B",90,95),("A",rng.randint(71,99),95),("A",rng.randint(71,99),89)):
                ws.append([group,score,attendance])
            ws["E1"],ws["E2"],ws["F1"],ws["F2"]="대상 반","A","최소 출석",90
            question="H2에 AVERAGEIFS로 E2의 반에 속하고 출석률이 F2 이상인 학생의 점수 평균을 구하세요. 출석률은 0~100의 숫자입니다."
            formula("H2",'=AVERAGEIFS(B2:B6,A2:A6,E2,C2:C6,">="&F2)',
                    '=AVERAGEIFS($B$2:$B$6,$A$2:$A$6,$E$2,$C$2:$C$6,">="&$F$2)')
        elif variant==14:
            ws.append(["지역","매출"])
            for group,value in (("서울",rng.randint(100,199)),("서울",0),("서울",None),("수원",rng.randint(200,299)),("서울",rng.randint(50,99))):
                ws.append([group,value])
            ws["D1"],ws["D2"]="지역","서울"
            ws["F1"],ws["F2"],ws["F3"],ws["F4"]="평균","최대","최소","비어 있지 않은 개수"
            question="G1:G4에 각각 DAVERAGE, DMAX, DMIN, DCOUNTA를 사용하여 A1:B6의 매출 필드를 D1:D2 조건으로 집계하세요. 숫자 0과 빈 셀을 구분하세요."
            for i,fn in enumerate(("DAVERAGE","DMAX","DMIN","DCOUNTA"),1):
                formula(f"G{i}",f'={fn}(A1:B6,"매출",D1:D2)',f'={fn}(A1:B6,2,D1:D2)',
                        f'={fn}($A$1:$B$6,"매출",$D$1:$D$2)',f'={fn}($A$1:$B$6,2,$D$1:$D$2)')
        elif variant==15:
            ws.append(["등급 번호","등급 이름"])
            values=[1,2,3,1,3]
            rng.shuffle(values)
            for v in values:
                ws.append([v])
            ws["D1"]="등급명"
            for i,name in enumerate(rng.sample(("기초","중급","고급","입문","심화","실전"),3),2):
                ws[f"D{i}"]=name
            question="B2:B6에 CHOOSE를 사용하여 A열의 1, 2, 3에 각각 D2, D3, D4의 등급명을 대응시키세요. D2:D4 참조는 절대 참조로 고정하세요."
            for i in range(2,7):
                formula(f"B{i}",f"=CHOOSE(A{i},$D$2,$D$3,$D$4)")
        elif variant==16:
            ws.append(["시작 날짜 일련번호","종료 날짜 일련번호","개월 수","일수 차이","이동 후 날짜","이동 후 월말"])
            start=46023+rng.randint(0,300)
            for i in range(5):
                ws.append([start+i*13,start+i*13+rng.randint(5,40),rng.randint(1,6)])
            question="A·B열은 Excel 날짜 일련번호입니다. D2:D6에 DAYS로 종료일-시작일, E2:E6에 EDATE로 시작일에서 C열 개월 수 이후 날짜, F2:F6에 EOMONTH로 같은 이동 개월의 말일을 계산하세요. 날짜 결과는 일련번호로 두어도 됩니다."
            for i in range(2,7):
                formula(f"D{i}",f"=DAYS(B{i},A{i})")
                formula(f"E{i}",f"=EDATE(A{i},C{i})")
                formula(f"F{i}",f"=EOMONTH(A{i},C{i})")
        elif variant==17:
            ws.append(["측정값"])
            repeated=rng.randint(20,39)
            values=[repeated,repeated,rng.randint(1,19),rng.randint(40,59),rng.randint(60,79)]
            rng.shuffle(values)
            for value in values:
                ws.append([value])
            question="D2:D5에 각각 MEDIAN, MODE.SNGL, STDEV.S, VAR.S로 A2:A6의 중앙값, 최빈값, 표본 표준편차, 표본 분산을 계산하세요."
            for i,fn in enumerate(("MEDIAN","MODE.SNGL","STDEV.S","VAR.S"),2):
                ws[f"C{i}"]=fn
                args="A2:A6"
                forms=[f"={fn}({args})",f"={fn}($A$2:$A$6)"]
                if "." in fn:
                    forms.extend([f"=_xlfn.{fn}({args})",f"=_xlfn.{fn}($A$2:$A$6)"])
                formula(f"D{i}",*forms)
        elif variant==18:
            ws.append(["혼합 값"])
            for v in (rng.randint(2,9),-2,0,True,"문자",None):
                ws.append([v])
            question="D2:D5에 COUNTBLANK, AVERAGEA, MAXA, MINA를 각각 사용해 A2:A7의 빈 셀 수, 논리값과 텍스트도 고려한 평균·최대·최소를 구하세요. 원본 혼합 값과 빈 셀을 유지하세요."
            for i,fn in enumerate(("COUNTBLANK","AVERAGEA","MAXA","MINA"),2):
                ws[f"C{i}"]=fn
                formula(f"D{i}",f"={fn}(A2:A7)",f"={fn}($A$2:$A$7)")
        elif variant==19:
            ws.append(["원본","공백 정리","소문자","대문자","단어 첫 글자"])
            for prefix in ("  aB  cD ","eF  Gh  ","  IJ  kl ","mN op"," QR  st "):
                ws.append([f"{prefix}{rng.randint(10,99)}  "])
            question="B2:B6에 TRIM으로 A열 공백을 정리하고, C2:E6에는 B열 결과를 LOWER, UPPER, PROPER로 각각 변환하세요."
            for i in range(2,7):
                for out,fn,source in (("B","TRIM","A"),("C","LOWER","B"),("D","UPPER","B"),("E","PROPER","B")):
                    formula(f"{out}{i}",f"={fn}({source}{i})")
        elif variant==20:
            ws.append(["수","지수","절댓값","거듭제곱","소수 첫 자리까지 버림"])
            for i in range(5):
                v=rng.randint(11,99)/8
                ws.append([-v if i%2==0 else v,rng.randint(2,3)])
            question="C2:C6에 ABS로 A열 절댓값, D2:D6에 POWER로 A열을 B열 지수만큼 거듭제곱, E2:E6에 TRUNC로 A열을 소수 첫 자리까지 남기세요."
            for i in range(2,7):
                formula(f"C{i}",f"=ABS(A{i})")
                formula(f"D{i}",f"=POWER(A{i},B{i})")
                formula(f"E{i}",f"=TRUNC(A{i},1)")
        elif variant==21:
            ws.append(["시","분","초","시간 값","시 추출","분 추출","초 추출"])
            for i in range(5):
                ws.append([rng.randint(0,23),rng.randint(0,59),rng.randint(0,59)])
            question="D2:D6에 TIME으로 A·B·C열을 시간 값으로 결합하고, E2:G6에 D열에서 HOUR, MINUTE, SECOND로 각 요소를 추출하세요. 시간 값의 표시 형식은 자유입니다."
            for i in range(2,7):
                formula(f"D{i}",f"=TIME(A{i},B{i},C{i})")
                for col,fn in (("E","HOUR"),("F","MINUTE"),("G","SECOND")):
                    formula(f"{col}{i}",f"={fn}(D{i})")
        elif variant==22:
            ws.append(["코드","수량","금액"])
            for i in range(5):
                ws.append([rng.randint(101,999),rng.randint(1,9),rng.randint(10,99)*100])
            question="E2:E5에 ROW로 B4의 행 번호, COLUMN으로 C2의 열 번호, ROWS와 COLUMNS로 A2:C6의 행 수와 열 수를 각각 구하세요."
            for i,fn,arg in ((2,"ROW","B4"),(3,"COLUMN","C2"),(4,"ROWS","A2:C6"),(5,"COLUMNS","A2:C6")):
                ws[f"D{i}"]=fn
                formula(f"E{i}",f"={fn}({arg})")
        elif variant==23:
            ws.append(["반","점수","순위"])
            for group,score in (("A",70),("A",rng.randint(71,99)),("B",95),("A",69),("B",70)):
                ws.append([group,score])
            ws["E1"],ws["E2"],ws["F1"],ws["F2"]="대상 반","A","기준",70
            ws["H1"],ws["H2"],ws["H3"],ws["H4"]="요약","조건 개수","조건 합계","오류 대체"
            question="C2:C6에 RANK.EQ로 B열의 내림차순 순위를 구하고 비교 범위를 절대 참조하세요. I2에 COUNTIFS, I3에 SUMIFS로 E2 반이고 F2 이상인 점수의 개수와 합계를 구하세요. I4에는 IFERROR로 I3/I2를 계산하되 오류 시 숫자 0을 반환하세요."
            for i in range(2,7):
                formula(f"C{i}",f"=RANK.EQ(B{i},$B$2:$B$6,0)",f"=_xlfn.RANK.EQ(B{i},$B$2:$B$6,0)")
            formula("I2",'=COUNTIFS(A2:A6,E2,B2:B6,">="&F2)')
            formula("I3",'=SUMIFS(B2:B6,A2:A6,E2,B2:B6,">="&F2)')
            formula("I4","=IFERROR(I3/I2,0)")
        elif variant==24:
            ws.append(["점수","등급 번호","단계","등급 이름","미달 여부","참","거짓"])
            for score in (59,60,79,80,rng.randint(81,99)):
                ws.append([score,rng.randint(1,3)])
            question='C2:C6에 IFS로 점수 80 이상은 "상", 60 이상은 "중", 나머지는 "하"로 판정하세요(마지막 조건 TRUE()). D2:D6에 SWITCH로 B열 1, 2, 3을 "기초", "중급", "고급"으로 대응하세요. E열은 NOT으로 A열이 60 이상이라는 조건을 뒤집고 F·G열에는 TRUE(), FALSE()를 각각 입력하세요.'
            for i in range(2,7):
                expr=f'IFS(A{i}>=80,"상",A{i}>=60,"중",TRUE(),"하")'
                formula(f"C{i}","="+expr,"=_xlfn."+expr)
                expr=f'SWITCH(B{i},1,"기초",2,"중급",3,"고급")'
                formula(f"D{i}","="+expr,"=_xlfn."+expr)
                formula(f"E{i}",f"=NOT(A{i}>=60)")
                formula(f"F{i}","=TRUE()")
                formula(f"G{i}","=FALSE()")
        elif variant==25:
            ws.append(["최솟값","최댓값","임의 정수","임의 실수","현재 날짜","현재 날짜와 시간"])
            low=rng.randint(1,30)
            ws.append([low,low+rng.randint(5,30)])
            question="C2에 RANDBETWEEN으로 A2~B2 사이 임의 정수, D2에 RAND로 0 이상 1 미만 실수를 생성하세요. E2에 TODAY, F2에 NOW를 사용하세요. 계산값은 재계산 시 변할 수 있으며 구조만 검사합니다."
            formula("C2","=RANDBETWEEN(A2,B2)")
            formula("D2","=RAND()")
            formula("E2","=TODAY()")
            formula("F2","=NOW()")
        else:
            ws.append(["시작일 일련번호","근무일 수","완료일 일련번호"])
            start=46023+rng.randint(0,300)
            for i in range(5):
                ws.append([start+7*i,rng.randint(1,12)])
            ws["E1"],ws["E2"],ws["E3"]="추가 휴일",start+3,start+10
            question="C2:C6에 WORKDAY로 A열 시작일에서 B열 근무일 수 이후 날짜를 구하세요. 토·일요일과 E2:E3의 추가 휴일을 제외하고 휴일 범위는 절대 참조로 고정하세요. 날짜는 Excel 일련번호입니다."
            for i in range(2,7):
                formula(f"C{i}",f"=WORKDAY(A{i},B{i},$E$2:$E$3)")
    elif topic == "excel.basic-layout":
        from openpyxl.styles import Alignment, Border, Side, Protection
        ws.append(["상품","수량","금액"])
        for i in range(5):
            ws.append([f"상품{i+1}",rng.randint(1,20),rng.randint(10,99)*100])
        if variant==1:
            fmt='#,##0"원"'
            question='C2:C6에 천 단위 구분 기호와 숫자 뒤에 원을 표시하는 사용자 지정 서식 #,##0"원"을 적용하세요. 원래 숫자는 유지하세요.'
            for i in range(2,7):
                style(f"C{i}","number_format",fmt)
        elif variant==2:
            question="A1:C1의 가로·세로 가운데 정렬과 자동 줄 바꿈을 설정하세요. 셀을 병합하지 마세요."
            for col in "ABC":
                cell=col+"1"
                checks.append(dict(kind="alignment",cell=cell,horizontal="center",vertical="center",wrap_text=True))
                if solved:
                    ws[cell].alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
        elif variant==3:
            question="A1:C6의 모든 셀 네 방향에 가는 실선 테두리를 적용하세요. 원본 값을 유지하세요."
            for row in ws["A1:C6"]:
                for cell in row:
                    checks.append(dict(kind="border",cell=cell.coordinate,value="thin"))
                    if solved:
                        side=Side(style="thin")
                        cell.border=Border(left=side,right=side,top=side,bottom=side)
        else:
            question="B2:B6만 잠금 해제하고 나머지 실습 범위 A1:C6은 잠금 유지한 뒤 암호 없이 시트 보호를 설정하세요. 파일 암호는 설정하지 마세요."
            checks.append(dict(kind="sheet-protection",ref="A1:C6",unlocked="B2:B6"))
            if solved:
                for cell in ws["B2:B6"]:
                    cell[0].protection=Protection(locked=False)
                ws.protection.sheet=True
    elif topic == "excel.data-cleaning":
        def result_grid(ref,rows):
            checks.append(dict(kind="result-grid",ref=ref,rows=rows))
            if solved:
                for dest,values in zip(ws[ref],rows):
                    for cell,value in zip(dest,values):
                        cell.value=value
        if variant==1:
            ws.append(["ID","지역","매출"])
            records=[["P1","서울",70],["P2","수원",95],["P3","서울",69],
                     ["P4","서울",rng.randint(71,99)],["P5","수원",60],["P6","서울",rng.randint(40,68)]]
            for row in records:
                ws.append(row)
            ws["E1"],ws["F1"],ws["E2"],ws["F2"]="지역","매출","서울",">=70"
            question="고급 필터에서 목록 A1:C7, 조건 E1:F2를 사용하여 서울이고 매출 70 이상인 행을 H1:J7 영역에 다른 장소로 복사하세요. 머리글과 원래 순서를 유지하고 나머지 출력 셀은 비워 두세요."
            rows=[["ID","지역","매출"]]+[r for r in records if r[1]=="서울" and r[2]>=70]
            result_grid("H1:J7",rows+[[None]*3 for _ in range(7-len(rows))])
        elif variant==2:
            ws.append(["ID","지역","매출"])
            # Keep a non-Seoul row on the inclusive threshold, otherwise
            # an incorrect >90 condition yields the same OR output.
            records=[["P1","서울",70],["P2","수원",95],["P3","서울",69],
                     ["P4","서울",rng.randint(71,99)],["P5","수원",60],["P6","수원",90]]
            for row in records:
                ws.append(row)
            ws["E1"],ws["F1"],ws["E2"],ws["F3"]="지역","매출","서울",">=90"
            question="고급 필터에서 목록 A1:C7, 조건 E1:F3을 사용하여 서울이거나 매출 90 이상인 행을 H1:J7 영역에 다른 장소로 복사하세요. 머리글과 원래 순서를 유지하고 나머지 출력 셀은 비워 두세요."
            rows=[["ID","지역","매출"]]+[r for r in records if r[1]=="서울" or r[2]>=90]
            result_grid("H1:J7",rows+[[None]*3 for _ in range(7-len(rows))])
        elif variant==3:
            ws.append(["원본 코드"])
            records=[[rng.choice(("AB","CD","EF")),str(rng.randint(100,999)),rng.choice(("A","B"))] for _ in range(5)]
            for row in records:
                ws.append(["-".join(row)])
            ws["C1"],ws["D1"],ws["E1"]="분류","번호","등급"
            question="A2:A6을 텍스트 나누기에서 하이픈(-) 구분 기호로 분리하여 C2:E6에 출력하세요. 번호는 일반 형식의 숫자로 변환하고 A열은 보존하세요."
            result_grid("C2:E6",[[a,int(b),c] for a,b,c in records])
        else:
            ws.append(["코드","상품","수량"])
            n=rng.randint(1,20)
            records=[["A","사과",n],["B","배",3],["A","사과",n+1],["C","귤",5],["B","배",7],["D","포도",8]]
            for row in records:
                ws.append(row)
            question="원본 A1:C7을 E1:G7에 복사한 후 코드 열 기준 중복 제거를 하세요. 처음 등장한 행과 머리글, 순서를 유지하고 남은 출력 셀은 비워 두세요."
            rows=[["코드","상품","수량"]]+[records[i] for i in (0,1,3,5)]
            result_grid("E1:G7",rows+[[None]*3 for _ in range(7-len(rows))])
    elif topic == "excel.presentation-advanced":
        from openpyxl.formatting.rule import FormulaRule
        if variant in (1,2):
            ws.append(["학생","점수","반"])
            for i,(score,group) in enumerate(((69,"A"),(70,"B"),(70,"A"),(91,"A"),(95,"B")),1):
                ws.append([f"학생{i}",score if score<=70 else rng.randint(80,99),group])
            ws["E1"],ws["E2"]="기준",70
            if variant==1:
                expression='$B2>=$E$2'
                question="A2:C6 전체에 수식 기반 조건부 서식 규칙 하나를 설정하세요. 각 행의 B열 점수가 E2 이상일 때 그 행 전체를 연한 빨강(FFC7CE) 단색으로 채우세요. 기준 셀 E2는 절대참조로 고정하세요."
            else:
                expression='AND($B2>=$E$2,$C2="A")'
                question='A2:C6 전체에 수식 기반 조건부 서식 규칙 하나를 설정하세요. AND를 사용하여 각 행의 B열 점수가 E2 이상이고 C열이 "A"일 때 행 전체를 연한 빨강(FFC7CE) 단색으로 채우세요. E2는 절대참조로 고정하세요.'
            checks.append(dict(kind="conditional-expression",ref="A2:C6",accepted=["="+expression],rgb="FFFFC7CE"))
            if solved:
                ws.conditional_formatting.add("A2:C6",FormulaRule(formula=[expression],
                    fill=PatternFill(patternType="solid",fgColor="FFFFC7CE")))
        else:
            ws.append(["월","매출"])
            for i in range(4):
                ws.append([f"{i+1}월",rng.randint(10,99)*100])
            kind="bar" if variant==3 else "line"
            title="월별 매출" if variant==3 else "매출 추이"
            question=f'A1:B5를 사용하여 {"묶은 세로 막대형" if variant==3 else "기본 꺾은선형"} 차트 1개를 만드세요. 차트 제목 "{title}", 가로축 제목 "월", 세로축 제목 "매출"을 설정하고 범례는 {"아래쪽" if variant==3 else "표시하지 않도록"} 설정하세요.'
            checks.append(dict(kind="chart",chart=kind,values="B2:B5",categories="A2:A5",
                               title=title,x_title="월",y_title="매출",legend="b" if variant==3 else None,
                               series_title="B1"))
            if solved:
                chart=BarChart() if variant==3 else LineChart()
                if variant==3:
                    chart.type="col"
                    chart.grouping="clustered"
                    chart.legend.position="b"
                else:
                    chart.grouping="standard"
                    chart.legend=None
                chart.title=title
                chart.x_axis.title="월"
                chart.y_axis.title="매출"
                chart.add_data(Reference(ws,min_col=2,min_row=1,max_row=5),titles_from_data=True)
                chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=5))
                ws.add_chart(chart,"D2")
    elif topic == "excel.validation":
        from openpyxl.worksheet.datavalidation import DataValidation
        ws.append(["상품","입력값"])
        for i in range(5):
            ws.append([f"상품{i+1}"])
        if variant==1:
            question="B2:B6에 1 이상 20 이하 정수만 허용하고, 빈 셀을 허용하며 잘못된 값 입력 시 중지 오류를 표시하는 유효성 검사 하나를 설정하세요."
            rule=dict(kind="validation",ref="B2:B6",validation_type="whole",operator="between",
                      formula1="1",formula2="20")
        else:
            question='B2:B6에 목록 직접 입력 방식으로 "대기,진행,완료"를 선택하도록 설정하세요. 빈 셀 허용, 드롭다운 표시, 잘못된 값에는 중지 오류를 표시하세요.'
            rule=dict(kind="validation",ref="B2:B6",validation_type="list",operator=None,
                      formula1='"대기,진행,완료"',formula2=None)
        checks.append(rule)
        if solved:
            dv=DataValidation(type=rule["validation_type"],operator=rule["operator"],
                formula1=rule["formula1"],formula2=rule["formula2"],allow_blank=True,
                showErrorMessage=True,errorStyle="stop",showDropDown=False)
            ws.add_data_validation(dv)
            dv.add(rule["ref"])
    elif topic == "excel.print-layout":
        ws.append(["상품","수량","단가"])
        for i in range(5):
            ws.append([f"상품{i+1}",rng.randint(1,20),rng.randint(10,99)*100])
        orientation="landscape" if variant==1 else "portrait"
        question=f"A4 용지, {'가로' if variant==1 else '세로'} 방향, 인쇄 영역 A1:C6, 반복할 행 1행을 설정하세요. 실제 인쇄하지 마세요."
        checks.extend([dict(kind="page-setting",prop="orientation",value=orientation),
                       dict(kind="page-setting",prop="paperSize",value=str(ws.PAPERSIZE_A4)),
                       dict(kind="page-setting",prop="print_area",value="$A$1:$C$6"),
                       dict(kind="page-setting",prop="print_title_rows",value="$1:$1")])
        if solved:
            ws.page_setup.orientation=orientation
            ws.page_setup.paperSize=ws.PAPERSIZE_A4
            ws.print_area="A1:C6"
            ws.print_title_rows="1:1"
    elif topic == "excel.advanced":
        ws.append(["상품코드","상품","가격"])
        for i in range(4):
            ws.append([101+i,f"상품{i+1}",rng.randint(10,99)*100])
        ws["E1"],ws["E2"],ws["F1"] = "검색 코드",rng.randint(101,104),"가격"
        if variant == 1:
            question = "F2에 VLOOKUP의 정확 일치 방식으로 E2 코드의 가격을 구하세요."
            formula("F2","=VLOOKUP(E2,A2:C5,3,FALSE)","=VLOOKUP(E2,A2:C5,3,0)",
                    "=VLOOKUP(E2,$A$2:$C$5,3,FALSE)","=VLOOKUP(E2,$A$2:$C$5,3,0)")
        elif variant==2:
            question = "F2에 INDEX와 MATCH(정확 일치)를 함께 사용해 E2 코드의 가격을 구하세요."
            formula("F2","=INDEX(C2:C5,MATCH(E2,A2:A5,0))",
                    "=INDEX($C$2:$C$5,MATCH(E2,$A$2:$A$5,0))")
        elif variant==3:
            ws["E2"]=999
            question='F2에 IFERROR와 정확 일치 VLOOKUP을 사용해 검색 코드가 없으면 "없음"을 표시하세요.'
            formula("F2",'=IFERROR(VLOOKUP(E2,A2:C5,3,FALSE),"없음")',
                    '=IFERROR(VLOOKUP(E2,A2:C5,3,0),"없음")')
        elif variant==4:
            ws["E4"]="기준 가격"
            ws["E5"]=5000
            ws["F1"]="개수"
            question="F2에 COUNTIFS로 A2:A5 코드가 E2 이상이고 C2:C5 가격이 E5 이상인 상품 수를 구하세요."
            formula("F2",'=COUNTIFS(A2:A5,">="&E2,C2:C5,">="&E5)',
                    '=COUNTIFS($A$2:$A$5,">="&$E$2,$C$2:$C$5,">="&$E$5)')
        elif variant==5:
            ws["F1"]="순위"
            question="F2:F5에 RANK.EQ로 각 행의 가격(C2:C5)을 내림차순 순위로 계산하세요. 비교 범위는 절대 참조로 고정하세요."
            for i in range(2,6):
                formula(f"F{i}",f"=RANK.EQ(C{i},$C$2:$C$5,0)",f"=_xlfn.RANK.EQ(C{i},$C$2:$C$5,0)")
        elif variant==6:
            ws["E4"]="기준 가격"
            ws["E5"]=5000
            ws["F1"]="합계"
            question="F2에 SUMIFS로 코드가 E2 이상이고 가격이 E5 이상인 상품의 가격 합계를 구하세요."
            formula("F2",'=SUMIFS(C2:C5,A2:A5,">="&E2,C2:C5,">="&E5)',
                    '=SUMIFS($C$2:$C$5,$A$2:$A$5,">="&$E$2,$C$2:$C$5,">="&$E$5)')
        elif variant==7:
            ws["E2"]=999
            ws["E3"]=rng.randint(101,104)
            ws["F1"],ws["G1"]="조회 가격","정확 일치 위치"
            question='F2:F3에 XLOOKUP으로 E열 코드의 가격을 정확 일치 조회하고 없으면 "없음"을 표시하세요. G3에 XMATCH로 E3의 A2:A5 내 정확 일치 위치를 구하세요. 검색·반환 범위는 절대 참조로 고정하세요.'
            for i in (2,3):
                formula(f"F{i}",f'=XLOOKUP(E{i},$A$2:$A$5,$C$2:$C$5,"없음",0)',
                        f'=_xlfn.XLOOKUP(E{i},$A$2:$A$5,$C$2:$C$5,"없음",0)',
                        f'=XLOOKUP(E{i},$A$2:$A$5,$C$2:$C$5,"없음")',
                        f'=_xlfn.XLOOKUP(E{i},$A$2:$A$5,$C$2:$C$5,"없음")')
            formula("G3","=XMATCH(E3,$A$2:$A$5,0)","=_xlfn.XMATCH(E3,$A$2:$A$5,0)",
                    "=XMATCH(E3,$A$2:$A$5)","=_xlfn.XMATCH(E3,$A$2:$A$5)")
        elif variant==8:
            ws["H1"],ws["I1"]="상품 설명","판정"
            for i,prefix in enumerate(("특가","일반","특가","일반"),2):
                ws[f"H{i}"]=f"{prefix} 상품 {rng.randint(10,99)}"
            ws["K1"],ws["K2"]="검색어","특가"
            question='I2:I5에 SEARCH, ISNUMBER, IF를 조합해 H열 설명에 K2 검색어가 있으면 "대상", 없으면 "제외"를 표시하세요. K2는 절대 참조로 고정하세요.'
            for i in range(2,6):
                formula(f"I{i}",f'=IF(ISNUMBER(SEARCH($K$2,H{i})),"대상","제외")')
        elif variant==9:
            ws["H1"],ws["I1"],ws["J1"],ws["K1"]="대출 원금","월 이자율","개월 수","월 상환액(유출)"
            for i in range(2,6):
                ws[f"H{i}"]=rng.randint(10,50)*100000
                ws[f"I{i}"]=rng.choice((0.003,0.004,0.005))
                ws[f"J{i}"]=rng.choice((12,24,36))
            question="K2:K5에 PMT를 사용해 H열 원금, I열 월 이자율, J열 개월 수로 매월 말 동일 금액을 상환할 때의 현금 유출액(음수)을 계산하세요. 잔존 원금은 0이며 월 이자율을 다시 12로 나누지 마세요."
            for i in range(2,6):
                formula(f"K{i}",f"=PMT(I{i},J{i},H{i})",f"=PMT(I{i},J{i},H{i},0)",f"=PMT(I{i},J{i},H{i},0,0)")
        elif variant==10:
            ws["H1"]="검사 값"
            for i,v in enumerate((None,"문자",True,rng.randint(1,99),0),2):
                ws[f"H{i}"]=v
            for col,fn in zip("IJKLM",("ISBLANK","ISTEXT","ISLOGICAL","ISNONTEXT","TYPE")):
                ws[f"{col}1"]=fn
                for i in range(2,7):
                    formula(f"{col}{i}",f"={fn}(H{i})")
            question="I2:M6에 H열 값을 ISBLANK, ISTEXT, ISLOGICAL, ISNONTEXT, TYPE 순서로 검사하세요. 빈 셀과 숫자 0을 바꾸지 마세요."
        elif variant==11:
            ws["H1"],ws["I1"]="정수","분자"
            for i,v in enumerate((0,2,3,-4,5),2):
                ws[f"H{i}"]=v
                ws[f"I{i}"]=rng.randint(1,99)
            for col,fn in (("J","ISEVEN"),("K","ISODD"),("L","ISERR"),("M","ISERROR")):
                ws[f"{col}1"]=fn
                for i in range(2,7):
                    arg=f"H{i}" if col in ("J","K") else f"I{i}/H{i}"
                    formula(f"{col}{i}",f"={fn}({arg})")
            question="J2:K6에 H열 정수의 짝수·홀수 여부를 ISEVEN, ISODD로 검사하세요. L2:M6에는 I열을 H열로 나눈 식의 오류 여부를 ISERR, ISERROR로 각각 검사하세요. 0으로 나누는 행도 유지하세요."
        elif variant==12:
            for col,title in zip("HIJKLMNOP",("코드","비교 코드","숫자 텍스트","반복 횟수","대소문자 포함 일치","앞 두 문자 교체","반복","숫자 변환","결합")):
                ws[f"{col}1"]=title
            for i,prefix in enumerate(("AB","cd","EF","gh"),2):
                code=f"{prefix}{rng.randint(10,99)}"
                ws[f"H{i}"]=code
                ws[f"I{i}"]=code.swapcase() if i%2 else code
                ws[f"J{i}"]=str(rng.randint(100,999))
                ws[f"K{i}"]=rng.randint(1,3)
                formula(f"L{i}",f"=EXACT(H{i},I{i})")
                formula(f"M{i}",f'=REPLACE(H{i},1,2,"ZZ")')
                formula(f"N{i}",f'=REPT("*",K{i})')
                formula(f"O{i}",f"=VALUE(J{i})")
                formula(f"P{i}",f'=CONCAT(H{i},"-",J{i})',f'=_xlfn.CONCAT(H{i},"-",J{i})')
            question='L2:P5에 EXACT로 H·I열의 대소문자 포함 일치, REPLACE로 H열 첫 두 문자를 ZZ로 교체, REPT로 "*"를 K열 횟수만큼 반복, VALUE로 J열을 숫자로 변환, CONCAT으로 H열과 "-"와 J열을 결합하세요.'
        elif variant==13:
            for col,title in zip("HIJKLMNO",("기간 이자율","기간 수","기간말 납입액(유출)","미래 가치","현재 가치","1기 유입","2기 유입","3기 유입")):
                ws[f"{col}1"]=title
            for i in range(2,6):
                ws[f"H{i}"]=rng.choice((0.01,0.02,0.04))
                ws[f"I{i}"]=rng.choice((6,12,24))
                ws[f"J{i}"]=-rng.randint(10,99)*1000
                for col in "MNO":
                    ws[f"{col}{i}"]=rng.randint(10,99)*1000
                formula(f"K{i}",f"=FV(H{i},I{i},J{i})",f"=FV(H{i},I{i},J{i},0)",f"=FV(H{i},I{i},J{i},0,0)")
                formula(f"L{i}",f"=PV(H{i},I{i},J{i})",f"=PV(H{i},I{i},J{i},0)",f"=PV(H{i},I{i},J{i},0,0)")
                formula(f"P{i}",f"=NPV(H{i},M{i}:O{i})")
            ws["P1"]="3기 유입 현재가치"
            question="K2:K5에 FV, L2:L5에 PV로 H열 기간 이자율, I열 기간 수, J열 기간말 납입액(음수)의 미래가치와 현재가치를 각각 구하세요. FV의 초기 금액 및 PV의 최종 잔액은 0입니다. P2:P5에는 NPV로 H열 이자율과 M:O의 세 기간말 유입의 현재가치를 구하세요(0기 투자금 없음)."
        elif variant==14:
            for col,title in zip("HIJKLM",("취득가","잔존가","내용연수","경과 연도","정액법","연수합계법")):
                ws[f"{col}1"]=title
            for i in range(2,6):
                life=rng.randint(4,8)
                ws[f"H{i}"]=rng.randint(10,30)*100000
                ws[f"I{i}"]=rng.randint(1,5)*100000
                ws[f"J{i}"]=life
                ws[f"K{i}"]=rng.randint(1,life)
                formula(f"L{i}",f"=SLN(H{i},I{i},J{i})")
                formula(f"M{i}",f"=SYD(H{i},I{i},J{i},K{i})")
            question="L2:L5에 SLN으로 연간 정액법 감가상각비, M2:M5에 SYD로 K열의 경과 연도에 해당하는 연수합계법 감가상각비를 구하세요. 취득가·잔존가·내용연수는 H:I:J열입니다."
        elif variant==15:
            for col,title in zip("HIJ",("거래ID","지역","수량")):
                ws[f"{col}1"]=title
            for i,region in enumerate(("서울","수원","서울","서울","수원"),2):
                ws[f"H{i}"]=100+i
                ws[f"I{i}"]=region
                ws[f"J{i}"]=rng.randint(1,20)
            ws["L1"],ws["L2"]="거래ID",103
            ws["M1"],ws["M2"]="지역","서울"
            for i,fn in enumerate(("DGET","DPRODUCT","DSTDEV","DVAR"),2):
                ws[f"O{i}"]=fn
                criteria="L1:L2" if fn=="DGET" else "M1:M2"
                formula(f"P{i}",f'={fn}(H1:J6,"수량",{criteria})',f'={fn}(H1:J6,3,{criteria})')
            question="P2에 DGET으로 거래ID 조건 L1:L2에 유일하게 맞는 수량을 조회하세요. P3:P5에 DPRODUCT, DSTDEV, DVAR로 지역 조건 M1:M2에 맞는 수량의 곱, 표본 표준편차, 표본 분산을 구하세요. 데이터베이스는 H1:J6입니다."
        elif variant==16:
            from datetime import date,timedelta
            start=date(2027,1,1)+timedelta(days=rng.randint(0,200))
            for col,title in zip("HIJKLM",("날짜 문자열","종료일 일련번호","변환 날짜","근무일 수","주 번호","휴일 일련번호")):
                ws[f"{col}1"]=title
            epoch=date(1899,12,30)
            ws["M2"]=(start+timedelta(days=3)-epoch).days
            for i in range(2,6):
                d=start+timedelta(days=7*(i-2))
                ws[f"H{i}"]=d.isoformat()
                ws[f"I{i}"]=(d+timedelta(days=rng.randint(7,14))-epoch).days
                formula(f"J{i}",f"=DATEVALUE(H{i})")
                formula(f"K{i}",f"=NETWORKDAYS(J{i},I{i},$M$2)")
                formula(f"L{i}",f"=WEEKNUM(J{i},2)")
            question="J2:J5에 DATEVALUE로 ISO 날짜 문자열을 날짜 일련번호로 변환하세요. K2:K5에 NETWORKDAYS로 J열 시작일부터 I열 종료일까지 토·일요일과 M2 휴일을 제외한 근무일 수를 구하세요. L2:L5에 WEEKNUM으로 월요일 시작(유형 2) 주 번호를 구하세요. 날짜 문자열 인식은 Office 언어 설정에 따라 달라질 수 있습니다."
        elif variant==17:
            ws["H1"]="양수 측정값"
            for i in range(2,7):
                ws[f"H{i}"]=rng.randint(10,99)
            question="J2에 GEOMEAN, J3에 HARMEAN으로 H2:H6의 기하·조화평균을 구하고 J4에는 PERCENTILE.INC로 포함 방식 75번째 백분위수를 구하세요."
            formula("J2","=GEOMEAN(H2:H6)")
            formula("J3","=HARMEAN(H2:H6)")
            formula("J4","=PERCENTILE.INC(H2:H6,0.75)","=_xlfn.PERCENTILE.INC(H2:H6,0.75)")
        elif variant==18:
            for col,title in zip("HIJKLMNOPQ",("양수","작은 정수","부호 있는 수","지수함수","계승","제곱근","부호","몫","곱","원주율 배수")):
                ws[f"{col}1"]=title
            for i in range(2,6):
                ws[f"H{i}"]=rng.randint(1,9)
                ws[f"I{i}"]=rng.randint(2,5)
                ws[f"J{i}"]=rng.choice((-1,0,1))*rng.randint(1,9)
                for col,fn,arg in (("K","EXP",f"H{i}"),("L","FACT",f"I{i}"),("M","SQRT",f"H{i}"),("N","SIGN",f"J{i}"),("O","QUOTIENT",f"H{i},I{i}"),("P","PRODUCT",f"H{i},I{i}")):
                    formula(f"{col}{i}",f"={fn}({arg})")
                formula(f"Q{i}",f"=PI()*H{i}")
            question="K:Q열 2~5행에 EXP(H열), FACT(I열), SQRT(H열), SIGN(J열), QUOTIENT(H열,I열), PRODUCT(H열,I열), PI()와 H열의 곱을 각각 계산하세요."
        elif variant==19:
            ws["H1"],ws["I1"]="행 번호","열 번호"
            for i in range(2,6):
                ws[f"H{i}"]=rng.randint(2,20)
                ws[f"I{i}"]=rng.randint(1,8)
                formula(f"J{i}",f"=ADDRESS(H{i},I{i},1)")
                formula(f"K{i}",f'=CELL("row",H{i})')
            formula("L2","=AREAS(H2:I5)")
            question='J2:J5에 ADDRESS로 H열 행·I열 열의 절대 주소 문자열을 구하세요. K2:K5에 CELL의 영문 정보 유형 "row"로 H열 각 셀의 행 번호를 구하고 L2에는 AREAS로 연속 범위 H2:I5의 영역 개수를 구하세요. CELL의 언어별 동작은 실제 Excel에서 별도 확인합니다.'
        elif variant==20:
            for col,title in zip("HIJKLM",("구간 하한","반환값","조회 기준","주소 문자열","이동 행 수","조회 결과")):
                ws[f"{col}1"]=title
            for i,bound in enumerate((0,50,70,90),2):
                ws[f"H{i}"]=bound
                ws[f"I{i}"]=rng.randint(10,99)
                ws[f"J{i}"]=rng.randint(bound,min(99,bound+8))
                ws[f"K{i}"]=f"I{i}"
                ws[f"L{i}"]=i-2
                formula(f"M{i}",f"=LOOKUP(J{i},$H$2:$H$5,$I$2:$I$5)")
                formula(f"N{i}",f"=INDIRECT(K{i})")
                formula(f"O{i}",f"=OFFSET($I$2,L{i},0)")
            ws["N1"],ws["O1"]="주소의 값","이동 후 값"
            question="M2:M5에 LOOKUP으로 J열 기준에 대응하는 오름차순 구간표 H2:I5의 값을 구하세요. N2:N5는 INDIRECT로 K열의 같은 시트 주소를 참조하고 O2:O5는 OFFSET으로 I2에서 L열만큼 아래로 이동한 셀 값을 가져오세요. 외부 파일이나 다른 시트는 참조하지 마세요."
        elif variant==21:
            ws["H1"],ws["I1"]="수치","두 자리 표시 문자"
            for i in range(2,6):
                ws[f"H{i}"]=rng.randint(100000,999999)/80
                formula(f"I{i}",f"=FIXED(H{i},2,FALSE)",f"=FIXED(H{i},2,0)")
            question="I2:I5에 FIXED로 H열 수치를 소수 두 자리와 천 단위 구분 기호가 있는 텍스트로 변환하세요. 숫자 표시 형식만 바꾸는 작업은 아닙니다."
        else:
            ws["H1"]="2×2 행렬"
            ws["H2"],ws["I2"],ws["H3"],ws["I3"]=rng.randint(2,5),rng.randint(1,4),0,rng.randint(2,5)
            ws["K1"]="행렬식"
            formula("K2","=MDETERM(H2:I3)")
            question="K2에 MDETERM으로 H2:I3의 2×2 행렬식을 구하세요. 역행렬이나 행렬 전체 결과를 반환하는 것이 아닙니다."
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
    elif topic == "excel.conditional":
        ws.append(["이름","점수"])
        for i, score in enumerate(rng.sample(range(40,100),5),1):
            ws.append([f"학생{i}",score])
        ws["D1"],ws["D2"]="기준",70
        operator="greaterThanOrEqual" if variant==1 else "lessThan"
        rgb="FFFFC7CE" if variant==1 else "FFC6EFCE"
        relation="이상" if variant==1 else "미만"
        color="연한 빨강(FFC7CE)" if variant==1 else "연한 초록(C6EFCE)"
        question=f"B2:B6에 D2 값 {relation}인 셀을 {color} 단색 채우기로 표시하는 셀 값 조건부 서식 규칙 하나를 설정하세요. 기준값은 D2의 행을 고정한 참조($D$2 또는 D$2)로 지정하세요."
        checks.append(dict(kind="conditional",ref="B2:B6",operator=operator,formula="$D$2",rgb=rgb))
        if solved:
            ws.conditional_formatting.add("B2:B6",CellIsRule(operator=operator,formula=["$D$2"],
                fill=PatternFill(patternType="solid",fgColor=rgb)))
    elif topic == "excel.sort":
        ws.append(["ID","지역","수량"])
        records=[[f"P{i+1}", "서울" if i%2 else "수원", q]
                 for i,q in enumerate(rng.sample(range(1,30),6))]
        # Start in an order different from either target order.
        by_region={"서울":0,"수원":1}
        if variant==1:
            ordered=sorted(records,key=lambda r:(by_region[r[1]],-r[2]))
            question="A2:C7의 행 전체를 지역 오름차순(서울→수원), 수량 내림차순으로 정렬하세요. 머리글 및 원본 값은 유지하세요."
        else:
            ordered=sorted(records,key=lambda r:(r[2],r[0]))
            question="A2:C7의 행 전체를 수량 오름차순으로 정렬하세요. 머리글 및 원본 값은 유지하세요."
        initial=records[:]
        if initial==ordered:
            initial.reverse()
        for row in ordered if solved else initial:
            ws.append(row)
        checks.append(dict(kind="sort",ref="A2:C7",rows=ordered))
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

    elif topic in ("excel.integrated","excel.integrated-advanced"):
        # One workbook, multiple observable requirements; never compute formulas here.
        def headers(cells):
            for c in cells:
                style(c,"bold",True)
        def filter_range(ref):
            checks.append(dict(kind="autofilter",ref=ref))
            if solved:
                ws.auto_filter.ref=ref
        def chart_range(kind,val_col,cat_col,last,anchor):
            from openpyxl.utils import get_column_letter
            val=get_column_letter(val_col)
            cat=get_column_letter(cat_col)
            checks.append(dict(kind="chart",chart=kind,values=f"{val}2:{val}{last}",categories=f"{cat}2:{cat}{last}"))
            if solved:
                ch=BarChart() if kind=="bar" else LineChart()
                if kind=="bar":
                    ch.type="col"
                    ch.grouping="clustered"
                else:
                    ch.grouping="standard"
                ch.add_data(Reference(ws,min_col=val_col,min_row=1,max_row=last),titles_from_data=True)
                ch.set_categories(Reference(ws,min_col=cat_col,min_row=2,max_row=last))
                ws.add_chart(ch,anchor)
        if topic=="excel.integrated" and variant==1:
            ws.append(["상품","수량","단가","할인 후 매출"])
            for i in range(6):
                ws.append([f"상품{i+1}",rng.randint(1,12),rng.randint(20,99)*100])
            ws["F1"],ws["F2"]="할인율",0.1
            ws["A9"]="매출 합계"
            for i in range(2,8):
                formula(f"D{i}",f"=B{i}*C{i}*(1-$F$2)",f"=C{i}*B{i}*(1-$F$2)")
                style(f"D{i}","number_format","#,##0")
            formula("D9","=SUM(D2:D7)","=SUM($D$2:$D$7)")
            style("D9","number_format","#,##0")
            headers(("A1","B1","C1","D1"))
            filter_range("A1:D7")
            chart_range("bar",4,1,7,"H2")
            question=("매출 보고서를 완성하세요. ① D2:D7에 수량×단가×(1-할인율), F2 절대 참조. "
                      "② D9에 SUM으로 매출 합계. ③ A1:D1 굵게, D2:D7 및 D9 표시 형식 #,##0. "
                      "④ A1:D7 자동 필터(조건 없음). ⑤ 상품별 할인 후 매출의 묶은 세로 막대형 차트 1개. 원본 값은 유지하세요.")
        elif topic=="excel.integrated":
            ws.append(["학생","점수","판정","기준"])
            for i,score in enumerate(rng.sample(range(40,100),6),1):
                ws.append([f"학생{i}",score])
            ws["D2"]=70
            ws["A9"],ws["A10"]="합격 인원","평균"
            for i in range(2,8):
                formula(f"C{i}",f'=IF(B{i}>=$D$2,"합격","재시험")')
            formula("B9",'=COUNTIF(B2:B7,">="&$D$2)','=COUNTIF($B$2:$B$7,">="&$D$2)')
            formula("B10","=AVERAGE(B2:B7)","=AVERAGE($B$2:$B$7)")
            style("B10","number_format","0.00")
            headers(("A1","B1","C1"))
            checks.append(dict(kind="conditional",ref="B2:B7",operator="greaterThanOrEqual",formula="$D$2",rgb="FFFFC7CE"))
            if solved:
                ws.conditional_formatting.add("B2:B7",CellIsRule(operator="greaterThanOrEqual",formula=["$D$2"],
                    fill=PatternFill(patternType="solid",fgColor="FFFFC7CE")))
            filter_range("A1:C7")
            chart_range("bar",2,1,7,"F2")
            question=("성적 보고서를 완성하세요. ① C2:C7에 IF로 D2 이상은 합격, 미만은 재시험(D2 절대 참조). "
                      "② B9에 COUNTIF로 합격 인원, B10에 AVERAGE로 평균. ③ A1:C1 굵게, B10 표시 형식 0.00. "
                      "④ B2:B7에서 기준 이상인 셀을 연한 빨강(FFC7CE)으로 표시하는 셀 값 규칙 하나(D2 행 고정). "
                      "⑤ A1:C7 자동 필터(조건 없음). ⑥ 학생별 점수 묶은 세로 막대형 차트 1개. 원본 값은 유지하세요.")
        else:
            ws.append(["상품코드","수량","단가","매출","순위"])
            ws["H1"],ws["I1"],ws["J1"]="코드","상품","가격"
            for i in range(2,6):
                ws[f"H{i}"],ws[f"I{i}"],ws[f"J{i}"]=99+i,f"상품{i-1}",rng.randint(30,99)*100
            codes=[101,102,103,104,101,103] if variant==1 else [101,999,103,104,102,999]
            for i,code in enumerate(codes,2):
                ws[f"A{i}"],ws[f"B{i}"]=code,rng.randint(1,10)
                lookup=f"VLOOKUP(A{i},$H$2:$J$5,3,"
                if variant==1:
                    formula(f"C{i}",f"={lookup}FALSE)",f"={lookup}0)")
                else:
                    formula(f"C{i}",f"=IFERROR({lookup}FALSE),0)",f"=IFERROR({lookup}0),0)")
                formula(f"D{i}",f"=B{i}*C{i}",f"=C{i}*B{i}")
                style(f"D{i}","number_format","#,##0")
                formula(f"E{i}",f"=RANK.EQ(D{i},$D$2:$D$7,0)",f"=_xlfn.RANK.EQ(D{i},$D$2:$D$7,0)")
            headers(("A1","B1","C1","D1","E1"))
            filter_range("A1:E7")
            if variant==1:
                ws["F1"],ws["F2"]="기준 매출",10000
                ws["A9"]="기준 이상 매출 합계"
                formula("D9",'=SUMIF(D2:D7,">="&$F$2,D2:D7)',
                        '=SUMIF($D$2:$D$7,">="&$F$2,$D$2:$D$7)')
                question=("상품 매출 분석을 완성하세요. ① C2:C7에 VLOOKUP 정확 일치로 H2:J5에서 단가 조회(표 범위 절대 참조). "
                          "② D2:D7에 수량×단가, E2:E7에 RANK.EQ 내림차순 순위(비교 범위 절대 참조). "
                          "③ D9에 SUMIF로 F2 이상 매출 합계. ④ A1:E1 굵게, D2:D7 표시 형식 #,##0. "
                          "⑤ A1:E7 자동 필터(조건 없음). 원본 값은 유지하세요.")
            else:
                ws["A9"]="미등록 코드 건수"
                formula("D9","=COUNTIF(C2:C7,0)","=COUNTIF($C$2:$C$7,0)")
                question=("미등록 코드가 있는 상품 매출 분석을 완성하세요. ① C2:C7에 IFERROR와 VLOOKUP 정확 일치로 H2:J5에서 "
                          "단가 조회, 코드가 없으면 숫자 0(표 범위 절대 참조). ② D2:D7에 수량×단가, "
                          "E2:E7에 RANK.EQ 내림차순 순위(비교 범위 절대 참조). ③ D9에 COUNTIF로 단가 0인 건수. "
                          "④ A1:E1 굵게, D2:D7 표시 형식 #,##0. ⑤ A1:E7 자동 필터(조건 없음). 원본 값은 유지하세요.")
    formula_cells = {c["cell"] for c in checks if c["kind"]=="formula"}
    from openpyxl.utils.cell import range_boundaries
    output_cells=set()
    for check in checks:
        if check["kind"]=="result-grid":
            output_cells.update(cell.coordinate for row in ws[check["ref"]] for cell in row)
    inputs = {c.coordinate:c.value for row in ws.iter_rows() for c in row
              if c.value is not None and c.coordinate not in formula_cells and c.coordinate not in output_cells
              and not (topic=="excel.sort" and 2<=c.row<=7 and c.column<=3)}
    # Blank numeric source cells are meaningful in COUNT/COUNTA/DCOUNT.
    if topic=="excel.function-library" and variant in (1,10,11,14):
        for row in ws["A2:A6" if variant==1 else "A2:B6"]:
            for cell in row:
                inputs[cell.coordinate]=cell.value
    if topic=="excel.function-library" and variant==18:
        for row in ws["A2:A7"]:
            for cell in row:
                inputs[cell.coordinate]=cell.value
    if topic=="excel.advanced" and variant==10:
        for row in ws["H2:H6"]:
            for cell in row:
                inputs[cell.coordinate]=cell.value
    # Blank criteria cells are part of the original AND/OR contract.
    if topic=="excel.data-cleaning" and variant in (1,2):
        for row in ws["E1:F3" if variant==2 else "E1:F2"]:
            for cell in row:
                inputs[cell.coordinate]=cell.value
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        wb.save(path)
    finally:
        wb.close()
    return dict(question=question,checks=checks,inputs=inputs)

MAX_XML_NODES = 300_000
MAX_XML_DEPTH = 64
MAX_WORKSHEET_ROW = 2000
MAX_WORKSHEET_COL = 128
MAX_MERGED_CELLS = 20_000

def validate_xml(raw,name,remaining):
    """Bound parsing and worksheet allocation before openpyxl loads any XML."""
    from openpyxl.utils.cell import range_boundaries
    parser=expat.ParserCreate(namespace_separator="}")
    depth=0
    nodes=0
    merged=0
    worksheet=name.startswith("xl/worksheets/") and "/_rels/" not in name and name.endswith(".xml")
    def reject(*args):
        raise ValueError("Unsupported XML declaration or external entity")
    def bounds(ref):
        try:
            a,b,c,d=range_boundaries(ref)
            if None in (a,b,c,d) or not (1<=a<=c<=MAX_WORKSHEET_COL and 1<=b<=d<=MAX_WORKSHEET_ROW):
                raise ValueError("Worksheet coordinate exceeds portable limits")
            return (c-a+1)*(d-b+1)
        except (TypeError,ValueError) as exc:
            raise ValueError("Invalid or oversized worksheet coordinate") from exc
    def start(tag,attrs):
        nonlocal depth,nodes,merged
        depth+=1
        nodes+=1
        if depth>MAX_XML_DEPTH or nodes>remaining:
            raise ValueError("Workbook XML complexity exceeds limits")
        local=tag.rsplit("}",1)[-1]
        if local=="Relationship" and attrs.get("TargetMode","").lower()=="external":
            raise ValueError("External workbook relationship")
        if worksheet:
            if local=="c" and "r" in attrs:
                bounds(attrs["r"])
            elif local=="row" and "r" in attrs:
                if not 1<=int(attrs["r"])<=MAX_WORKSHEET_ROW:
                    raise ValueError("Worksheet row exceeds portable limits")
            elif local=="col":
                if not 1<=int(attrs.get("min","1"))<=int(attrs.get("max","1"))<=MAX_WORKSHEET_COL:
                    raise ValueError("Worksheet column exceeds portable limits")
            elif local=="mergeCell":
                merged+=bounds(attrs.get("ref",""))
                if merged>MAX_MERGED_CELLS:
                    raise ValueError("Merged cell allocation exceeds portable limits")
    def end(tag):
        nonlocal depth
        depth-=1
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.StartDoctypeDeclHandler=reject
    parser.EntityDeclHandler=reject
    parser.ExternalEntityRefHandler=reject
    try:
        parser.Parse(raw,True)
    except expat.ExpatError as exc:
        raise ValueError("Malformed workbook XML") from exc
    return nodes

def snapshot_bytes(path):
    path=Path(path)
    if not path.is_file():
        raise ValueError("Workbook missing or too large")
    with path.open("rb") as f:
        data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        raise ValueError("Workbook missing or too large")
    return data

def safe_zip(path):
    data=snapshot_bytes(path)
    validate_archive(data)

def validate_archive(data):
    with ZipFile(BytesIO(data)) as z:
        entries=z.infolist()
        if len(entries)>2048 or sum(i.file_size for i in entries)>MAX_EXPANDED:
            raise ValueError("Workbook archive exceeds limits")
        seen=set()
        nodes=0
        for i in entries:
            name=i.filename.lower()
            if name in seen or i.flag_bits & 1:
                raise ValueError("Duplicate or encrypted workbook archive entry")
            seen.add(name)
            if name.startswith("/") or "\\" in name or ".." in name.split("/"):
                raise ValueError("Unsupported workbook archive path")
            if ("vbaproject" in name or name.startswith(("xl/externallinks/","xl/embeddings/","xl/activex/",
                     "xl/querytables/","xl/macrosheets/","xl/dialogsheets/","xl/connections"))):
                raise ValueError("Unsupported active or external workbook content")
            if name.endswith((".xml",".rels")):
                nodes+=validate_xml(z.read(i),name,MAX_XML_NODES-nodes)

def normalize_formula(s):
    # Fold case outside quoted strings only; preserve literal output and
    # whitespace (Excel spaces can denote reference intersection).
    result=[]
    quoted=False
    for ch in s.strip():
        if ch=='"':
            quoted=not quoted
            result.append(ch)
        else:
            result.append(ch if quoted else ch.upper())
    return "".join(result)

def same_value(actual,expected):
    # bool == 1 in Python, but a Boolean is not the original numeric cell.
    if type(actual) is bool or type(expected) is bool:
        return type(actual) is type(expected) and actual==expected
    if isinstance(actual,(int,float)) and isinstance(expected,(int,float)):
        return isfinite(actual) and isfinite(expected) and actual==expected
    return type(actual) is type(expected) and actual==expected

def local_ref(ref):
    if not isinstance(ref,str) or "!" not in ref:
        return None
    sheet, cells = ref.rsplit("!",1)
    if sheet.strip("'") != "실습":
        return None
    return cells.replace("$","").upper()

def literal_chart_title(title):
    # Read literal rich text only, not cached/formula-linked titles. Avoid treating
    # unrelated fields or paragraph breaks as the requested literal title.
    tx=getattr(title,"tx",None)
    if tx is None or getattr(tx,"strRef",None) is not None:
        return None
    rich=getattr(tx,"rich",None)
    paragraphs=getattr(rich,"p",None)
    if not paragraphs or len(paragraphs)!=1:
        return None
    paragraph=paragraphs[0]
    if getattr(paragraph,"fld",None) or getattr(paragraph,"br",None):
        return None
    runs=getattr(paragraph,"r",None) or []
    return "".join(r.t for r in runs) if runs and all(isinstance(r.t,str) for r in runs) else None


def chart_matches(ws,c):
    from openpyxl.chart import BarChart, LineChart
    charts=ws._charts
    if len(charts)!=1:
        return False
    chart=charts[0]
    if len(getattr(chart,"_charts",[chart]))!=1:
        return False
    if c["chart"]=="bar":
        if not isinstance(chart,BarChart) or chart.type!="col" or chart.grouping!="clustered":
            return False
    elif not isinstance(chart,LineChart) or chart.grouping!="standard":
        return False
    if len(chart.series)!=1:
        return False
    series=chart.series[0]
    val=getattr(getattr(getattr(series,"val",None),"numRef",None),"f",None)
    cat=getattr(series,"cat",None)
    cat_ref=getattr(getattr(cat,"strRef",None),"f",None) or getattr(getattr(cat,"numRef",None),"f",None)
    if local_ref(val)!=c["values"] or local_ref(cat_ref)!=c["categories"]:
        return False
    if "title" in c:
        # OOXML c:delete removes the axis even if its title metadata survives.
        if getattr(chart.x_axis,"delete",None) is True or getattr(chart.y_axis,"delete",None) is True:
            return False
        if (literal_chart_title(chart.title)!=c["title"]
                or literal_chart_title(getattr(chart.x_axis,"title",None))!=c["x_title"]
                or literal_chart_title(getattr(chart.y_axis,"title",None))!=c["y_title"]):
            return False
        legend=chart.legend
        if c["legend"] is None:
            if legend is not None:
                return False
        elif legend is None or legend.position!=c["legend"] or getattr(legend,"legendEntry",None):
            return False
        series_title=getattr(getattr(series,"tx",None),"strRef",None)
        if local_ref(getattr(series_title,"f",None))!=c["series_title"]:
            return False
    return True

def conditional_matches(ws,c):
    rules=list(ws.conditional_formatting)
    if len(rules)!=1 or str(rules[0].sqref)!=c["ref"]:
        return False
    group=ws.conditional_formatting[rules[0]]
    if len(group)!=1:
        return False
    r=group[0]
    if r.type!="cellIs" or r.operator!=c["operator"] or len(r.formula or [])!=1:
        return False
    if r.formula[0].strip().lstrip("=") not in ("D2","$D$2","D$2","$D2"):
        return False
    # Relative reference would shift down the range; require a fixed row.
    if "$2" not in r.formula[0]:
        return False
    fill=getattr(r.dxf,"fill",None)
    if fill is None or fill.patternType!="solid":
        return False
    # Excel may serialize differential fills as fgColor or bgColor.
    for color in (fill.fgColor,fill.bgColor):
        if color.type=="rgb" and color.rgb[-6:].upper()==c["rgb"][-6:]:
            return True
    return False

def conditional_expression_matches(ws,c):
    rules=list(ws.conditional_formatting)
    if len(rules)!=1 or str(rules[0].sqref)!=c["ref"]:
        return False
    group=ws.conditional_formatting[rules[0]]
    if len(group)!=1:
        return False
    r=group[0]
    if r.type!="expression" or len(r.formula or [])!=1:
        return False
    actual=r.formula[0]
    if not isinstance(actual,str):
        return False
    actual=actual if actual.startswith("=") else "="+actual
    if not (normalize_formula(actual) in {normalize_formula(a) for a in c["accepted"]}
            or structurally_equivalent(actual,c["accepted"])):
        return False
    fill=getattr(r.dxf,"fill",None)
    if fill is None or fill.patternType!="solid":
        return False
    # Differential-format serialization differs by producer.
    return any(color.type=="rgb" and color.rgb[-6:].upper()==c["rgb"][-6:]
               for color in (fill.fgColor,fill.bgColor))


def validation_scope_matches(scope, ref):
    from openpyxl.worksheet.cell_range import CellRange
    expected = CellRange(ref)
    covered = set()
    # A single validation rule may serialize one selection as several ranges.
    # Bound ranges by the issued rubric before enumerating the learner scope.
    for part in scope.ranges:
        if not part.issubset(expected):
            return False
        cells = set(part.cells)
        if covered.intersection(cells):
            return False
        covered.update(cells)
    return covered == set(expected.cells)


def validation_matches(ws, check):
    rules=list(ws.data_validations.dataValidation)
    if len(rules)!=1:
        return False
    rule=rules[0]
    # showDropDown=True suppresses the Excel arrow; missing errorStyle means Stop.
    return (validation_scope_matches(rule.sqref,check["ref"]) and rule.type==check["validation_type"]
            and (rule.type=="list" or rule.operator==check["operator"])
            and rule.formula1==check["formula1"] and rule.formula2==check["formula2"]
            and rule.allowBlank is True and rule.showErrorMessage is True
            and rule.errorStyle in (None,"stop")
            and (rule.type!="list" or rule.showDropDown in (None,False)))


def page_setting_matches(ws, check):
    prop=check["prop"]
    if prop=="print_area":
        # openpyxl returns a sheet-qualified range string. Reject unions.
        actual=str(ws.print_area or "")
        return local_ref(actual)==check["value"].replace("$","")
    if prop=="print_title_rows":
        actual=ws.print_title_rows
        return isinstance(actual,str) and actual.replace("$","")==check["value"].replace("$","")
    value=getattr(ws.page_setup,prop)
    return value is not None and str(value)==check["value"]


def inspect(path, task):
    from openpyxl import load_workbook
    from zipfile import BadZipFile
    from openpyxl.utils.exceptions import InvalidFileException
    path=Path(path)
    try:
        data=snapshot_bytes(path)
        validate_archive(data)
        wb=load_workbook(BytesIO(data),read_only=False,data_only=False,keep_links=False)
    except (BadZipFile,InvalidFileException,KeyError,TypeError,IndexError,AttributeError,OverflowError,ET.ParseError,NotImplementedError,RuntimeError) as exc:
        raise ValueError("Unreadable or unsupported workbook") from exc
    try:
        if "실습" not in wb.sheetnames:
            raise ValueError("Practice sheet missing")
        ws=wb["실습"]
        if any(not same_value(ws[cell].value,val) for cell,val in task["inputs"].items()):
            raise ValueError("Original input cells changed; restore before grading")
        results=[]
        for check in task["checks"]:
            kind=check["kind"]
            cell=check.get("cell")
            if kind=="formula":
                actual=ws[cell].value
                if ws[cell].data_type=="f" and isinstance(actual,str) and actual.startswith("="):
                    accepted=check["accepted"]
                    matched=(normalize_formula(actual) in {normalize_formula(a) for a in accepted}
                             or structurally_equivalent(actual,accepted))
                    status="pass" if matched else "unverified"
                elif ws[cell].data_type=="f":
                    status="unverified"
                else:
                    status="fail"
            elif kind=="style":
                obj=ws[cell]
                value=obj.font.bold if check["prop"]=="bold" else obj.number_format
                status="pass" if value==check["value"] else "fail"
            elif kind=="alignment":
                a=ws[cell].alignment
                merged=any(cell in r for r in ws.merged_cells.ranges)
                status="pass" if not merged and (a.horizontal,a.vertical,a.wrap_text)==(check["horizontal"],check["vertical"],check["wrap_text"]) else "fail"
            elif kind=="border":
                b=ws[cell].border
                status="pass" if all(getattr(b,side,None) is not None and getattr(b,side).style==check["value"] for side in ("left","right","top","bottom")) else "fail"
            elif kind=="sheet-protection":
                unlocked={c.coordinate for row in ws[check["unlocked"]] for c in row}
                # No password/hash accepted; the practice must be reversible.
                protected=ws.protection
                no_password=not any(getattr(protected,k,None) for k in ("password","hashValue","saltValue","algorithmName","spinCount"))
                status="pass" if protected.sheet is True and no_password and all(c.protection.locked==(c.coordinate not in unlocked) for row in ws[check["ref"]] for c in row) else "fail"
            elif kind=="result-grid":
                cells=ws[check["ref"]]
                expected=check["rows"]
                matched=len(cells)==len(expected) and all(len(row)==len(values) and all(c.data_type!="f" and same_value(c.value,v) for c,v in zip(row,values)) for row,values in zip(cells,expected))
                status="pass" if matched else "fail"
            elif kind=="autofilter":
                status="pass" if ws.auto_filter.ref==check["ref"] and not ws.auto_filter.filterColumn else "fail"
            elif kind=="conditional":
                status="pass" if conditional_matches(ws,check) else "fail"
            elif kind=="conditional-expression":
                status="pass" if conditional_expression_matches(ws,check) else "fail"
            elif kind=="validation":
                status="pass" if validation_matches(ws,check) else "fail"
            elif kind=="page-setting":
                status="pass" if page_setting_matches(ws,check) else "fail"
            elif kind=="sort":
                rows=[[c.value for c in row] for row in ws[check["ref"]]]
                status="pass" if len(rows)==len(check["rows"]) and all(len(a)==len(b) and all(same_value(x,y) for x,y in zip(a,b)) for a,b in zip(rows,check["rows"])) else "fail"
            elif kind=="chart":
                status="pass" if chart_matches(ws,check) else "fail"
            else:
                raise ValueError("Unsupported rubric")
            result=dict(kind=kind,target=cell or check.get("ref") or check.get("prop") or "chart",status=status)
            # Explain the verification boundary without revealing the private
            # accepted formula, required value or hidden fixture.
            if kind=="formula" and status!="pass":
                if status=="unverified":
                    result["reason"]="formula-structure-unverified"
                    result["guidance"]="수식은 입력되었지만 지원하는 구조와 일치하는지 확인되지 않았습니다. 함수, 참조 범위, 고정 참조와 조건을 확인하세요. 정답 여부는 아직 판정하지 않습니다."
                else:
                    result["reason"]="formula-required"
                    result["guidance"]="해당 셀에는 계산 수식이 필요합니다. 결과값을 직접 입력하거나 수식을 텍스트로 입력하지 않았는지 확인하세요."
            results.append(result)
        return results
    finally:
        wb.close()
