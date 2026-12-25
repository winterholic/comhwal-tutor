"""Independent, deliberately limited oracles for generated pedagogical fixtures.

No Excel evaluator, runtime grading extension, cached Office result, or native
Office claim. Only selected scalar formula forms in these original samples are
interpreted here, separately from the tutor's structural formula matcher.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries, get_column_letter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor
from practical_skills import card_for

SEEDS=(0,7,42,123)

# Restricted interpreter for test fixtures only. Read actual formula arguments
# from the workbook; do not use production rubric matching or answer values.
def vector(ws, ref):
    cells=ws[ref.replace('$','')]
    return [c.value for row in cells for c in row]


def cell(ws, ref):
    return ws[ref.replace('$','')].value


def number(value):
    return type(value) in (int,float)


def formula_value(ws, expr):
    if m:=re.fullmatch(r'=INT\((A\d+)/\$(E)\$(2)\)',expr):
        return cell(ws,m[1])//cell(ws,m[2]+m[3])
    if m:=re.fullmatch(r'=MOD\((A\d+),(\$E\$2)\)',expr):
        return cell(ws,m[1])%cell(ws,m[2])
    if m:=re.fullmatch(r'=IF\((AND|OR)\((A\d+)>=(\$F\$2),(B\d+)>=(\$F\$2)\),"([^"]+)","([^"]+)"\)',expr):
        vals=[cell(ws,m[2])>=cell(ws,m[3]),cell(ws,m[4])>=cell(ws,m[5])]
        return m[6] if (all(vals) if m[1]=='AND' else any(vals)) else m[7]
    if m:=re.fullmatch(r'=(COUNT|COUNTA)\(([\$A-Z0-9:]+)\)',expr):
        v=vector(ws,m[2]);return sum(number(x) if m[1]=='COUNT' else x is not None for x in v)
    if m:=re.fullmatch(r'=(DSUM|DCOUNT|DAVERAGE|DMAX|DMIN|DCOUNTA)\(([\$A-Z0-9:]+),("[^"]+"|\d+),([\$A-Z0-9:]+)\)',expr):
        data=ws[m[2].replace('$','')]; criteria=vector(ws,m[4]); headers=[c.value for c in data[0]]
        field=headers.index(m[3][1:-1]) if m[3].startswith('"') else int(m[3])-1
        col=headers.index(criteria[0]); matching=[r[field].value for r in data[1:] if r[col].value==criteria[1]]
        nums=[n for n in matching if number(n)]
        return {'DSUM':lambda:sum(nums),'DCOUNT':lambda:len(nums),'DAVERAGE':lambda:sum(nums)/len(nums),
                'DMAX':lambda:max(nums),'DMIN':lambda:min(nums),'DCOUNTA':lambda:sum(x is not None for x in matching)}[m[1]]()
    if m:=re.fullmatch(r'=AVERAGEIFS\(([\$A-Z0-9:]+),([\$A-Z0-9:]+),([\$A-Z0-9]+),([\$A-Z0-9:]+),">="&([\$A-Z0-9]+)\)',expr):
        selected=[v for v,g,a in zip(vector(ws,m[1]),vector(ws,m[2]),vector(ws,m[4]),strict=True)
                  if g==cell(ws,m[3]) and a>=cell(ws,m[5])]
        return sum(selected)/len(selected)
    if m:=re.fullmatch(r'=LOOKUP\(([A-Z]\d+),([\$A-Z0-9:]+),([\$A-Z0-9:]+)\)',expr):
        lookup,bounds,values=cell(ws,m[1]),vector(ws,m[2]),vector(ws,m[3]);assert bounds==sorted(bounds)
        return values[max(i for i,x in enumerate(bounds) if x<=lookup)]
    if m:=re.fullmatch(r'=INDIRECT\(([A-Z]\d+)\)',expr):
        ref=cell(ws,m[1]);assert re.fullmatch(r'[A-Z]+\d+',ref);return cell(ws,ref)
    if m:=re.fullmatch(r'=OFFSET\((\$[A-Z]+\$\d+),([A-Z]\d+),0\)',expr):
        col,row,_,_=range_boundaries(m[1].replace('$',''));return cell(ws,get_column_letter(col)+str(row+cell(ws,m[2])))
    raise AssertionError(f'Unmodeled selected fixture formula: {expr}')


class ScalarPracticeOracles(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);self.root=Path(td.name)

    def read_pair(self, topic, variant, seed):
        blank=self.root/'blank.xlsx';solved=self.root/'solved.xlsx'
        rubric=xp.build(topic,variant,seed,blank)
        self.assertEqual(rubric,xp.build(topic,variant,seed,solved,solved=True))
        # Keep structural verification explicitly separate from the oracle.
        self.assertTrue(all(c['status']=='pass' for c in xp.inspect(solved,rubric)))
        self.assertTrue(all(c['status']=='fail' for c in xp.inspect(blank,rubric)))
        wb=load_workbook(blank);sw=load_workbook(solved)
        self.addCleanup(wb.close);self.addCleanup(sw.close)
        return rubric,wb.active,sw.active

    def check_values(self,rubric,blank,solved,expected):
        checks={c['cell']:c for c in rubric['checks'] if c['kind']=='formula'}
        self.assertEqual(set(checks),set(expected))
        for target,value in expected.items():
            self.assertIsNone(blank[target].value)
            self.assertEqual(solved[target].value,checks[target]['accepted'][0])
            for formula in checks[target]['accepted']:
                self.assertEqual(formula_value(solved,formula),value,(target,formula))

    def test_integer_quotient_remainder_layout_and_values(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                r,b,s=self.read_pair('excel.calculation-toolbox',4,seed)
                quantities=[b[f'A{i}'].value for i in range(2,7)]
                self.assertTrue(all(type(x) is int and x>0 for x in quantities),quantities)
                self.assertIsNone(b['A7'].value)
                self.assertEqual(b['E2'].value,4)
                expected={}
                for row,q in enumerate(quantities,2):
                    quotient,remainder=divmod(q,4)
                    expected.update({f'B{row}':quotient,f'C{row}':remainder})
                    self.assertEqual(quotient*4+remainder,q)
                    self.assertEqual(r['inputs'][f'A{row}'],q)
                self.check_values(r,b,s,expected)
        self.assertEqual(divmod(17,5),(3,2))
        self.assertIn('3묶음, 2개',card_for('excel.calculation-toolbox',4)['example'])

    def test_and_or_layout_and_boundary_truth_table(self):
        cases=((70,69),(69,70),(70,70),(60,60),(90,85))
        truth=((False,True),(False,True),(True,True),(False,False),(True,True))
        for seed in SEEDS:
            with self.subTest(seed=seed):
                r,b,s=self.read_pair('excel.calculation-toolbox',8,seed)
                actual=tuple((b[f'A{i}'].value,b[f'B{i}'].value) for i in range(2,7))
                self.assertEqual(actual,cases)
                self.assertEqual((b['A7'].value,b['B7'].value),(None,None))
                self.assertEqual(b['F2'].value,70)
                expected={f'{col}{row}':'통과' if passed else '미통과' for row,flags in enumerate(truth,2) for col,passed in zip('CD',flags)}
                self.check_values(r,b,s,expected)
        self.assertIn('AND는 거짓, OR는 참',card_for('excel.calculation-toolbox',8)['example'])

    def test_count_criteria_database_oracles(self):
        for variant in (1,10,11,13,14):
            for seed in SEEDS:
                with self.subTest(variant=variant,seed=seed):
                    r,b,s=self.read_pair('excel.function-library',variant,seed)
                    if variant==1:
                        vals=vector(b,'A2:A6')
                        self.assertEqual(sum(x is None for x in vals),1)
                        self.assertIn(0,vals)
                        expected={'D2':2,'D3':4}
                    elif variant==13:
                        pairs=[(b[f'A{i}'].value,b[f'B{i}'].value,b[f'C{i}'].value) for i in range(2,7)]
                        chosen=[score for group,score,attendance in pairs if group=='A' and attendance>=90]
                        self.assertEqual(len(chosen),3);self.assertIn(70,chosen);self.assertIn(69,chosen)
                        expected={'H2':sum(chosen)/3}
                    else:
                        self.assertEqual((b['D1'].value,b['D2'].value),('지역','서울'))
                        matched=[b[f'B{i}'].value for i in range(2,7) if b[f'A{i}'].value=='서울']
                        self.assertIn(None,matched);self.assertIn(0,matched)
                        nums=[x for x in matched if number(x)]
                        if variant==10:expected={'F2':sum(nums)}
                        elif variant==11:
                            self.assertEqual(len(matched),3);self.assertEqual(len(nums),2)
                            expected={'F2':2}
                        else:
                            self.assertEqual(len(matched),4);self.assertEqual(len(nums),3)
                            expected={'G1':sum(nums)/3,'G2':max(nums),'G3':0,'G4':3}
                    self.check_values(r,b,s,expected)
        self.assertIn('0도 숫자',card_for('excel.function-library',1)['mistake'])
        self.assertIn('숫자 값 2개라면 결과 2',card_for('excel.function-library',11)['example'])
        self.assertIn('0과 빈 셀을 구분',card_for('excel.function-library',14)['mistake'])

    def test_threshold_lookup_indirect_offset_oracles(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                r,b,s=self.read_pair('excel.advanced',20,seed)
                bounds=vector(b,'H2:H5');values=vector(b,'I2:I5')
                self.assertEqual(bounds,[0,50,70,90]);expected={}
                for row in range(2,6):
                    query=b[f'J{row}'].value
                    # Transcribed threshold contract, independent of formula parser.
                    i=0 if query<50 else 1 if query<70 else 2 if query<90 else 3
                    expected.update({f'M{row}':values[i],f'N{row}':b[b[f'K{row}'].value].value,
                                     f'O{row}':values[b[f'L{row}'].value]})
                self.check_values(r,b,s,expected)
                # Test-only challenge: choose distinctive values and queries around
                # cutoffs so a wrong same-row or strict > lookup can't coincide.
                for i,v in enumerate((11,22,33,44),2):s[f'I{i}']=v
                for row,query,idx in ((2,90,3),(3,49,0),(4,50,1),(5,89,2)):
                    s[f'J{row}']=query;s[f'K{row}']=f'I{idx+2}';s[f'L{row}']=idx
                    for col in 'MNO':self.assertEqual(formula_value(s,s[f'{col}{row}'].value),(11,22,33,44)[idx])
        self.assertIn('정렬된 기준의 근사 조회',card_for('excel.advanced',20)['principle'])

    def test_real_tutor_new_task_and_demo(self):
        topic='excel.calculation-toolbox'
        for grade,variant,seed in ((2,4,42),(1,8,123)):
            with self.subTest(grade=grade,variant=variant):
                t=Tutor(self.root/f'g{grade}');t.init(grade,'practical','2027-12-31')
                # Selection and UUID only; actual generation, persistence, workbooks,
                # submission and evidence use real Tutor entry points.
                with patch('tutor.ps.choose',return_value=variant),patch('tutor.ps.select_variant',return_value=variant),patch('tutor.uuid.uuid4',side_effect=[UUID(int=seed+1),UUID(int=seed)]):
                    demo=t.demo(topic);q=t.practice(topic)
                self.assertFalse(demo['graded']);self.assertNotIn('checks',q)
                self.assertNotIn('variant',q)
                state=t.read()['pending'];self.assertEqual(state['variant'],variant)
                wb=load_workbook(q['path']);ws=wb.active
                self.assertTrue(all(type(ws[f'A{i}'].value) is int for i in range(2,7)))
                self.assertIsNone(ws['A7'].value)
                for check in state['checks']:ws[check['cell']]=check['accepted'][0]
                wb.save(q['path']);wb.close()
                result=t.submit_excel(q['id'],0)
                self.assertTrue(result['passed']);self.assertEqual(result['evidence'],'limited-workbook-structure')
                self.assertFalse(result['official_score']);self.assertIsNone(t.status()['pending'])


if __name__=='__main__':unittest.main()
