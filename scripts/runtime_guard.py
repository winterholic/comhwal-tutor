"""Offline runtime verification for the pinned Python 3.11 development setup."""
import argparse
import hashlib
import importlib.metadata as md
import json
import os
import platform
import re
import struct
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LOCK="requirements-lock-py311.txt"
BOOTSTRAP={"pip","setuptools","wheel"}

def canonical(name):
    return re.sub(r"[-_.]+","-",name).lower()

def expected(root=ROOT,system=None):
    system=sys.platform if system is None else system
    result={}
    for raw in (root/LOCK).read_text(encoding="utf-8").splitlines():
        line=raw.strip()
        if not line or line.startswith("#"):
            continue
        pin,sep,marker=line.partition(";")
        match=re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+-]+)",pin.strip())
        if not match or (sep and marker.strip()!='sys_platform == "win32"'):
            raise ValueError("Unsupported lock entry")
        name,version=canonical(match[1]),match[2]
        if sep and system!="win32":
            continue
        if name in result or name in BOOTSTRAP:
            raise ValueError("Duplicate or bootstrap lock entry")
        result[name]=version
    return result

def installed():
    result={}
    for d in md.distributions():
        name=canonical(d.metadata["Name"])
        if name in BOOTSTRAP:
            continue
        if name in result:
            raise ValueError("Duplicate installed distribution: "+name)
        result[name]=d.version
    return result

def differences(want,have):
    return {"missing":sorted(set(want)-set(have)),
            "extra":sorted(set(have)-set(want)),
            "version_mismatches":{k:{"expected":want[k],"installed":have[k]}
                                  for k in sorted(set(want)&set(have)) if want[k]!=have[k]}}

def verify():
    if sys.version_info[:2]!=(3,11) or struct.calcsize("P")!=8 or platform.machine().lower() not in ("amd64","x86_64") or sys.platform not in ("linux","win32"):
        raise ValueError("Pinned runtime requires Python 3.11 x64 on Windows/Linux")
    delta=differences(expected(),installed())
    if any(delta.values()):
        raise ValueError("Runtime dependency mismatch: "+json.dumps(delta,sort_keys=True))
    return expected()

def fingerprint(root=ROOT):
    paths=[root/LOCK,root/"requirements.txt",root/"requirements-mcp.txt"]
    for base in ("plugins/comhwal-tutor","scripts","tests","benchmarks"):
        paths.extend(p for p in (root/base).rglob("*") if p.is_file()
                     and p.suffix in (".py",".ps1",".md",".json")
                     and "__pycache__" not in p.parts)
    h=hashlib.sha256()
    for p in sorted(paths,key=lambda p:p.relative_to(root).as_posix()):
        h.update(p.relative_to(root).as_posix().encode("utf-8")+b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()

def readiness():
    return {"schema":1,"source_fingerprint":fingerprint(),"python":platform.python_version(),
            "platform":sys.platform,"dependency_versions":verify(),
            "native_office_verified":False,"claude_verified":False}

def marker():
    if sys.prefix==sys.base_prefix:
        raise ValueError("Setup verification requires a dedicated virtual environment")
    return Path(sys.prefix)/".comhwal-ready.json"

def write_marker(path,data):
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix=".ready-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def check_marker(path,data):
    if not path.is_file() or json.loads(path.read_text(encoding="utf-8"))!=data:
        raise ValueError("Setup verification missing or stale; run Setup again")

def license_inventory():
    """Record installed license-file hashes; not legal approval or wheel hashes."""
    rows=[]
    for name,version in sorted(verify().items()):
        d=md.distribution(name)
        files=[]
        for item in d.files or []:
            parts=str(item).replace("\\","/").lower().split("/")
            if not any(x.endswith(".dist-info") for x in parts):
                continue
            if not ("licenses" in parts or parts[-1].startswith(("license","licence","copying","notice"))):
                continue
            p=d.locate_file(item)
            if p.is_file():
                files.append({"path":str(item),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
        rows.append({"name":name,"version":version,"license_expression":d.metadata.get("License-Expression"),
                     "license_files":files})
    return {"packages":rows,"license_approval":False,"artifact_hashes_verified":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("verify","mark","check","licenses"))
    a=p.parse_args()
    try:
        if a.action=="licenses":
            print(json.dumps(license_inventory(),ensure_ascii=True,indent=2))
            return
        data=readiness()
        if a.action=="mark":
            write_marker(marker(),data)
        elif a.action=="check":
            check_marker(marker(),data)
        print(json.dumps({"verified":True,"action":a.action,"packages":len(data["dependency_versions"]),
                          "source_fingerprint":data["source_fingerprint"],
                          "native_office_verified":False,"claude_verified":False}))
    except (ValueError,OSError,KeyError) as exc:
        print("Runtime verification failed: "+str(exc),file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
