import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/"plugins/comhwal-tutor/tools"
sys.path.insert(0,str(TOOLS))
from tutor import Tutor

class WorkspaceSafetyTests(unittest.TestCase):
    def test_cross_process_busy_and_released(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            command=[sys.executable,str(TOOLS/"tutor.py"),"--workspace",tmp,"quiz","--topic","computer.general"]
            with t.lock.hold():
                result=subprocess.run(command,capture_output=True,text=True,timeout=20)
                self.assertNotEqual(result.returncode,0)
                self.assertIn("Workspace busy",result.stderr)
                self.assertIsNone(t.status()["pending"])
            result=subprocess.run(command,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(t.status()["pending"]["id"],json.loads(result.stdout)["id"])

    def test_restore_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            backup=t.backup_state()
            q=t.quiz("computer.general")
            with self.assertRaises(ValueError):
                t.backup_state()
            with self.assertRaises(ValueError):
                t.restore_state(backup["id"],True)
            t.submit_quiz(q["id"],2,0)
            prior=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.restore_state(backup["id"],False)
            self.assertEqual(t.state_path.read_bytes(),prior)
            result=t.restore_state(backup["id"],True)
            self.assertTrue(result["prior_state_preserved"])
            self.assertEqual(t.status()["attempts"],0)
            recovery=list((t.private/"recovery").glob("*.json"))
            self.assertEqual(len(recovery),1)
            self.assertEqual(recovery[0].read_bytes(),prior)
            self.assertEqual(t.list_backups()["backups"][0]["id"],backup["id"])

    def test_corrupted_snapshot_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            good=t.backup_state()
            bad=t.backup_state()
            p=t.private/"backups"/(bad["id"]+".json")
            data=json.loads(p.read_text(encoding="utf-8"))
            data["state"]["profile"]["grade"]=2
            p.write_text(json.dumps(data),encoding="utf-8")
            before=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.restore_state(bad["id"],True)
            self.assertEqual(before,t.state_path.read_bytes())
            self.assertTrue(any(x.get("invalid") for x in t.list_backups()["backups"]))
            with self.assertRaises(ValueError):
                t.restore_state("../state",True)
            t.state_path.write_bytes(b"invalid JSON")
            t.restore_state(good["id"],True)
            self.assertEqual(t.status()["profile"]["grade"],1)
            self.assertTrue(any(p.read_bytes()==b"invalid JSON" for p in (t.private/"recovery").glob("*.json")))

    def test_restore_does_not_touch_workbooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            b=t.backup_state()
            q=t.practice("excel.references")
            path=Path(q["path"])
            raw=path.read_bytes()
            t.abandon(q["id"])
            t.restore_state(b["id"],True)
            self.assertEqual(path.read_bytes(),raw)
