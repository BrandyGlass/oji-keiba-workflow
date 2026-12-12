"""Portable transactional registry. One SQLite database per experiment."""
import argparse,hashlib,json,math,sqlite3
from pathlib import Path
from datetime import datetime,timezone
def record(output,inputs,raw,run_id,method,trial,metadata):
    if method not in ("P0-control-v2","P1-v2","P2-v2") or type(trial)!=int or not 1<=trial<=5:raise ValueError("slot")
    if not isinstance(run_id,str) or not run_id.strip():raise ValueError("run ID")
    def digest(p):
        b=Path(p).read_bytes()
        return {"name":Path(p).name,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
    allowed=("model","reasoning","started_at","completed_at","input_tokens","elapsed_seconds","reference_route","independence","market_isolation","outcome","attempt","retry_of")
    if set(metadata)-set(allowed):raise ValueError("unknown metadata")
    m={k:metadata.get(k) for k in allowed}
    if m["outcome"] not in ("SUCCESS","REFUSED","INVALID_JSON","REFERENCE_FAILED","TIMEOUT","OTHER_FAILURE",None):raise ValueError("outcome")
    for k in ("input_tokens","elapsed_seconds"):
        v=m[k]
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0 or (k=="input_tokens" and type(v)!=int)):raise ValueError(k)
    attempt=m["attempt"] if m["attempt"] is not None else 1
    if type(attempt)!=int or attempt<1:raise ValueError("attempt")
    m["attempt"]=attempt
    if not inputs:raise ValueError("inputs")
    r={"run_id":run_id,"method":method,"trial":trial,"recorded_at":datetime.now(timezone.utc).isoformat(),"inputs":[digest(p) for p in inputs],"raw":digest(raw) if raw else None,"metadata":m,"research_only":True,"audit_verdict":"PENDING"}
    if m["outcome"]=="SUCCESS" and (not raw or not r["raw"]["bytes"]):raise ValueError("success without raw")
    slot=json.dumps(sorted(x["sha256"] for x in r["inputs"]))
    db=sqlite3.connect(output,timeout=30)
    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, method TEXT, trial INTEGER, slot TEXT, attempt INTEGER, payload TEXT, UNIQUE(method,trial,slot,attempt))")
        db.execute("BEGIN IMMEDIATE")
        if attempt==1 and m["retry_of"] is not None:raise ValueError("first retry")
        if attempt>1 and not db.execute("SELECT 1 FROM runs WHERE id=? AND method=? AND trial=? AND slot=? AND attempt=?",(m["retry_of"],method,trial,slot,attempt-1)).fetchone():raise ValueError("invalid retry")
        db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?)",(run_id,method,trial,slot,attempt,json.dumps(r,ensure_ascii=False,allow_nan=False)))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:db.close()
    return r
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output");a.add_argument("run_id");a.add_argument("method");a.add_argument("trial",type=int);a.add_argument("--inputs",nargs="+",required=True);a.add_argument("--raw");a.add_argument("--metadata",required=True);x=a.parse_args()
    record(x.output,x.inputs,x.raw,x.run_id,x.method,x.trial,json.loads(Path(x.metadata).read_text(encoding="utf-8")))
