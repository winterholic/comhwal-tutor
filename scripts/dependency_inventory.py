"""Report installed dependency metadata; no network access, no license approval."""
import importlib.metadata as md
import json,platform,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def report():
    direct={}
    for name in ("requirements.txt","requirements-mcp.txt"):
        for line in (ROOT/name).read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                pkg,version=line.split("==",1)
                direct[pkg]=version
    installed=[]
    for dist in md.distributions():
        m=dist.metadata
        name=m.get("Name")
        if not name:
            continue
        installed.append(dict(name=name,version=dist.version,
                              license_expression=m.get("License-Expression"),
                              license=m.get("License"),
                              classifiers=[v for v in m.get_all("Classifier",[]) if v.startswith("License ::")]))
    installed.sort(key=lambda r:r["name"].lower())
    checks={pkg:md.version(pkg)==version for pkg,version in direct.items()}
    return dict(python=platform.python_version(),platform=platform.system(),direct_pins=checks,
                installed=installed,license_approval=False,
                note="Installed environment inventory, not dependency graph or legal review; metadata may be missing.")
if __name__=="__main__":
    data=report()
    print(json.dumps(data,ensure_ascii=True,indent=2))
    if not all(data["direct_pins"].values()):
        sys.exit(1)
