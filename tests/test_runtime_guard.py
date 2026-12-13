import importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("runtime_guard",ROOT/"scripts/runtime_guard.py")
guard=importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class RuntimeGuardTests(unittest.TestCase):
    def test_lock_and_baseline(self):
        linux=guard.expected(system="linux")
        win=guard.expected(system="win32")
        self.assertEqual(len(linux),30)
        self.assertEqual(set(win)-set(linux),{"pywin32"})
        self.assertEqual({k:v for k,v in win.items() if k in linux},linux)
        for name in ("requirements.txt","requirements-mcp.txt"):
            for row in (ROOT/name).read_text().splitlines():
                if row.strip():
                    n,v=row.split("==")
                    self.assertEqual(linux[guard.canonical(n)],v)
        baseline=json.loads((ROOT/"docs/dependency-baseline.json").read_text(encoding="utf-8"))
        self.assertEqual({p["name"]:p["version"] for p in baseline["packages"]},win)

    def test_mismatch(self):
        diff=guard.differences({"a":"1","b":"2"},{"a":"2","c":"3"})
        self.assertEqual(diff["missing"],["b"])
        self.assertEqual(diff["extra"],["c"])
        self.assertEqual(diff["version_mismatches"],{"a":{"expected":"1","installed":"2"}})

    def test_marker_missing_stale_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ready.json"
            data={"source_fingerprint":"old","python":"3.11.9"}
            with self.assertRaises(ValueError):
                guard.check_marker(path,data)
            guard.write_marker(path,data)
            guard.check_marker(path,data)
            with self.assertRaises(ValueError):
                guard.check_marker(path,dict(data,source_fingerprint="new"))
            self.assertEqual(json.loads(path.read_text()),data)

    def test_fingerprint_changes_on_source_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in (guard.LOCK,"requirements.txt","requirements-mcp.txt"):
                (root/name).write_text("a==1")
            source=root/"plugins/comhwal-tutor/tools/tutor.py"
            source.parent.mkdir(parents=True)
            source.write_text("old")
            a=guard.fingerprint(root)
            source.write_text("new")
            self.assertNotEqual(a,guard.fingerprint(root))
