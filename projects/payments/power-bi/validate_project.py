"""Validate report schema, layout and synthetic data independently of Desktop."""
from pathlib import Path
import base64, csv, collections, json, re, urllib.request, hashlib
from jsonschema import validators
from referencing import Registry, Resource
from functools import lru_cache

root=Path(__file__).resolve().parent
@lru_cache(maxsize=None)
def retrieve(uri):
    url=uri.split("#",1)[0]
    if not url.startswith("https://developer.microsoft.com/json-schemas/fabric/"):
        raise RuntimeError("Unexpected schema URL: "+url)
    with urllib.request.urlopen(url,timeout=20) as response:
        return Resource.from_contents(json.load(response))
reg=Registry(retrieve=retrieve)
errors=[]; count=0
for path in root.rglob("*"):
    if path.suffix not in (".json",".pbir",".pbip",".pbism"):continue
    obj=json.loads(path.read_text(encoding="utf-8"))
    if "$schema" not in obj:continue
    schema=retrieve(obj["$schema"]).contents
    cls=validators.validator_for(schema)
    for err in cls(schema,registry=reg).iter_errors(obj):
        errors.append((str(path.relative_to(root)),list(err.absolute_path),err.message[:500]))
    count+=1
print(count,"Microsoft JSON-schema validations")
for error in errors: print(error)
assert not errors, "PBIP/PBIR schema errors"
rows=list(csv.DictReader((root/"payment_attempts.csv").open()))
assert len(rows)==len({r["attempt_id"] for r in rows})==4800
counts=collections.Counter(r["status"] for r in rows)
breaches=sum(int(r["response_ms"])>2000 for r in rows)
mismatches=sum(r["status"]=="Successful" and r["ledger_check"]=="Mismatch" for r in rows)
assert counts=={"Successful":4486,"Failed":233,"Pending":81}
assert breaches==176 and mismatches==17
print("Reconciled:", dict(counts),breaches,"latency breaches,",mismatches,"mismatches")
tmdl=(root/"PaymentsQA.SemanticModel/definition/tables/Payments.tmdl").read_text()
chunks=re.search(r"EncodedCSV = Text.Combine\(\{(.*?)\}\)",tmdl,re.S).group(1)
embedded=base64.b64decode("".join(re.findall(r'"([A-Za-z0-9+/=]+)"',chunks)))
assert embedded==(root/"payment_attempts.csv").read_bytes()
print("Embedded model CSV is byte-identical to project data.")
column_names=set(re.findall(r"^\tcolumn (?:'([^']+)'|(\w+))",tmdl,re.M));column_names={a or b for a,b in column_names}
measure_names=set(re.findall(r"^\tmeasure (?:'([^']+)'|(\w+)) =",tmdl,re.M));measure_names={a or b for a,b in measure_names}
visuals=list(root.rglob("visual.json"))
for path in visuals:
    o=json.loads(path.read_text());p=o["position"]
    assert p["x"]>=0 and p["y"]>=0 and p["x"]+p["width"]<=1280 and p["y"]+p["height"]<=800
    for role in o["visual"].get("query",{}).get("queryState",{}).values():
        for proj in role["projections"]:
            kind, field=next(iter(proj["field"].items()))
            assert field["Expression"]["SourceRef"]["Entity"]=="Payments"
            assert field["Property"] in (measure_names if kind=="Measure" else column_names)
print(f"Validated {len(visuals)} visual positions and semantic field references.")
print("Runtime rendering and DAX execution must still be checked in Power BI Desktop on Windows.")
