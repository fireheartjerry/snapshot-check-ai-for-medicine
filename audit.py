"""Compare fictional registry metadata, not clinical claims."""
import json
import sys
import unicodedata
from datetime import date

FIELDS = ("first_posted", "recruitment", "sites")
STATUS = {"recruiting": "recruiting", "open to recruitment": "recruiting",
          "not yet recruiting": "not yet recruiting", "completed": "completed",
          "active not recruiting": "active not recruiting", "withdrawn": "withdrawn"}

def norm(value):
    if not isinstance(value, str):
        raise ValueError("text required")
    value = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
    if not value:
        raise ValueError("empty value")
    return value

def typed(key, value):
    if key == "recruitment":
        return STATUS[norm(value)]
    if key == "first_posted":
        return date.fromisoformat(value).isoformat()
    if not isinstance(value, list) or not value:
        raise ValueError("nonempty sites list required")
    return tuple(sorted({norm(item) for item in value}))

def audit(summary, snapshot, as_of, horizon=30):
    if not isinstance(horizon, int) or horizon < 0:
        raise ValueError("invalid freshness horizon")
    try:
        now = date.fromisoformat(as_of)
        capture = date.fromisoformat(snapshot["captured"])
        reason = ("stale snapshot" if (now-capture).days > horizon
                  else "future snapshot" if capture > now else None)
        if not summary.get("id") or summary["id"] != snapshot.get("id"):
            reason = "missing or different record ID"
        if not snapshot.get("version"):
            reason = "missing snapshot version"
    except (KeyError, ValueError, TypeError, AttributeError):
        reason = "missing or invalid snapshot"
    results = {}
    for key in FIELDS:
        out = {"verdict": "abstain", "reason": reason or "missing or invalid field"}
        if reason is None:
            try:
                quote, source = summary[key], snapshot["fields"][key]
                same = typed(key, quote) == typed(key, source)
                out = {"verdict": "matches snapshot" if same else "conflict",
                       "reason": "compared normalized metadata",
                       "provenance": {"id": snapshot["id"], "version": snapshot["version"],
                                      "captured": snapshot["captured"], "field": key},
                       "claimed": quote, "recorded": source}
            except (KeyError, ValueError, TypeError):
                pass
        results[key] = out
    return results

if __name__ == "__main__":
    value = json.load(sys.stdin)
    print(json.dumps(audit(value["summary"], value["snapshot"], value["as_of"]), indent=2))
