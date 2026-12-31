# Temporary: what is left of today's OpenAlex allowance. Prints numbers only.
import json, os, urllib.parse, urllib.request, urllib.error
key = os.environ.get("OPENALEX_API_KEY", "")
url = "https://api.openalex.org/rate-limit?" + urllib.parse.urlencode({"api_key": key})
try:
    with urllib.request.urlopen(url, timeout=60) as r:
        body = json.load(r)
    body = body.get("rate_limit", body)
    print("LIMIT", json.dumps({k: v for k, v in body.items() if isinstance(v, (int, float, dict))}))
except urllib.error.HTTPError as e:
    print("LIMIT HTTP", e.code)
