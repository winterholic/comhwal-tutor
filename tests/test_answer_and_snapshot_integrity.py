import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
from bank_audit import run,load
from answer_oracles import verify_answers,expected_answers
from state_backup import canonical,validate_state

class AnswerAndSnapshotIntegrityTests(unittest.TestCase):
    def test_calculated_keys_and_internal_coverage(self):
        r=run()
        self.assertEqual(r["calculated_answer_checks"],len(expected_answers()))
        self.assertGreaterEqual(r["calculated_answer_checks"],90)
        self.assertEqual(r["internal_matrix_topics"],44)
        self.assertEqual(r["internal_matrix_rows"],51)
        self.assertFalse(r["official_scope_verified"])
        self.assertFalse(r["semantic_certification"])
        banks=[q for name in r["bank_counts"] for q in load(name)]
        mutated=copy.deepcopy(banks)
        q=next(q for q in mutated if q["id"]=="expansion-01-1")
        q["answer"]=q["answer"]%4+1
        with self.assertRaisesRegex(ValueError,"Calculated answer mismatch"):
            verify_answers(mutated)

    def test_checksummed_invalid_snapshot_cannot_replace_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            q=t.quiz("computer.general","computer.hardware")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            g=t.excel_guide("excel.pivot")
            t.guide_coach(g["guide_id"],[1])
            b=t.backup_state()
            path=t.private/"backups"/(b["id"]+".json")
            original=json.loads(path.read_text(encoding="utf-8"))
            before=t.state_path.read_bytes()
            for key,value in (("passed","false"),("hints",True),("hints",-1),("day","not-a-date")):
                data=copy.deepcopy(original)
                data["state"]["attempts"][0][key]=value
                data["sha256"]=hashlib.sha256(canonical(data["state"])).hexdigest()
                path.write_text(json.dumps(data),encoding="utf-8")
                with self.assertRaises(ValueError):
                    t.restore_state(b["id"],True)
                self.assertEqual(t.state_path.read_bytes(),before)
            for key,value in (("review_level","1"),("mastered",1),("due","2027-02-30")):
                bad=copy.deepcopy(original["state"])
                bad["progress"]["computer.general"][key]=value
                with self.assertRaises(ValueError):
                    validate_state(bad)
            for value in ([True],[1,1],[999]):
                bad=copy.deepcopy(original["state"])
                bad["guides"][g["guide_id"]]["checkpoint_checks"]=value
                with self.assertRaises(ValueError):
                    validate_state(bad)
            path.write_text(json.dumps(original),encoding="utf-8")
            t.guide_coach(g["guide_id"],[1,2])
            t.restore_state(b["id"],True)
            self.assertEqual(t.resume_guide(g["guide_id"])["checkpoint"]["confirmed_checks"],[1])

if __name__=="__main__":
    unittest.main()
