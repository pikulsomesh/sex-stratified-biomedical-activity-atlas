# Temporary: how many counted EU medicines are generics or biosimilars.
import csv, collections, glob
csv.field_size_limit(10**9)
path = [p for p in glob.glob("rows/**/ema.csv", recursive=True)][0]
rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
counted = [r for r in rows if r["mapping_status"] == "mapped" and r["medicine_status"].strip().lower().startswith("authoris")]
print("EMA pairs", len(counted))
for col in ("generic_or_hybrid", "biosimilar"):
    print("VALUES", col, dict(collections.Counter(r[col] for r in counted)))
gen = [r for r in counted if r["generic_or_hybrid"].strip().lower() in ("true", "yes", "1")]
print("EXAMPLES", [(r["name_of_medicine"], r["condition_id"]) for r in gen[:8]])
