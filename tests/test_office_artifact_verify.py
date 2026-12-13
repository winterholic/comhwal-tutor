import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("office_artifact_verify", ROOT / "scripts/office_artifact_verify.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ArtifactTests(unittest.TestCase):
    def test_match_tamper_and_no_authorization(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "candidate.zip"
            p.write_bytes(b"fixture")
            m = {"providers": {"excel": {"candidate_version": "test", "artifact": {
                "name": p.name, "sha256": hashlib.sha256(b"fixture").hexdigest()}}}}
            r = mod.verify("excel", p, m)
            self.assertTrue(r["archive_digest_matches"])
            self.assertFalse(r["authorized_for_students"])
            p.write_bytes(b"changed")
            self.assertFalse(mod.verify("excel", p, m)["archive_digest_matches"])
            with self.assertRaises(ValueError):
                mod.verify("excel", p.with_name("other.zip"), m)

    def test_access_no_digest(self):
        with self.assertRaises(ValueError):
            mod.verify("access", Path("missing.whl"))


if __name__ == "__main__":
    unittest.main()
