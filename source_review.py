"""Synthetic-only source adjudication before metadata comparison."""
from datetime import datetime, timezone, timedelta
from audit import FIELDS, typed

def abstain(reason):
    return {key: {"verdict": "abstain", "reason": reason} for key in FIELDS}

def utc_timestamp(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("timestamp required")
    ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if ts.tzinfo is None:
        raise ValueError("offset required")
    return ts.astimezone(timezone.utc)

def compare_sources(value):
    try:
        now = utc_timestamp(value["review_at"])
        sources = value["sources"]
        record, version = value["summary"]["id"], value["expected_version"]
        if not all(isinstance(x, str) and x for x in (record, version)):
            return abstain("record and version must be pinned")
        if not isinstance(sources, list) or not 1 <= len(sources) <= 5:
            return abstain("provide one to five explicit peer sources")
        seen = set()
        for source in sources:
            sid = source["source_id"]
            if not isinstance(sid, str) or not sid or sid in seen:
                return abstain("missing or repeated source ID")
            seen.add(sid)
            if source["id"] != record:
                return abstain("different record")
            if source["version"] != version:
                return abstain("snapshot version differs from pinned version")
            updated = utc_timestamp(source["updated_at"])
            if updated > now or now - updated > timedelta(hours=24):
                return abstain("outside source-update freshness window")
        out = {}
        for key in FIELDS:
            try:
                rows = [
                    {"source_id": s["source_id"], "value": s["fields"][key],
                     "version": s["version"], "updated_at": s["updated_at"]}
                    for s in sources
                ]
                got = [typed(key, row["value"]) for row in rows]
            except (KeyError, TypeError, ValueError):
                out[key] = {"verdict": "abstain", "reason": "incomplete or invalid source field"}
                continue
            if any(v != got[0] for v in got[1:]):
                out[key] = {"verdict": "hold for review", "reason": "equal-authority sources disagree", "sources": rows}
                continue
            try:
                claimed = value["summary"][key]
                verdict = "matches snapshot" if typed(key, claimed) == got[0] else "conflict"
                out[key] = {"verdict": verdict, "reason": "compared normalized metadata",
                            "claimed": claimed, "sources": rows}
            except (KeyError, TypeError, ValueError):
                out[key] = {"verdict": "abstain", "reason": "missing or invalid claimed field", "sources": rows}
        return out
    except (KeyError, TypeError, ValueError, OverflowError):
        return abstain("missing or invalid source metadata")
