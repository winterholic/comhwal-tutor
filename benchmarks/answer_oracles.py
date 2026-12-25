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


def portable_reference_answers():
    # Exact A1-reference copy semantics, via the already-pinned openpyxl
    # translator. This is not formula evaluation or native Excel execution.
    from openpyxl.formula.translate import Translator
    from openpyxl.utils.cell import range_boundaries, get_column_letter

    def translated(formula, origin, destination):
        return Translator(formula, origin=origin).translate_formula(destination)

    def row_reference(scope, column, suffix=""):
        # A row-based conditional rule keeps the tested column fixed and
        # advances the row independently of every cell in the applied range.
        # Check the complete rectangle, not just the anchor formula.
        min_col, min_row, max_col, max_row = range_boundaries(scope)
        formula = f"=${column}{min_row}{suffix}"
        origin = f"{get_column_letter(min_col)}{min_row}"
        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                if translated(formula, origin, f"{get_column_letter(col)}{row}") != f"=${column}{row}{suffix}":
                    raise ValueError("Conditional formula did not track its intended row")
        return formula

    row_rule = row_reference("A2:C6", "B", ">=70")
    target_row = 3
    target_value = 70
    if translated(row_rule, "A2", f"C{target_row}") != f"=$B{target_row}>=70" or not target_value >= 70:
        raise ValueError("Conditional boundary example failed")
    fixed_checks = {translated("=$B$2>=70", "A2", f"{col}{row}")
                    for row in range(2, 7) for col in "ABC"}
    if fixed_checks != {"=$B$2>=70"}:
        raise ValueError("Absolute conditional reference changed")
    return {
        "applied-09": translated("=B4*$F$2", "D4", "F6"),
        "reasoning-09": translated("=$A3*B$2", "C3", "E6"),
        "coverage-06": translated("=$B$3+C5", "E5", "F7"),
        "coverage-33": translated("=A$2+$C3", "B3", "C5"),
        "transfer-33": translated("=$B3*C$2", "C3", "E6"),
        "expansion-11-3": translated("=A$1", "B2", "D5"),
        "expansion-11-4": translated("=$A3*B$2", "C3", "D4"),
        "expansion-17-2": row_reference("A2:C6", "B")[1:],
        "expansion-17-3": f"{target_row}행의 적용 범위가 조건을 만족",
        "expansion-17-4": "모든 셀이 B2만 검사한다",
        "contrast-17": row_reference("A2:D8", "D", ">=100"),
        "coverage-39": row_reference("B2:E6", "E", "=0"),
        "transfer-39": row_reference("C3:E9", "B", ">$F$1"),
    }


def portable_relational_answers():
    # SQLite exercises common relational/SQL semantics on fresh, transcribed
    # fixtures. PK components are explicitly NOT NULL to match the question
    # premise; SQLite's default composite PK has different NULL behavior.
    # No claims about actual Access UI, functions, or query dialect.
    from fnmatch import fnmatchcase

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys=ON")
        if db.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise ValueError("Foreign-key checks unavailable")
        db.execute("CREATE TABLE customers(id INTEGER PRIMARY KEY)")
        db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id))")
        db.execute("INSERT INTO customers VALUES (7)")
        db.executemany("INSERT INTO orders VALUES (?,7)", [(1,), (2,), (3,)])
        repeated = db.execute("SELECT COUNT(*) FROM orders WHERE customer_id=7").fetchone()[0]
        if repeated != 3:
            raise ValueError("Repeated foreign-key fixture failed")

        def accepted(statement, parameters):
            try:
                db.execute(statement, parameters)
                return True
            except sqlite3.IntegrityError:
                return False

        if accepted("INSERT INTO orders VALUES (?,?)", (4, 9)):
            raise ValueError("Missing parent was accepted")
        if db.execute("SELECT COUNT(*) FROM orders").fetchone() != (3,):
            raise ValueError("FK rejection changed rows")
        db.execute("CREATE TABLE products(id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO products VALUES (1)")
        if accepted("INSERT INTO products VALUES (?)", (1,)):
            raise ValueError("Duplicate primary key was accepted")
        db.execute("CREATE TABLE results(student INTEGER NOT NULL, subject TEXT NOT NULL, PRIMARY KEY(student,subject))")
        db.execute("INSERT INTO results VALUES (1,'A')")
        allowed_keys = [(student, subject) for student, subject in [(None, "B"), (1, None), (1, "B"), (1, "A")]
                        if accepted("INSERT INTO results VALUES (?,?)", (student, subject))]
        if len(allowed_keys) != 1:
            raise ValueError("Composite-key options did not have one valid result")
        db.execute("CREATE TABLE grades(score INTEGER NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100))")
        allowed_grades = [value for value in (100, 101, -1, None)
                          if accepted("INSERT INTO grades VALUES (?)", (value,))]
        if len(allowed_grades) != 1:
            raise ValueError("Score-boundary options did not have one valid result")

        db.execute("CREATE TABLE students(id INTEGER PRIMARY KEY)")
        db.execute("CREATE TABLE scores(student_id INTEGER, score INTEGER)")
        db.executemany("INSERT INTO students VALUES (?)", [(1,), (2,), (3,), (4,)])
        # The question specifies which pupils have scores, not their score
        # numbers. Chosen observed values distinguish absent rows from zero.
        db.executemany("INSERT INTO scores VALUES (?,?)", [(1, 80), (3, 0)])
        joined = db.execute("SELECT students.id, scores.score FROM students LEFT JOIN scores ON students.id=scores.student_id ORDER BY students.id").fetchall()
        if [row[0] for row in joined if row[1] is None] != [2, 4] or len(joined) != 4:
            raise ValueError("LEFT JOIN did not preserve unmatched pupils as NULL")
        filtered = db.execute("SELECT students.id FROM students LEFT JOIN scores ON students.id=scores.student_id WHERE scores.score>=70 ORDER BY students.id").fetchall()
        if filtered != [(1,)]:
            raise ValueError("WHERE comparison did not exclude NULL and zero")
        db.execute("CREATE TABLE classes(class_code TEXT, score INTEGER)")

        def select(values, condition):
            db.execute("DELETE FROM classes")
            db.executemany("INSERT INTO classes VALUES (?,?)", values)
            return db.execute("SELECT class_code,score FROM classes WHERE " + condition + " ORDER BY class_code,score").fetchall()

        or_and = select([("A",80),("B",79),("C",90)], "(class_code='A' OR class_code='B') AND score>=80")
        not_c = select([("A",80),("B",70),("C",90)], "score>=80 AND class_code<>'C'")
        boundary = select([("A",69),("A",70),("B",90)], "class_code='A' AND score>=70")
        # The four choices explicitly supply these candidate records; AND
        # within each criterion row, OR across the two rows.
        advanced = select([("A",75),("A",85),("B",85),("B",95)], "(class_code='A' AND score>=80) OR (class_code='B' AND score>=90)")
        seoul = select([("서울",69),("서울",70),("수원",95)], "class_code='서울' AND score>=70")

    def once(values, formatter):
        if len(values) != 1:
            raise ValueError("Expected one result from transcribed fixture")
        return formatter(*values[0])

    # For these simple, explicitly ANSI-89 wildcard patterns, ? and * match
    # the same single-character and arbitrary-string patterns in fnmatch.
    # No claim about full Access LIKE dialect or collation behavior.
    wildcard_one = [v for v in ("BA", "AB", "A", "ABC") if fnmatchcase(v, "A?")]
    wildcard_prefix = [v for v in ("서울강남", "경기서울", "부산", "서 울") if fnmatchcase(v, "서울*")]
    if len(wildcard_one) != 1 or len(wildcard_prefix) != 1:
        raise ValueError("Wildcard fixtures do not identify one answer")
    return {
        "applied-17": "같은 값이 세 주문에 반복될 수 있다",
        "reasoning-17": "유효한 부모 키가 없어 입력이 거부된다",
        "transfer-11": "고유성 위반으로 제한된다",
        "detail-13-3": once(allowed_keys, lambda student, subject: f"({student},{subject})"),
        "expansion-26-4": str(allowed_grades[0]),
        "contrast-22": "Null",
        "expansion-22-4": "제외된다",
        "contrast-23": once(or_and, lambda group, score: f"{group}반 {score}점"),
        "transfer-45": once(not_c, lambda group, score: f"{group}반 {score}"),
        "expansion-23-3": once(boundary, lambda group, score: f"{group}반 {score}"),
        "transfer-40": "과 ".join(f"{group} {score}점" for group, score in advanced),
        "expansion-18-3": once(seoul, lambda region, score: f"{region} {score}"),
        "detail-14-3": wildcard_one[0],
        "detail-14-4": wildcard_prefix[0],
    }


def portable_numeric_answers():
    from ipaddress import ip_address
    if ip_interface("192.168.1.5/24").network == ip_interface("192.168.2.8/24").network:
        raise ValueError("Distinct network fixture unexpectedly matched")
    return {
        "reasoning-05": f"{(Decimal(800)-Decimal(200))/Decimal(800)*100:.0f}%",
        "coverage-31": f"{200*100*24//8}바이트",
        "transfer-05": f"{8000//8}바이트",
        "transfer-31": f"{400*200*32//8}바이트",
        "expansion-09-3": f"{1000*1000*24//8:,}바이트",
        "detail-06-4": "다른 서브넷으로 전달할 라우팅 경로",
        "computer-06": f"{ip_address('192.0.2.1').max_prefixlen}비트",
        "computer-15": f"{ip_address('2001:db8::1').max_prefixlen}비트",
        "excel-13": str(all((True, False))).upper(),
    }


def additional_expected_answers():
    parts = (portable_reference_answers(), portable_relational_answers(), portable_numeric_answers())
    result = {key: value for part in parts for key, value in part.items()}
    if len(result) != sum(map(len, parts)):
        raise ValueError("Duplicate additional oracle ID")
    return result


def expected_answers():
    # Each expression represents the independently transcribed question data.
    # Strings denote the exact expected public choice, not its position.
    existing = {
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
    additional = additional_expected_answers()
    if existing.keys() & additional.keys():
        raise ValueError("Additional oracle duplicates the original coverage")
    return {**existing, **additional}


def verify_answers(items):
    expected=expected_answers()
    by_id={q["id"]:q for q in items}
    for ident,want in expected.items():
        q=by_id.get(ident)
        if q is None or q["choices"][q["answer"]-1]!=want:
            raise ValueError("Calculated answer mismatch: "+ident)
    return len(expected)
