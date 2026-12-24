"""Independent calculations for selected original items, not an Excel emulator.

The inputs here are deliberately authored apart from the bank's stored answer.
No evaluation of question text, workbook formulas, or arbitrary code.
Edits to the question require reviewing the matching oracle as well.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_UP, ROUND_DOWN
from math import floor
from datetime import date
from ipaddress import ip_interface
import sqlite3
from contextlib import closing


def round_decimal(value,places,mode):
    return str(Decimal(value).quantize(Decimal(1).scaleb(-places),rounding=mode))


def shift_ref(col,row,dx,dy,fixed_col=False,fixed_row=False):
    # The transcribed exercises here stay within single-letter columns.
    return "="+("$" if fixed_col else "")+chr(ord(col)+(0 if fixed_col else dx))+("$" if fixed_row else "")+str(row+(0 if fixed_row else dy))


def division_or_fallback(numerator, denominator, fallback):
    try:
        return str(numerator/denominator)
    except ZeroDivisionError:
        return fallback


def portable_sql_answers():
    # Independent transcribed fixtures, limited to common SQL semantics.
    # SQLite is not a substitute for native Microsoft Access verification.
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE scores(group_name TEXT, score INTEGER)")
        db.executemany("INSERT INTO scores VALUES (?,?)",[("A",60),("A",80),("B",50),("B",60)])
        groups=db.execute("SELECT group_name FROM scores GROUP BY group_name HAVING AVG(score)>=70 ORDER BY group_name").fetchall()
        db.execute("DELETE FROM scores")
        db.executemany("INSERT INTO scores VALUES (?,?)",[("A",0),("A",None),("A",80)])
        avg,count=db.execute("SELECT AVG(score),COUNT(*) FROM scores").fetchone()
        db.execute("DELETE FROM scores")
        db.executemany("INSERT INTO scores VALUES (?,?)",[("A",59),("A",60),("A",75),("A",90)])
        values=db.execute("SELECT score FROM scores WHERE score>=60 AND score<90 ORDER BY score").fetchall()
    return {
        "reasoning-18": ",".join(row[0]+"반" for row in groups)+"만",
        "expansion-25-4": f"{avg:g}과 {count}",
        "coverage-45": ",".join(str(row[0]) for row in values),
    }


def expected_answers():
    # Each expression represents the independently transcribed question data.
    # Strings denote the exact expected public choice, not its position.
    return {
        **portable_sql_answers(),
        "computer-18":str((256).bit_length()-1),
        "applied-05":str(int("11001010",2)),
        "applied-11":division_or_fallback(12,0,"확인"),
        "contrast-11":shift_ref("B",2,2,2,fixed_row=True)+"+"+shift_ref("C",4,2,2,fixed_col=True)[1:],
        "transfer-06":shift_ref("A",4,2,3)+"*$B$2",
        "detail-10-2":str(date(2027,1,4).isoweekday()),
        "full-assessment-05":format(int("1110",2)&int("0011",2),"04b"),
        "full-assessment-06":f"{12*8//24}초",
        "full-assessment-07":"=F$2+$B7",
        "full-assessment-08":round_decimal("-2.55",1,ROUND_HALF_UP)+"과 "+str(floor(-2.55)),
        "full-assessment-09":str(sum(x for x in [4,8,12,16,20] if x>=12)),
        "full-assessment-10":f"{int((Decimal('2.25')+Decimal('0.5'))%1*24):02d}:00",
        "full-assessment-11":str(sum(max(1,n) for n in [2,0,3])),
        "full-assessment-12":f"{len([0,8,12])},{sum([0,8,12])},{sum([0,8,12])}/{len([0,8,12])}",
        "computer-20":str(int("1010",2)),
        "excel-09":shift_ref("A",2,0,1),
        "excel-10":shift_ref("A",3,1,1,fixed_col=True),
        "excel-16":str(0),  # IFERROR(1/0,0): zero divisor returns fallback
        "assessment-09":str(2**16),
        "assessment-11":shift_ref("B",2,1,1,fixed_row=True),
        "assessment-12":shift_ref("B",2,1,1,fixed_col=True),
        "assessment-13":str(sum([3,7,2])),
        "assessment-14":str(False or True).upper(),
        "assessment-15":str(len([2,5,9])),
        "pilot-pre-05":str(32//8),
        "pilot-post-05":str(48//8),
        "pilot-pre-09":shift_ref("A",1,1,1,fixed_row=True),
        "pilot-post-09":shift_ref("C",2,2,1,fixed_row=True),
        "pilot-pre-10":str(10 if 4>5 else 20),
        "pilot-post-10":str(30 if 7>=7 else 40),
        "pilot-pre-12":f"{Decimal('0.375')*100:.1f}%",
        "pilot-post-12":f"{Decimal('0.248')*100:.1f}%",
        "pilot-pre-14":chr(ord("B")+2-1)+"열",
        "pilot-post-14":chr(ord("D")+3-1)+"열",
        "pilot-pre-15":"KOR2027"[-4:],
        "pilot-post-15":"ITEM-042"[-3:],
        "excel-04":"합격" if 8>=10 else "재시험",
        "excel-11":str(sum([2,4,6])//3),
        "excel-12":str(max(3,9,5)),
        "excel-14":str(sum(x is not None for x in [5,"가",None])),
        "excel-17":f"{Decimal('0.25')*100:.0f}%",
        "db-13":str(len(range(5))),
        "scope-11":str([10,20,30].index(20)+1),
        "scope-13":"ABC123"[:3],
        "scope-14":str(len("AB12")),
        "applied-10":str(sum(x for x in [10,20,30,40] if x>=20)),
        "reasoning-10":"통과" if sum(x>=80 for x in [65,80,90,70])>=2 else "재시험",
        "applied-12":f"{Decimal('0.086')*100:.1f}%",
        "applied-14":str(dict([(101,2000),(102,3500),(103,4200)])[102]),
        "reasoning-14":["가","나","다"][[30,10,20].index(10)],
        "applied-15":"AB-007"[-3:],
        "reasoning-15":"KOR-2027"[:3]+"KOR-2027"[4:8],
        "applied-18":str(sum(x>=70 for x in [50,70,90])),
        "reasoning-20":f"{sum(x is not None for x in [0,None,80])}와 {len([0,None,80])}",
        "expansion-01-1":str(int("1101",2)),
        "expansion-01-2":format(9,"b"),
        "expansion-01-3":format(int("1010",2)&int("1100",2),"04b"),
        "expansion-01-4":f"0~{2**8-1}",
        "expansion-02-1":str(24//8),
        "expansion-02-2":str(2*1024),
        "expansion-02-3":str(80//8),
        "expansion-02-4":str(4*1024),
        "expansion-12-1":str(10+2*3),
        "expansion-12-2":str((10+2)*3),
        "expansion-12-3":str(8//2+3),
        "expansion-12-4":str(int(1000*3*(1-Decimal("0.10")))),
        "expansion-13-2":str(sum(x is not None for x in [0,"X",None])),
        "expansion-13-3":str(sum([0,10])//2),
        "expansion-13-4":f"{sum(type(x) is int for x in [0,5,None,'5'])}와 {sum(x is not None for x in [0,5,None,'5'])}",
        "expansion-14-1":round_decimal("12.36",1,ROUND_HALF_UP),
        "expansion-14-2":round_decimal("18.9",0,ROUND_DOWN),
        "expansion-14-3":str(floor(-3.2)),
        "expansion-14-4":round_decimal("-3.21",1,ROUND_UP)+"과 "+round_decimal("-3.21",1,ROUND_DOWN),
        "expansion-15-1":str(False or True).upper(),
        "expansion-15-2":str(all([True,True,False])).upper(),
        "expansion-15-3":str(int(70>=70 and 69>=70)),
        "expansion-15-4":"Y" if 70>=70 or 69>=70 else "N",
        "expansion-16-3":str(sum(x>=50 for x in [49,50,51,80])),
        "expansion-16-4":str(sum(v for k,v in zip(["A","B","A"],[10,20,30]) if k=="A")),
        "expansion-19-3":f"A {sum([10,20])}, B {40}",
        "expansion-22-3":str(sum(max(1,n) for n in [1,1,0])),
        "expansion-25-3":str(sum(x is not None for x in [0,None,80])),
        "contrast-01":str(int("10110",2)),
        "contrast-02":f"{48//8} MB",
        "contrast-12":str(20-4*3),
        "contrast-13":str(sum(type(x) is int for x in [0,8,"X",None])),
        "contrast-14":str(floor(-5.7)),
        "contrast-15":"합격" if 80>=70 and 60>=70 else "재시험",
        "contrast-16":str(sum(x>=70 for x in [69,70,70,71,0])),
        "contrast-19":str(sum([0,10,20])//3),
        "contrast-25":f"{len([None,0,90])}과 {sum(x is not None for x in [None,0,90])}",
        "transfer-07":f"{sum([3,0,9])}와 {len([3,0,9])}",
        "transfer-19":"문자열 "+"AB-1234"[-4:],
        "transfer-23":format(int("11001",2)^int("10101",2),"05b"),
        "transfer-24":f"{20//(32//8)}초",
        "transfer-34":str(24//(2*3)+5),
        "transfer-35":str(sum([0,6,12])//3),
        "transfer-36":round_decimal("-12.56",1,ROUND_HALF_UP)+"과 "+str(floor(-12.56)),
        "transfer-37":"상" if 65>=60 and 85>=90 else "하",
        "transfer-38":str(sum(v for k,v in zip(["A","B","A","A"],[5,50,0,20]) if k=="A")),
        "transfer-41":str(sum([30,60,120])),
        "transfer-44":str(sum(max(1,n) for n in [2,0])),
        "transfer-46":f"A {90}, B {sum([70,80])//2}",
        "transfer-47":f"{sum([0,100,50])}과 {len([0,100,50])}",
        "coverage-07":str(sum([2,4,6,8])-len([2,4,6,8])),
        "coverage-09":str(Decimal("0.25")),
        "coverage-19":"ABC-567"[4:7],
        "coverage-23":format(int("10011",2)|int("00101",2),"05b"),
        "coverage-24":str(4*1024*8),
        "coverage-34":str(18//(2+4)*2),
        "coverage-35":str([0,None,12,"X"].count(None)),
        "coverage-36":round_decimal("-8.01",0,ROUND_UP),
        "coverage-37":"T" if 55>=80 or 90>=80 else "F",
        "coverage-38":str(sum(x>20 for x in [10,20,20,30])),
        "coverage-41":str(sum([5,15,40])//3),
        "coverage-44":str(sum(max(1,n) for n in [1,1,1,0,0])),
        "coverage-47":str(sum([40,80,0])//3),
        "detail-06-1":f"{32-26}비트",
        "detail-06-2":f"{ip_interface('192.168.1.1/24').network.prefixlen}비트",
        "detail-06-3":"둘 모두 "+str(ip_interface("192.168.10.5/24").network.network_address),
        "detail-07-2":",".join(str(1+sum(y>x for y in [80,80,60])) for x in [80,80,60]),
        "detail-07-3":str(sorted([9,9,7,3,1],reverse=True)[1]),
        "detail-07-4":str(sorted([12,5,5,20])[1]),
        "detail-08-3":str([10,30,50][["X","Y","Z"].index("Y")]),
        "detail-08-4":dict(zip([0,60,80],["F","C","A"]))[max(x for x in [0,60,80] if x<=75)],
        "detail-09-3":str("ABcB".lower().index("b")+1),
        "detail-09-4":"-".join("B" if i==2 else "A" for i in range(1,4)),
        "detail-10-3":f"{int(0.5*24):02d}:00",
        "detail-10-4":str((date(2027,1,13)-date(2027,1,10)).days),
        "detail-11-3":str(sum(type(x) is int for x in [0,None,80])),
        "detail-16-3":f"A {sum([10,20])}, B 40, 전체 {sum([10,20,40])}",
        "detail-17-3":str((5 if None is None else 0)+2),
        "detail-17-4":"통과" if 70>=70 else "재검",
    }


def verify_answers(items):
    expected=expected_answers()
    by_id={q["id"]:q for q in items}
    for ident,want in expected.items():
        q=by_id.get(ident)
        if q is None or q["choices"][q["answer"]-1]!=want:
            raise ValueError("Calculated answer mismatch: "+ident)
    return len(expected)
