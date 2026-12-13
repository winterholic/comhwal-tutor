"""Read-only capability hints; never starts Office or changes registry."""
import importlib.util
import json
import platform
import shutil
import sys

def registry_hint(app):
    if sys.platform!="win32":
        return {"status":"not-windows","registered":False}
    import winreg
    # COM ProgID presence is not proof of a working, licensed installation.
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,app+".Application\\CLSID") as key:
            value,_=winreg.QueryValueEx(key,None)
            return {"status":"registered-unverified","registered":bool(value)}
    except FileNotFoundError:
        return {"status":"not-found","registered":False}
    except OSError:
        return {"status":"unavailable","registered":False}

def probe():
    return {"platform":platform.system(),"python":platform.python_version(),
            "openpyxl":importlib.util.find_spec("openpyxl") is not None,
            "claude_cli":shutil.which("claude") is not None,
            "node":shutil.which("node") is not None,
            "excel":registry_hint("Excel"),"access":registry_hint("Access"),
            "computer_use":"not-tested","native_office":"not-tested",
            "note":"No apps launched; registration is only a capability hint."}

if __name__=="__main__":
    print(json.dumps(probe(),ensure_ascii=True))
