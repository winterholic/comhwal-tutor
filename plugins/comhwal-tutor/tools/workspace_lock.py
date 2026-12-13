"""Cross-process advisory lock for a single dedicated local workspace."""
import os
import threading
from contextlib import contextmanager
from functools import wraps

class WorkspaceLock:
    def __init__(self,path):
        self.path=path
        self.thread_lock=threading.RLock()
        self.depth=0

    @contextmanager
    def hold(self):
        with self.thread_lock:
            if self.depth:
                self.depth+=1
                try:
                    yield
                finally:
                    self.depth-=1
                return
            self.path.parent.mkdir(parents=True,exist_ok=True)
            # The lock file must remain in place. The OS releases locks at process exit.
            with self.path.open("a+b") as f:
                if os.fstat(f.fileno()).st_size==0:
                    f.write(b"\0")
                    f.flush()
                f.seek(0)
                try:
                    if os.name=="nt":
                        import msvcrt
                        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                    else:
                        import fcntl
                        fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                except OSError as exc:
                    raise ValueError("Workspace busy or lock unavailable; close the other operation and retry") from exc
                self.depth=1
                try:
                    yield
                finally:
                    self.depth=0
                    f.seek(0)
                    if os.name=="nt":
                        msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
                    else:
                        fcntl.flock(f.fileno(),fcntl.LOCK_UN)

def locked(method):
    @wraps(method)
    def wrapper(self,*args,**kwargs):
        with self.lock.hold():
            return method(self,*args,**kwargs)
    return wrapper
