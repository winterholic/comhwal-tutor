"""Copy installed license/notice files for human review, not a license decision."""
import argparse
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
from runtime_guard import verify

MAX_FILE=4*1024*1024
def collect(output,packages=None):
    if output.exists():
        raise ValueError("Choose a new evidence directory")
    output.mkdir(parents=True)
    rows=[]
    for name,version in sorted((verify() if packages is None else packages).items()):
        d=md.distribution(name)
        files=[]
        for item in d.files or []:
            parts=str(item).replace("\\","/").split("/")
            lower=[p.lower() for p in parts]
            if not any(p.endswith(".dist-info") for p in lower):
                continue
            if not ("licenses" in lower or lower[-1].startswith(("license","licence","copying","notice"))):
                continue
            src=d.locate_file(item)
            if not src.is_file() or src.stat().st_size>MAX_FILE:
                continue
            data=src.read_bytes()
            dest=Path(name)/f"{len(files)+1:03d}-{Path(parts[-1]).name}"
            target=output/dest
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
            files.append(dict(source=str(item),evidence=dest.as_posix(),sha256=hashlib.sha256(data).hexdigest()))
        rows.append(dict(name=name,version=version,license_expression=d.metadata.get("License-Expression"),
                         license_metadata=d.metadata.get("License"),files=files,review_status="pending"))
    report=dict(packages=rows,missing_notice_files=[r["name"] for r in rows if not r["files"]],
                legal_approval=False,security_clearance=False)
    (output/"inventory.json").write_text(json.dumps(report,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    r=collect(a.output)
    print(json.dumps(dict(packages=len(r["packages"]),missing_notice_files=r["missing_notice_files"],legal_approval=False)))
