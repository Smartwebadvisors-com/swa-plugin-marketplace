"""Offline evaluation ledger. Never generates images or incurs API costs."""
import argparse, json, pathlib, hashlib
ROOT=pathlib.Path(__file__).parent
def plan(manifest):
    ids=[s["id"] for s in manifest["scenarios"]]
    if len(ids)!=15 or len(set(ids))!=15 or manifest["runs_per_scenario"]!=3:
        raise ValueError("Expected 15 unique scenarios and three runs")
    return [{"scenario":s["id"],"run":i,"status":"NOT RUN","prompt":s["prompt"],"criteria":s["criteria"],"mode":s["mode"]} for s in manifest["scenarios"] for i in range(1,4)]
def summarize(rows):
    return {"planned":len(rows),"not_run":sum(r["status"]=="NOT RUN" for r in rows),"recorded":sum(r["status"]!="NOT RUN" for r in rows)}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    a=p.parse_args()
    raw=(ROOT/"fixtures.json").read_bytes()
    rows=plan(json.loads(raw))
    with open(a.output,"x") as f:
        json.dump({"fixture_sha256":hashlib.sha256(raw).hexdigest(),"summary":summarize(rows),"runs":rows},f,indent=2)
    print(json.dumps(summarize(rows)))
