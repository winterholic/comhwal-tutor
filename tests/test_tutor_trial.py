import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"benchmarks"))
import tutor_trial as trial
class TrialTests(unittest.TestCase):
    def runs(self,cases):
        result=[]
        for arm in trial.ARMS:
            r=trial.template(cases)
            r.update(arm=arm,model="synthetic",settings_id="same",revision="test",execution_mode="scripted-fixtures")
            for row in r["records"]:
                row.update(transcript_ref="synthetic-test-only",evidence="synthetic fixture")
                row["required"]={k:True for k in row["required"]}
                row["critical"]={k:False for k in row["critical"]}
            result.append(r)
        return result
    def test_packet_no_rubric(self):
        for split,count in (("development",16),("holdout",12)):
            cases=trial.select(split)
            self.assertEqual(len(cases),count)
            p=trial.packet(cases,"plugin")
            self.assertEqual(p["model_calls"],0)
            self.assertEqual(p["scenario_fingerprint"],trial.fingerprint(cases))
            for c in p["cases"]:
                self.assertEqual(set(c),{"id","category","setup","student_turns"})
    def test_comparison_and_metrics(self):
        cases=trial.select("holdout")
        a,b=self.runs(cases)
        key=next(iter(a["records"][0]["required"]))
        a["records"][0]["required"][key]=False
        a["records"][0]["metrics"]["input_tokens"]=100
        b["records"][0]["metrics"]["input_tokens"]=75
        b["records"][1]["metrics"]["input_tokens"]=500
        r=trial.compare(cases,a,b)
        self.assertEqual(r["changes"]["improved"],1)
        self.assertEqual(r["changes"]["both_pass"],11)
        self.assertEqual(r["metrics"]["input_tokens"]["paired"],1)
        self.assertEqual(r["metrics"]["input_tokens"]["plugin_mean"],75)
        self.assertTrue(r["critical_gate_pass"])
        key=next(iter(b["records"][1]["critical"]))
        b["records"][1]["critical"][key]=True
        self.assertFalse(trial.compare(cases,a,b)["critical_gate_pass"])
    def test_fail_closed(self):
        cases=trial.select("development")
        a,b=self.runs(cases)
        for key,value in (("model","other"),("scenario_fingerprint","wrong"),("settings_id","other"),("execution_mode","live-tools"),("revision","other")):
            c=copy.deepcopy(b)
            c[key]=value
            with self.assertRaises(ValueError):
                trial.compare(cases,a,c)
        for key,value in (("evidence",""),("transcript_ref",None),("metrics",{"input_tokens":True})):
            c=copy.deepcopy(b)
            c["records"][0][key]=value
            with self.assertRaises(ValueError):
                trial.compare(cases,a,c)
        with self.assertRaises(ValueError):
            trial.compare(cases,a,trial.template(cases))
