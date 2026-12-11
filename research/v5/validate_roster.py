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
        if not any(set(group)<=set(m) for m in pred["marks"].values()): errors.append("tie/mark mismatch")
    return errors
if __name__=="__main__":
    with open(sys.argv[1],encoding="utf-8") as f: pred=json.load(f)
    with open(sys.argv[2],encoding="utf-8") as f: roster=json.load(f)
    errors=validate(pred,roster)
    print(json.dumps(errors,ensure_ascii=False))
    sys.exit(bool(errors))
