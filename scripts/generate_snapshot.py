#!/usr/bin/env python3
"""Fetch public Apify Store metadata and write or check data/actor.json."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "actor.json"
ACTOR = "munich-open-data-scraper"
API_URL = f"https://api.apify.com/v2/acts/benthepythondev~{ACTOR}"
ACTOR_URL = f"https://apify.com/benthepythondev/{ACTOR}"


def _event_price(event: dict) -> float | None:
    if "eventPriceUsd" in event:
        return event.get("eventPriceUsd")
    tiers = event.get("eventTieredPricingUsd") or {}
    free = tiers.get("FREE") or {}
    return free.get("tieredEventPriceUsd")


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def fetch_actor(token: str = "") -> dict:
    headers = {
        "User-Agent": "munich-open-data-action/1.0",
        "X-IE-Probe": "1",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(API_URL, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)["data"]

    now = datetime.now(timezone.utc)
    active = None
    upcoming = None
    for info in data.get("pricingInfos") or []:
        started = info.get("startedAt")
        if not started or info.get("pricingModel") != "PAY_PER_EVENT":
            continue
        when = _parse_dt(started)
        if when <= now:
            if active is None or when > active[0]:
                active = (when, info)
        elif upcoming is None or when < upcoming[0]:
            upcoming = (when, info)

    def events(info: dict | None) -> list[dict]:
        if not info:
            return []
        out = []
        for name, event in ((info.get("pricingPerEvent") or {}).get("actorChargeEvents") or {}).items():
            tiers = event.get("eventTieredPricingUsd") or {}
            out.append(
                {
                    "event": name,
                    "price_usd": _event_price(event),
                    "gold_price_usd": (tiers.get("GOLD") or {}).get("tieredEventPriceUsd"),
                    "title": event.get("eventTitle"),
                    "is_one_time": bool(event.get("isOneTimeEvent")),
                }
            )
        return sorted(out, key=lambda row: row["event"])

    stats = data.get("stats") or {}
    return {
        "actor": f"benthepythondev/{ACTOR}",
        "actor_id": data.get("id"),
        "name": data.get("name"),
        "title": data.get("title"),
        "description": data.get("description"),
        "categories": data.get("categories") or [],
        "store_url": ACTOR_URL,
        "markdown_url": ACTOR_URL + ".md",
        "mcp_url": f"https://mcp.apify.com/?tools=benthepythondev/{ACTOR}",
        "pricing_events": events(active[1] if active else None),
        "upcoming_pricing": {
            "starts_at": upcoming[0].isoformat().replace("+00:00", "Z"),
            "events": events(upcoming[1]),
        }
        if upcoming
        else None,
        "stats": {
            "total_runs": stats.get("totalRuns"),
            "total_users": stats.get("totalUsers"),
            "monthly_users": stats.get("totalUsers30Days"),
            "public_runs_30d": stats.get("publicActorRunStats30Days"),
        },
        "generated_from": API_URL,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        token_path = pathlib.Path("/home/paseo/.secrets/apify-token.txt")
        if token_path.is_file():
            token = token_path.read_text(encoding="utf-8").strip()
    snapshot = fetch_actor(token)
    text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.is_file():
            print("missing data/actor.json")
            return 1
        current = json.loads(OUT.read_text(encoding="utf-8"))
        for key in (
            "actor",
            "actor_id",
            "name",
            "title",
            "description",
            "categories",
            "store_url",
            "markdown_url",
            "mcp_url",
            "pricing_events",
            "upcoming_pricing",
        ):
            if current.get(key) != snapshot[key]:
                print(f"drift in {key}: committed={current.get(key)!r} live={snapshot[key]!r}")
                return 1
        print(f"ok: {snapshot['title']} matches the committed snapshot ({snapshot['actor_id']})")
        return 0
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT}")
        return 0
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
