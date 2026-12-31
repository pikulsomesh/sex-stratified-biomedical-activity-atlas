# Temporary: which openFDA label searches are refused, and do folded terms find accented labels.
import json, sys, unicodedata, urllib.parse, urllib.request, urllib.error
sys.path.insert(0, "scripts")
import atlas_common as common, fetch_fda
from pipeline_common import load_conditions

def fold(t):
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c)).replace("\u2019", "'")

def ask(terms):
    q = "(" + " ".join(f'indications_and_usage:"{t}"' for t in terms) + ") AND _exists_:openfda.application_number"
    url = "https://api.fda.gov/drug/label.json?" + urllib.parse.urlencode({"search": q, "limit": 1})
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.load(r)["meta"]["results"]["total"]
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}"

for c in load_conditions():
    terms = common.condition_terms(c, fetch_fda.MAX_TERMS)
    odd = [t for t in terms if not t.isascii()]
    if odd or c["id"] in ("sjogren-syndrome", "ankylosing-spondylitis"):
        plain = list(dict.fromkeys(fold(t) for t in terms))
        print(c["id"], "all", ask(terms), "| ascii-only", ask([t for t in terms if t.isascii()]),
              "| folded", ask(plain), "| accented-only", ask(odd) if odd else "-", "| odd", odd)
