"""Record actual bytes; unknown execution metadata stays null. Not a pre-race lock."""
import argparse,hashlib,json,os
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
    with open(output,"x",encoding="utf-8") as f:json.dump(r,f,ensure_ascii=False,indent=2)
    return r
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output");a.add_argument("run_id");a.add_argument("method");a.add_argument("trial",type=int);a.add_argument("--inputs",nargs="+",required=True);a.add_argument("--raw");a.add_argument("--metadata",required=True);x=a.parse_args()
    record(x.output,x.inputs,x.raw,x.run_id,x.method,x.trial,json.loads(Path(x.metadata).read_text(encoding="utf-8")))
