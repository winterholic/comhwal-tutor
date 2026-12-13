import importlib.util,sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import wheelhouse as wh
from runtime_guard import LOCK

class WheelhouseTests(unittest.TestCase):
    def fixture(self,tmp):
        root=Path(tmp)
        (root/LOCK).write_text('example==1.0\nwindows-extra==2.0 ; sys_platform == "win32"\n',encoding="utf-8")
        folder=root/"wheels"
        folder.mkdir()
        p=folder/"example-1.0-py3-none-any.whl"
        with ZipFile(p,"w") as z:
            z.writestr("example-1.0.dist-info/METADATA","Name: example\nVersion: 1.0\n")
        return root,folder,p
    def test_roundtrip_and_tampered_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,folder,p=self.fixture(tmp)
            sha=wh.seal(folder,root,"linux")
            self.assertTrue(wh.verify(folder,sha,root,"linux")["verified"])
            with p.open("ab") as f:
                f.write(b"changed")
            with self.assertRaises(ValueError):
                wh.verify(folder,sha,root,"linux")
    def test_wrong_manifest_platform_and_extra(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,folder,p=self.fixture(tmp)
            sha=wh.seal(folder,root,"linux")
            for h,platform in (("0"*64,"linux"),(sha,"win32")):
                with self.assertRaises(ValueError):
                    wh.verify(folder,h,root,platform)
            (folder/"extra.txt").write_text("unexpected")
            with self.assertRaises(ValueError):
                wh.verify(folder,sha,root,"linux")
    def test_hashed_requirements_tamper_and_no_reseal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,folder,p=self.fixture(tmp)
            sha=wh.seal(folder,root,"linux")
            with self.assertRaises(ValueError):
                wh.seal(folder,root,"linux")
            (folder/wh.HASHED).write_text("example==1.0\n")
            with self.assertRaises(ValueError):
                wh.verify(folder,sha,root,"linux")
    def test_missing_and_wrong_version_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,folder,p=self.fixture(tmp)
            with self.assertRaises(ValueError):
                wh.seal(folder,root,"win32")
            (root/LOCK).write_text("example==2.0\n")
            with self.assertRaises(ValueError):
                wh.seal(folder,root,"linux")
