"""Record actual bytes; unknown execution metadata stays null. Not a pre-race lock."""
import argparse,hashlib,json,os,math,fcntl
from pathlib import Path
from datetime import datetime,timezone
def record(output,inputs,raw,run_id,method,trial,metadata):
    if method not in ("P0-control-v2","P1-v2","P2-v2") or not 1<=trial<=5:raise ValueError("slot")
    def digest(p):
        b=Path(p).read_bytes()
        return {"name":Path(p).name,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
    allowed=("model","reasoning","started_at","completed_at","input_tokens","elapsed_seconds","reference_route","independence","market_isolation","outcome","attempt","retry_of")
    if set(metadata)-set(allowed):raise ValueError("unknown metadata")
    m={k:metadata.get(k) for k in allowed}
    r={"run_id":run_id,"method":method,"trial":trial,"recorded_at":datetime.now(timezone.utc).isoformat(),"inputs":[digest(p) for p in inputs],"raw":digest(raw) if raw else None,"metadata":m,"research_only":True,"audit_verdict":"PENDING"}
    if not isinstance(run_id,str) or not run_id.strip():raise ValueError("run ID")
    for k in ("input_tokens","elapsed_seconds"):
        v=m[k]
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0 or (k=="input_tokens" and type(v)!=int)):raise ValueError(k)
    if m["outcome"]=="SUCCESS" and (not raw or not r["raw"]["bytes"]):raise ValueError("success without raw")
    attempt=m["attempt"] if m["attempt"] is not None else 1
    if type(attempt)!=int or attempt<1:raise ValueError("attempt")
    m["attempt"]=attempt
    output=Path(output)
    with open(output.parent/".registry.lock","a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        previous=[]
        for path in output.parent.iterdir():
            if not path.is_file() or path.name.startswith("."):continue
            try: v=json.loads(path.read_text(encoding="utf-8"))
            except (ValueError,UnicodeError):continue
            if isinstance(v,dict) and v.get("research_only") is True and "run_id" in v:previous.append(v)
        if any(v["run_id"]==run_id for v in previous):raise ValueError("duplicate run ID")
        slot=lambda v:(v["method"],v["trial"],v["inputs"])
        if any(slot(v)==slot(r) and v["metadata"].get("attempt",1)==attempt for v in previous):raise ValueError("duplicate slot")
        if attempt==1 and m["retry_of"] is not None:raise ValueError("first retry")
        if attempt>1 and not any(v["run_id"]==m["retry_of"] and slot(v)==slot(r) and v["metadata"].get("attempt",1)==attempt-1 for v in previous):raise ValueError("invalid retry")
        with open(output,"x",encoding="utf-8") as f:json.dump(r,f,ensure_ascii=False,indent=2)
    return r
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output");a.add_argument("run_id");a.add_argument("method");a.add_argument("trial",type=int);a.add_argument("--inputs",nargs="+",required=True);a.add_argument("--raw");a.add_argument("--metadata",required=True);x=a.parse_args()
    record(x.output,x.inputs,x.raw,x.run_id,x.method,x.trial,json.loads(Path(x.metadata).read_text(encoding="utf-8")))
