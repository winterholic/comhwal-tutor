import sys,tempfile,unittest
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
import excel_practice as xp
from formula_signature import equivalent
from function_scope_audit import run,names
from tutor import Tutor

class FunctionScopeTests(unittest.TestCase):
    def test_scope_and_grade_inventory(self):
        r=run()
        self.assertFalse(r["official_pdf_byte_match"])
        self.assertFalse(r["edition_2027_verified"])
        for g in ("1","2"):
            e=r["grades"][g]["sample_evidence"]
            for fn in ("AVERAGEIFS","DAVERAGE","DMAX","DMIN","DCOUNTA","CHOOSE","DAYS","EDATE","EOMONTH"):
                self.assertIn(fn,e)
        for fn in ("XLOOKUP","XMATCH","ISNUMBER","PMT"):
            self.assertIn(fn,r["grades"]["1"]["sample_evidence"])
            self.assertNotIn(fn,r["grades"]["2"]["sample_evidence"])
        self.assertEqual(names('=IF(A1=1,"SUM(A1)",_xlfn.XMATCH(A1,B1:B3))'),{"IF","XMATCH"})
        shared="MEDIAN MODE.SNGL STDEV.S VAR.S COUNTBLANK AVERAGEA MAXA MINA TRIM LOWER UPPER PROPER ABS POWER TRUNC TIME HOUR MINUTE SECOND ROW COLUMN ROWS COLUMNS".split()
        advanced="ISBLANK ISTEXT ISLOGICAL ISNONTEXT TYPE ISEVEN ISODD ISERR ISERROR EXACT REPLACE REPT VALUE CONCAT FV PV NPV SLN SYD DGET DPRODUCT DSTDEV DVAR".split()
        for grade in ("1","2"):
            self.assertTrue(set(shared)<=r["grades"][grade]["sample_evidence"].keys())
        self.assertTrue(set(advanced)<=r["grades"]["1"]["sample_evidence"].keys())
        self.assertFalse(set(advanced)&r["grades"]["2"]["sample_evidence"].keys())
        self.assertEqual(r["grades"]["2"]["missing_candidate_names"],[])
        self.assertEqual(r["grades"]["1"]["missing_candidate_names"],["FREQUENCY","MINVERSE","MMULT","TRANSPOSE"])
        self.assertTrue(equivalent("=RAND()",["=RAND()"]))
        self.assertFalse(equivalent("=RAND(1)",["=RAND()"]))
        self.assertFalse(equivalent("=SUM()",["=SUM(A1)"]))
        print("function-scope:",{g:{k:v for k,v in r["grades"][g].items() if k!="sample_evidence"} for g in ("1","2")})

    def test_new_formulas_and_wrong_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.xlsx"
            for topic,variants in (("excel.function-library",range(13,27)),("excel.advanced",range(7,23))):
                for v in variants:
                    with self.subTest(topic=topic,variant=v):
                        r=xp.build(topic,v,42,path,solved=True)
                        self.assertTrue(all(c["status"]=="pass" for c in xp.inspect(path,r)))
                        c=r["checks"][0]
                        wb=load_workbook(path)
                        wb.active[c["cell"]]="=1"
                        wb.save(path)
                        wb.close()
                        self.assertEqual(xp.inspect(path,r)[0]["status"],"unverified")
                        wb=load_workbook(path)
                        wb.active[c["cell"]]=1
                        wb.save(path)
                        wb.close()
                        self.assertEqual(xp.inspect(path,r)[0]["status"],"fail")
                        self.assertEqual(r,xp.build(topic,v,42,path))
                        self.assertTrue(any(c["status"]=="fail" for c in xp.inspect(path,r)))
            r=xp.build("excel.function-library",14,42,path,solved=True)
            wb=load_workbook(path)
            wb.active["B4"]=0
            wb.save(path)
            wb.close()
            with self.assertRaises(ValueError):
                xp.inspect(path,r)
            for topic,variant,cell in (("excel.function-library",18,"A7"),("excel.advanced",10,"H2")):
                r=xp.build(topic,variant,42,path,solved=True)
                self.assertIsNone(r["inputs"][cell])
                wb=load_workbook(path)
                wb.active[cell]=0
                wb.save(path)
                wb.close()
                with self.assertRaises(ValueError):
                    xp.inspect(path,r)
        self.assertTrue(equivalent("=_xlfn.STDEV.S(A2:A6)",["=STDEV.S(A2:A6)"]))
        self.assertTrue(equivalent('=_xlfn.CONCAT(H2,"-",J2)',['=CONCAT(H2,"-",J2)']))
        self.assertFalse(equivalent("=VAR.S(A2:A5)",["=VAR.S(A2:A6)"]))
        self.assertTrue(equivalent("=_xlfn.XMATCH(E3,$A$2:$A$5,0)",["=XMATCH(E3,$A$2:$A$5,0)"]))
        self.assertFalse(equivalent("=XMATCH(E3,$A$2:$A$5,1)",["=XMATCH(E3,$A$2:$A$5,0)"]))

    def test_advanced_not_available_to_grade2(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            with self.assertRaises(ValueError):
                t.practice("excel.advanced")

if __name__=="__main__":
    unittest.main()
