# Temporary: a fixed sample of grant matches from the rerun, for a hand check.
import csv, glob, hashlib, collections
csv.field_size_limit(10**9)
for path in sorted(glob.glob("rows/**/*.csv", recursive=True)):
    name = path.split("/")[1].replace("rows-", "")
    with open(path, newline="", encoding="utf-8") as h:
        rows = list(csv.DictReader(h))
    key = lambda r: hashlib.sha256((r["condition_id"] + r["source_record_id"] + "s").encode()).hexdigest()
    n = {"nih": 40, "ukri": 25, "360giving": 25, "cordis": 15, "wellcome": 10}.get(name, 0)
    print("SOURCE", name, len(rows))
    for r in sorted(rows, key=key)[:n]:
        print(f"M|{name}|{r['condition_id']}|{r['matched_term']}|{r['title'][:140]}")
