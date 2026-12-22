import sys
import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from formula_signature import equivalent, signature
import excel_practice as xp
from tutor import Tutor


class FormulaSignatureTests(unittest.TestCase):
    def test_supported_equivalences(self):
        cases=[
            ("= ( B2 * C2 ) ","=B2*C2"),
            ('=if( B2 >= $D$2 , "합격" , "재시험" )','=IF(B2>=$D$2,"합격","재시험")'),
            ("=SUM(B2,B3:B4,B5,B6)","=SUM(B2:B6)"),
            ("=AVERAGE($B$2,$B$3:$B$6)","=AVERAGE($B$2:$B$6)"),
            ("=MAX(B2:B4,B5:B6)","=MAX(B2:B6)"),
            ("=IFERROR(VLOOKUP(E2,A2:C5,3,FALSE),0)","=IFERROR(VLOOKUP(E2,A2:C5,3,0),0)"),
            ('=SUMIF(B2:B6,">="&D2,B2:B6)','=SUMIF(B2:B6,">="&D2)'),
            ("=_xlfn.RANK.EQ(D2,$D$2:$D$7,0)","=RANK.EQ(D2,$D$2:$D$7,0)"),
            ('=IF(A1=1,"a"" b","X")','=if(A1 = 1,"a"" b","X")'),
        ]
        for actual,expected in cases:
            with self.subTest(actual=actual):
                self.assertTrue(equivalent(actual,[expected]))

    def test_horizontal_range_and_explicit_defaults(self):
        pairs=[
            ("=SUM(Y2,Z2,AA2:AB2)","=SUM(Y2:AB2)"),
            ("=AVERAGE($B$2,$C$2:$D$2)","=AVERAGE($B$2:$D$2)"),
            ("=MAX(B2,C2)","=MAX(B2:C2)"),
            ("=RANK.EQ(B2,$B$2:$B$6)","=RANK.EQ(B2,$B$2:$B$6,0)"),
            ("=_xlfn.XMATCH(E3,$A$2:$A$5,0,1)","=XMATCH(E3,$A$2:$A$5)"),
            ('=XLOOKUP(E3,A2:A5,C2:C5,"없음",0,1)','=XLOOKUP(E3,A2:A5,C2:C5,"없음")'),
            ("=HLOOKUP(B4,B1:E2,2,FALSE())","=HLOOKUP(B4,B1:E2,2,0)"),
        ]
        for actual,expected in pairs:
            with self.subTest(actual=actual):
                self.assertTrue(equivalent(actual,[expected]))
        for actual,expected in [
            ("=SUM(B2,$C2,D2)","=SUM(B2:D2)"),
            ("=SUM(D2,C2,B2)","=SUM(B2:D2)"),
            ("=SUM(B2:C3)","=SUM(B2,C2,B3,C3)"),
            ("=RANK.EQ(B2,$B$2:$B$6,1)","=RANK.EQ(B2,$B$2:$B$6)"),
            ("=XMATCH(E3,A2:A5,0,-1)","=XMATCH(E3,A2:A5)"),
            ('=XLOOKUP(E3,A2:A5,C2:C5,"다름",0,1)','=XLOOKUP(E3,A2:A5,C2:C5,"없음")'),
            ("=HLOOKUP(B4,B1:E2,2,TRUE())","=HLOOKUP(B4,B1:E2,2,0)"),
        ]:
            self.assertFalse(equivalent(actual,[expected]),actual)

    def test_non_equivalence_guards(self):
        cases=[
            ("=SUM(B2 B3)","=SUM(B2,B3)"),
            ("=SUM(B2,B2,B3,B4,B5,B6)","=SUM(B2:B6)"),
            ("=SUM(B6,B5,B4,B3,B2)","=SUM(B2:B6)"),
            ("=SUM(B2:B5)","=SUM(B2:B6)"),
            ("=SUM(B2,$B$3:$B$6)","=SUM(B2:B6)"),
            ("=SUM(B2:B6,0)","=SUM(B2:B6)"),
            ("=SUM(B2:B6)+0","=SUM(B2:B6)"),
            ("=PRODUCT(B2,C2)","=B2*C2"),
            ("=B2*(C2-1)","=B2*C2-1"),
            ("=B2*(C2*D2)","=B2*C2*D2"),
            ("=VLOOKUP(E2,A2:C5,3,TRUE)","=VLOOKUP(E2,A2:C5,3,0)"),
            ('=SUMIF(B2:B6,">="&D2,C2:C6)','=SUMIF(B2:B6,">="&D2)'),
            ('=IF(B2>=D2,"합격","재시험")','=IF(B2>=$D$2,"합격","재시험")'),
            ('=IF(A1=1,"abc","X")','=IF(A1=1,"ABC","X")'),
            ('=IF(A1=1,"a b","X")','=IF(A1=1,"ab","X")'),
            ("=SUM((B2,B3))","=SUM(B2,B3)"),
            ("=SUM (B2:B6)","=SUM(B2:B6)"),
            ("=SUM('실습'!B2:B6)","=SUM(B2:B6)"),
            ("=SUM([other.xlsx]Sheet1!B2:B6)","=SUM(B2:B6)"),
            ("=SUM(B2:B6)#","=SUM(B2:B6)"),
            ("=SUM(@B2:B6)","=SUM(B2:B6)"),
        ]
        for actual,expected in cases:
            with self.subTest(actual=actual):
                self.assertFalse(equivalent(actual,[expected]))

    def test_limits_and_malformed(self):
        for text in ("=SUM()", "=SUM(B2,)", "=SUM(B2", "=SUM(B2:B6))", '="x',
                     "="+"("*100+"B2"+")"*100,"=SUM("+",".join(["B2"]*300)+")",
                     "="+" "*3000+"B2"):
            self.assertIsNone(signature(text))
        self.assertFalse(equivalent("=SUM(B2:B1000000)",["=SUM(B2:B6)"]))
        self.assertFalse(equivalent("=SUM(A1:B2)",["=SUM(A1,B1,A2,B2)"]))

    def test_every_generated_formula_has_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.xlsx"
            for topic in xp.TOPICS:
                for variant in xp.variants(topic):
                    task=xp.build(topic,variant,42,path)
                    for check in task["checks"]:
                        if check["kind"]=="formula":
                            for formula in check["accepted"]:
                                self.assertIsNotNone(signature(formula),formula)

    def test_tutor_accepts_ordered_reference_alternative(self):
        with tempfile.TemporaryDirectory() as tmp:
            tutor=Tutor(tmp)
            tutor.init(2,"practical","2027-01-01")
            task=tutor.practice("excel.functions")
            wb=load_workbook(task["path"])
            wb.active["B8"]="=SUM(B2,B3:B5,B6)"
            wb.save(task["path"])
            wb.close()
            result=Tutor(tmp).submit_excel(task["id"],0)
            self.assertTrue(result["passed"])
            self.assertEqual(result["evidence"],"limited-workbook-structure")
            self.assertIsNone(tutor.status()["pending"])
            self.assertEqual(tutor.status()["attempts"],1)


if __name__=="__main__":
    unittest.main()
