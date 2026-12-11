"""Semantic roster checks; run after JSON Schema validation."""
import json,sys
def validate(pred, roster):
    errors=[]
    expected={h["horse_id"]:h for h in roster["horses"]}
    if len(expected)!=len(roster["horses"]): errors.append("duplicate roster ID")
    if pred["race_id"]!=roster["race_id"]: errors.append("race mismatch")
    ids=[h["horse_id"] for h in pred["horses"]]
    if len(ids)!=len(set(ids)): errors.append("duplicate horse ID")
    if pred["status"]!="保留" and set(ids)!=set(expected): errors.append("roster mismatch")
    if not set(ids)<=set(expected): errors.append("unknown horse")
    for h in pred["horses"]:
        e=expected.get(h["horse_id"])
        if e and (h["name"]!=e["name"] or h["number"]!=e["number"]): errors.append("horse identity mismatch")
    marks=[i for group in pred["marks"].values() for i in group]
    if len(marks)!=len(set(marks)) or not set(marks)<=set(ids): errors.append("invalid marks")
    if len(pred["marks"]["◎"])>1: errors.append("multiple honmei")
    seen=set()
    for group in pred["tie_groups"]:
        if len(group)<2 or len(set(group))!=len(group) or not set(group)<=set(ids) or seen.intersection(group): errors.append("invalid tie group")
        seen.update(group)
        if not any(set(group)<=set(pred["marks"][m]) for m in ("△","☆")): errors.append("tie/mark mismatch")
    a=pred["audit"]
    if a["market_used"]=="YES": errors.append("market use prohibited")
    if a["market_used"]=="YES" and a["current_market_contact"]==a["past_market_contact"]=="NO": errors.append("market audit contradiction")
    return errors

def validate_run(run, roster, previous=()):
    errors=[]
    pred=run["prediction"]
    if run["race_id"]!=roster["race_id"]: errors.append("run race mismatch")
    if pred is not None:
        errors.extend(validate(pred,roster))
        if pred["race_id"]!=run["race_id"]: errors.append("prediction race mismatch")
    a=run["audit"]
    if a["verdict"]=="PASS" and (run["outcome"]!="SUCCESS" or a["format_valid"] is not True or a["review_status"]!="REVIEWED" or any(a[k] for k in ("critical_violations","missing_fields","evidence_errors")) or pred is None or pred["status"]=="保留"): errors.append("invalid audit pass")
    if any(r["run_id"]==run["run_id"] for r in previous): errors.append("duplicate run ID")
    slot=lambda r:(r["race_id"],r["method"],r["trial"])
    if any(slot(r)==slot(run) and r["attempt"]==run["attempt"] for r in previous): errors.append("duplicate attempt")
    if run["attempt"]>1 and not any(r["run_id"]==run["retry_of"] and slot(r)==slot(run) and r["attempt"]==run["attempt"]-1 for r in previous): errors.append("invalid retry link")
    return errors

if __name__=="__main__":
    with open(sys.argv[1],encoding="utf-8") as f: pred=json.load(f)
    with open(sys.argv[2],encoding="utf-8") as f: roster=json.load(f)
    errors=validate(pred,roster)
    print(json.dumps(errors,ensure_ascii=False))
    sys.exit(bool(errors))
