from __future__ import annotations
import argparse,json,statistics,time
from urllib.error import HTTPError,URLError
from urllib.request import urlopen
GATEWAY="http://127.0.0.1:8080"; INVENTORY="http://127.0.0.1:18002"
def status(url):
    try:
        with urlopen(url,timeout=2) as r:return r.status
    except HTTPError as e:return e.code
    except URLError:return 0
def toggle(on):
    code=status(INVENTORY+("/__test__/fault/on" if on else "/__test__/fault/off"))
    if code!=200:raise RuntimeError(f"fault toggle HTTP {code}")
def wait(expected,timeout=8):
    start=time.perf_counter(); deadline=start+timeout
    while time.perf_counter()<deadline:
        if status(GATEWAY)==expected:return time.perf_counter()-start
        time.sleep(.05)
    raise TimeoutError(f"gateway did not reach HTTP {expected}")
def run_experiment(repetitions=10):
    if repetitions<1:raise ValueError("repetitions must be >= 1")
    trials=[]
    try:
        toggle(False)
        if status(GATEWAY)!=200:raise RuntimeError("baseline gateway is unhealthy")
        for i in range(1,repetitions+1):
            toggle(True); detection=wait(503)
            toggle(False); recovery=wait(200)
            trials.append({"trial":i,"fault_detection_seconds":detection,"recovery_seconds":recovery,"recovered":True})
    finally:toggle(False)
    ds=[x["fault_detection_seconds"] for x in trials]; rs=[x["recovery_seconds"] for x in trials]
    summary=lambda xs:{"mean":statistics.mean(xs),"median":statistics.median(xs),"max":max(xs)}
    return {"experiment":"phase-c1-repeated-controlled-fault-recovery","repetitions_requested":repetitions,"repetitions_completed":len(trials),"all_recovered":len(trials)==repetitions,"fault_detection_seconds":summary(ds),"recovery_seconds":summary(rs),"trials":trials,"measurement_note":"Harness-observed HTTP transition time; not production RTO or SLO.","evidence_boundary":"Controlled local Docker Compose demo only."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repetitions",type=int,default=10);p.add_argument("--output",default="artifacts/phase_c1_fault_recovery.json");a=p.parse_args()
    result=run_experiment(a.repetitions)
    from pathlib import Path
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
