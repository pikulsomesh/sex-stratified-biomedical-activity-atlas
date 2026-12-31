# Temporary: what ingredient strings look like.
import csv, glob, random, re
csv.field_size_limit(10**9)
for name, col in (("fda", "active_ingredients"), ("ema", "active_substance")):
    path = glob.glob(f"rows/**/{name}.csv", recursive=True)[0]
    vals = sorted({r[col] for r in csv.DictReader(open(path, newline="", encoding="utf-8")) if r.get("mapping_status") == "mapped"})
    print(name.upper(), "distinct strings", len(vals), "empty", sum(not v for v in vals))
    multi = [v for v in vals if re.search(r"[;,/+|]| and ", v)]
    random.seed(1)
    print("MULTI", len(multi))
    for v in random.sample(multi, min(30, len(multi))):
        print("S|", v[:160])
    for v in random.sample(vals, min(15, len(vals))):
        print("T|", v[:100])
