"""Check candidate archive bytes against recorded publisher digest, never install."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "docs/office-artifact-candidates.json"


def verify(provider, path, manifest=None):
    data = manifest if manifest is not None else json.loads(MANIFEST.read_text(encoding="utf-8"))
    spec = data["providers"][provider]
    artifact = spec["artifact"]
    if artifact is None:
        raise ValueError("No publisher artifact digest recorded")
    path = Path(path)
    if path.name != artifact["name"] or not path.is_file():
        raise ValueError("Expected named local artifact")
    with path.open("rb") as handle:
        actual = hashlib.file_digest(handle, "sha256").hexdigest()
    return {"provider": provider, "candidate_version": spec["candidate_version"],
            "archive_digest_matches": hmac.compare_digest(actual, artifact["sha256"]),
            "sha256": actual, "source_equivalence_verified": False,
            "license_approved": False, "authorized_for_students": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("excel", "access"))
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.provider, args.archive)
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps(result, indent=2))
    return 0 if result["archive_digest_matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
