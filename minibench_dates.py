"""Read-only: when does MiniBench run, and how many questions are open? Makes no forecasts and spends nothing.

Run by .github/workflows/check_minibench.yaml. It only sends GET requests to the official Metaculus API with B-01's own
token, and prints public facts (names, dates, counts). The token is never printed.
"""
import os
import sys
from datetime import datetime, timezone

import requests

API = "https://www.metaculus.com/api"
SEASON = 33121  # Fall 2026 FutureEval (forecasting_tools: FE_FALL_2026_ID)


def get(path, **params):
    token = "".join(os.environ["METACULUS_TOKEN"].split())
    r = requests.get(f"{API}{path}", params=params, headers={"Authorization": f"Token {token}"}, timeout=40)
    return r.status_code, (r.json() if r.ok else None)


def dates(project):
    keys = ("id", "name", "slug", "start_date", "close_date", "forecasting_end_date", "is_ongoing", "prize_pool")
    return {k: project.get(k) for k in keys if project.get(k) is not None}


def main():
    print("now (UTC):", datetime.now(timezone.utc).isoformat(timespec="minutes"))
    for path in ("/projects/tournaments/minibench/", "/projects/minibenches/", f"/projects/tournaments/{SEASON}/"):
        code, data = get(path)
        print("\n" + path, code)
        rows = data if isinstance(data, list) else data.get("results", [data]) if isinstance(data, dict) else []
        rows = sorted((dates(p) for p in rows), key=lambda d: str(d.get("start_date") or ""))
        for row in rows[-6:]:
            print("  ", row)
    for name, tournament in (("minibench", "minibench"), ("season", SEASON)):
        for status in ("open", "upcoming"):
            code, data = get("/posts/", tournaments=tournament, statuses=status, limit=100)
            posts = (data or {}).get("results", [])
            print(f"\n{name} {status}: HTTP {code}, total {(data or {}).get('count')}, listed {len(posts)}")
            opens = sorted(str(p.get("open_time") or p.get("published_at") or "")[:16] for p in posts)
            closes = sorted(str(p.get("scheduled_close_time") or "")[:16] for p in posts)
            if posts:
                print("   opened from", opens[0], "to", opens[-1], "| closing from", closes[0], "to", closes[-1])
                done = sum(1 for p in posts if ((p.get("question") or {}).get("my_forecasts") or {}).get("latest"))
                print("   already forecast by B-01 (of listed):", done)
    for status in ("resolved", "closed"):
        code, data = get("/posts/", tournaments="minibench", statuses=status, limit=100, order_by="-open_time")
        posts = (data or {}).get("results", [])
        days = sorted({str(p.get("open_time") or "")[:10] for p in posts})
        print(f"\nminibench {status}: HTTP {code}, opening days of the newest {len(posts)}:", days[-12:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
