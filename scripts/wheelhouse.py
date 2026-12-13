"""Seal and verify a local, platform-specific wheelhouse; never downloads packages."""
import argparse
import hashlib
import json
import sys
import re
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile
from runtime_guard import ROOT, LOCK, canonical, expected

MANIFEST="manifest.json"
HASHED="requirements-hashed.txt"
MAX_WHEEL=128*1024*1024

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def metadata(path):
    with ZipFile(path) as z:
        candidates=[i for i in z.infolist() if i.filename.endswith(".dist-info/METADATA")]
        if len(candidates)!=1 or candidates[0].file_size>1024*1024:
            raise ValueError("Invalid wheel metadata: "+path.name)
        m=BytesParser().parsebytes(z.read(candidates[0]))
        return canonical(m["Name"]),m["Version"]

def wheel_files(directory):
    files={}
    for p in directory.iterdir():
        if p.is_symlink():
            raise ValueError("Wheelhouse must not contain symlinks")
        if p.name in (MANIFEST,HASHED):
            if not p.is_file():
                raise ValueError("Invalid wheelhouse manifest path")
            continue
        if not p.is_file() or p.suffix!=".whl" or not re.fullmatch(r"[A-Za-z0-9_.+-]+\.whl",p.name):
            raise ValueError("Unexpected wheelhouse entry: "+p.name)
        if p.stat().st_size>MAX_WHEEL:
            raise ValueError("Wheel exceeds size limit")
        files[p.name]=p
    return files

def hashed_requirements(rows):
    return "".join(f'{r["name"]}=={r["version"]} --hash=sha256:{r["sha256"]}\n'
                   for r in sorted(rows,key=lambda r:r["name"]))

def seal(directory,root=ROOT,system=None):
    system=sys.platform if system is None else system
    if system not in ("linux","win32"):
        raise ValueError("Unsupported wheelhouse platform")
    if any((directory/n).exists() for n in (MANIFEST,HASHED)):
        raise ValueError("Use a new wheelhouse; refusing to overwrite manifest")
    want=expected(root,system)
    rows=[]
    seen={}
    for name,p in sorted(wheel_files(directory).items()):
        pkg,version=metadata(p)
        if pkg in seen or want.get(pkg)!=version:
            raise ValueError("Unexpected package or duplicate wheel: "+name)
        seen[pkg]=version
        rows.append(dict(name=pkg,version=version,filename=name,bytes=p.stat().st_size,sha256=digest(p)))
    if seen!=want:
        raise ValueError("Incomplete wheelhouse")
    data=dict(schema=1,platform=system,python="3.11",architecture="x64",
              lock_sha256=digest(root/LOCK),wheels=rows)
    (directory/HASHED).write_text(hashed_requirements(rows),encoding="utf-8",newline="\n")
    (directory/MANIFEST).write_text(json.dumps(data,sort_keys=True,indent=2)+"\n",encoding="utf-8",newline="\n")
    return digest(directory/MANIFEST)

def verify(directory,manifest_sha256,root=ROOT,system=None):
    system=sys.platform if system is None else system
    if not re.fullmatch(r"[a-fA-F0-9]{64}",manifest_sha256):
        raise ValueError("Expected manifest SHA-256 is required")
    files=wheel_files(directory)
    manifest=directory/MANIFEST
    if not manifest.is_file() or manifest.stat().st_size>1024*1024 or digest(manifest)!=manifest_sha256.lower():
        raise ValueError("Manifest hash mismatch")
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if (data.get("schema"),data.get("platform"),data.get("python"),data.get("architecture"),data.get("lock_sha256"))!=(1,system,"3.11","x64",digest(root/LOCK)):
        raise ValueError("Wheelhouse platform or lock mismatch")
    rows=data["wheels"]
    want=expected(root,system)
    seen={}
    names=set()
    for r in rows:
        name=r["filename"]
        pkg=r["name"]
        if name in names or pkg in seen or name not in files or want.get(pkg)!=r["version"]:
            raise ValueError("Unexpected or duplicate manifest entry")
        p=files[name]
        if p.stat().st_size!=r["bytes"] or digest(p)!=r["sha256"]:
            raise ValueError("Wheel integrity mismatch: "+name)
        if metadata(p)!=(pkg,r["version"]):
            raise ValueError("Wheel identity mismatch")
        seen[pkg]=r["version"]
        names.add(name)
    if seen!=want or names!=set(files):
        raise ValueError("Wheelhouse package set mismatch")
    hashed=directory/HASHED
    if not hashed.is_file() or hashed.stat().st_size>1024*1024 or hashed.read_bytes()!=hashed_requirements(rows).encode("utf-8"):
        raise ValueError("Hashed requirements mismatch")
    return dict(verified=True,packages=len(rows),manifest_sha256=manifest_sha256.lower(),
                artifact_integrity=True,provenance_approved=False,license_approval=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("seal","verify"))
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--manifest-sha256")
    a=p.parse_args()
    try:
        if a.action=="seal":
            print(seal(a.directory))
        else:
            if not a.manifest_sha256:
                raise ValueError("Pass the independently retained manifest SHA-256")
            print(json.dumps(verify(a.directory,a.manifest_sha256)))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print("Wheelhouse verification failed: "+str(exc),file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
