# Temporary: today's OpenAlex allowance and reset time. Prints numbers only.
import datetime, json, os, urllib.parse, urllib.request
url = "https://api.openalex.org/rate-limit?" + urllib.parse.urlencode({"api_key": os.environ.get("OPENALEX_API_KEY", "")})
with urllib.request.urlopen(url, timeout=60) as r:
    body = json.load(r)
body = body.get("rate_limit", body)
now = datetime.datetime.now(datetime.timezone.utc)
print("LIMIT now", now.isoformat(timespec="seconds"), "used", body.get("daily_used_usd"), "left", body.get("daily_remaining_usd"),
      "resets_at", (now + datetime.timedelta(seconds=body.get("resets_in_seconds", 0))).isoformat(timespec="seconds"), "resets_at_field", body.get("resets_at"))
