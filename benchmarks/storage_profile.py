"""Offline synthetic storage benchmark. No actual learner data or model calls."""
import json,sys,tempfile,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,save_json

def measure(fn,n=3):
    values=[]
    for _ in range(n):
        start=time.perf_counter()
        fn()
        values.append((time.perf_counter()-start)*1000)
    return round(statistics.median(values),2)

def run():
    rows=[]
    for size in (100,1000,10000):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            s=t.read()
            s["attempts"]=[dict(id=str(i),item="computer-01",topic="computer.general",passed=i%2==0,hints=0,evidence="original-quiz-key",day="2026-12-13") for i in range(size)]
            save_json(t.state_path,s)
            initial=t.state_path.read_bytes()
            row=dict(attempts=size,state_bytes=len(initial),
                     status_ms=measure(lambda:t.status(compact=True)),
                     recommendation_ms=measure(t.next_activity),
                     report_ms=measure(t.learning_report),
                     save_ms=measure(lambda:save_json(t.state_path,s)))
            assert t.state_path.read_bytes()==initial
            assert t.learning_report()["totals"]["auto_attempts"]==size
            rows.append(row)
    return dict(synthetic=True,model_calls=0,median_of=3,rows=rows)
if __name__=="__main__":
    print(json.dumps(run(),indent=2))
