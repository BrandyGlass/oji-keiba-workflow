import json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
def validate(p,d,s):
    errors=[e.message for e in Draft202012Validator(s).iter_errors(p)]
    if errors:return errors
    roster={h["horse_id"]:h for h in d["horses"]}
    if len(roster)!=len(d["horses"]):errors.append("duplicate roster ID")
    ids=[h["horse_id"] for h in p["horses"]]
    if p["race_id"]!=d["race_id"]:errors.append("race mismatch")
    if len(ids)!=len(set(ids)) or not set(ids)<=roster.keys():errors.append("roster IDs")
    if p["status"]!="保留" and set(ids)!=roster.keys():errors.append("incomplete roster")
    for h in p["horses"]:
        r=roster.get(h["horse_id"])
        if r and (h["name"],h["number"])!=(r["name"],r["number"]):errors.append("identity")
    marks=[i for g in p["marks"].values() for i in g]
    if len(marks)!=len(set(marks)) or not set(marks)<=set(ids):errors.append("marks")
    groups=[frozenset(g) for g in p["tie_groups"]]
    expected=[frozenset(p["marks"][m]) for m in ("△","☆") if len(p["marks"][m])>1]
    if len(groups)!=len(set(groups)) or set(groups)!=set(expected):errors.append("tie groups: review interpretation")
    if any(len(p["marks"][m])>1 for m in ("○","▲")):errors.append("upper tie: review interpretation")
    q=p["details"]
    for key,required in (("horses",set(ids)),("finish_evidence",set(marks)|{c["horse_id"] for c in q["candidates"]})):
        found=[h["horse_id"] for h in q[key]]
        if len(found)!=len(set(found)) or not set(found)<=set(ids) or (p["status"]!="保留" and not required<=set(found)):errors.append(key+" coverage")
    def walk(x):
        if isinstance(x,dict):
            if set(x)=={"horse_id","index"}:
                r=roster.get(x["horse_id"])
                if r is None or x["index"]>=len(r["past_runs"]):errors.append("invalid evidence reference")
            for v in x.values():walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
        elif isinstance(x,str) and not x.strip():errors.append("blank text")
    walk(q)
    if any(c["horse_id"] not in ids for c in q["candidates"]):errors.append("candidate ID")
    if p["audit"]["market_used"]!="NO":errors.append("market use not excluded")
    if p["status"]!="保留" and any(not v or not v.strip() for v in p["sections"].values()):errors.append("missing sections")
    if p["status"]!="保留":
        if not q["axis"]["refs"] and q["axis"]["missing"].strip() in ("","なし","不明"):errors.append("axis evidence or explicit missing reason required")
        if p["axis_type"] is None:errors.append("axis type missing")
        if not any(x.strip() for x in p["sources"]):errors.append("sources missing")
    h=p["handover"]
    if h["actual_purchase"] not in (None,"未判定","未確認") or h["budget_and_odds"] is not None or h["abc_status"] not in (None,"未判定"):errors.append("purchase stage contamination")
    if h["axis_type"]!=p["axis_type"]:errors.append("handover axis mismatch")
    for m in ("○","▲"):
        if p["ability_gap"]["◎－"+m] is not None and (not p["marks"]["◎"] or not p["marks"][m]):errors.append("gap without rival")
    if any(p["audit"][k]!="NO" for k in ("current_market_contact","past_market_contact")):errors.append("market isolation unverified: exploratory only")
    return errors
if __name__=="__main__":
    p,d=[json.loads(Path(x).read_text(encoding="utf-8")) for x in sys.argv[1:3]]
    s=json.loads(Path(__file__).with_name("prediction.schema.json").read_text(encoding="utf-8"))
    e=validate(p,d,s);print(json.dumps(e,ensure_ascii=False));sys.exit(bool(e))
