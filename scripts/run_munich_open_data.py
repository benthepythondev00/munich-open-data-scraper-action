#!/usr/bin/env python3
"""Run the Munich Open Data Scraper Actor and normalize Munich Open Data datasets.

Standard library only. Used by the composite GitHub Action and usable as a CLI.
Each Actor row is one Munich Open Data (CKAN) dataset record with id, name, title,
organization, first tag and first resource. The runner validates inputs before any
paid call, computes the Apify maxTotalChargeUsd cap, filters rows by tag or
organization, normalizes and dedupes the datasets, checks expected dataset names
for CI assertions, can skip datasets already seen across runs with a JSON state
file, and writes JSON, a flat CSV, a digest, GitHub step outputs and a summary.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ACTOR_URL = "https://apify.com/benthepythondev/munich-open-data-scraper"
DEFAULT_ENDPOINT = (
    "https://api.apify.com/v2/acts/"
    "benthepythondev~munich-open-data-scraper/run-sync-get-dataset-items"
)
SOURCE_NAME = "munich-open-data-scraper"
SOURCE = "Munich Open Data"
PORTAL_URL = "https://opendata.muenchen.de"
DATASET_URL_BASE = "https://opendata.muenchen.de/dataset/"
ATTRIBUTION = f"Data source: {ACTOR_URL}"
# Exact attribution requested by the portal terms for non-GeodatenService datasets.
LICENSE_NOTICE = "Datenquelle: dl-de/by-2-0: Landeshauptstadt München \u2013 opendata.muenchen.de"
LICENSE_URL = "https://www.govdata.de/dl-de/by-2-0"
LICENSE_NOTE = (
    "License: Datenlizenz Deutschland Namensnennung 2.0 (dl-de/by-2-0, "
    f"{LICENSE_URL}) unless a dataset is marked otherwise; "
    "check the dataset page before redistribution."
)
DEFAULT_QUERY = ""
DEFAULT_MAX_RESULTS = 3
DEFAULT_STATE_DAYS = 30
MAX_QUERY_LENGTH = 200
MAX_FILTER_LENGTH = 100
MAX_RESULTS_LIMIT = 1000
MAX_STATE_DAYS = 3650
RUN_START_USD = 0.00005
PRICE_PER_RESULT_USD = 0.0025
MAX_CHARGE_CAP_USD = 500.0
DIGEST_MAX_ROWS = 25
RETRY_STATUSES = {429, 500, 502, 503, 504}
RETRY_DELAYS = (1.0, 2.0)
NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
CSV_COLUMNS = [
    "query",
    "id",
    "name",
    "title",
    "organization_name",
    "organization_title",
    "tag",
    "resource_name",
    "resource_url",
    "dataset_url",
    "type",
    "source",
    "scraped_at",
    "collected_at",
]


def clean(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    lowered = raw.strip().lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise ValueError(f"{name} must be true or false, got {raw!r}")


def parse_int(value: object, label: str, lo: int, hi: int, default: int) -> int:
    if value is None or clean(value) == "":
        return default
    if isinstance(value, bool):
        raise ValueError(f"{label} must be an integer between {lo} and {hi}")
    text = clean(value)
    try:
        number = int(text)
    except ValueError as exc:
        raise ValueError(f"{label} must be an integer between {lo} and {hi}") from exc
    if not lo <= number <= hi:
        raise ValueError(f"{label} must be an integer between {lo} and {hi}")
    return number


def parse_bool(value: object, label: str, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or clean(value) == "":
        return default
    lowered = clean(value).lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise ValueError(f"{label} must be true or false")


def parse_query(value: object) -> str:
    text = clean(value)
    if len(text) > MAX_QUERY_LENGTH:
        raise ValueError(f"query must be at most {MAX_QUERY_LENGTH} characters")
    return text


def parse_filter_list(value: object, label: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        raw_items = [str(item) for item in value]
    else:
        raw_items = str(value or "").split(",")
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        token = clean(item)
        if not token:
            continue
        if len(token) > MAX_FILTER_LENGTH:
            raise ValueError(f"{label} entries must be at most {MAX_FILTER_LENGTH} characters")
        lowered = token.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        out.append(token)
    return out


def parse_dataset_names(value: object, label: str = "expect_names") -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        raw_items = [str(item) for item in value]
    else:
        raw_items = re.split(r"[\s,;]+", clean(value))
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        token = clean(item)
        if not token:
            continue
        if not NAME_PATTERN.match(token):
            raise ValueError(
                f"{label} must be comma-separated CKAN dataset names such as abfall_kompost_opendata"
            )
        lowered = token.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        out.append(token)
    return out


def max_total_charge_usd(max_results: int) -> str:
    effective = max(1, max_results)
    amount = RUN_START_USD + effective * PRICE_PER_RESULT_USD
    return f"{min(MAX_CHARGE_CAP_USD, amount):.5f}"


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("now_utc must be an ISO 8601 datetime") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def dataset_url_for(name: str) -> str:
    slug = clean(name)
    if not slug:
        return ""
    return DATASET_URL_BASE + urllib.parse.quote(slug, safe="._-")


def build_plan(
    *,
    query: object = DEFAULT_QUERY,
    max_results: object = DEFAULT_MAX_RESULTS,
    tags: object = "",
    organizations: object = "",
    expect_names: object = "",
    fail_on_missing: object = False,
    only_new: object = False,
    state_days: object = DEFAULT_STATE_DAYS,
    state_file: object = "munich-open-data-state.json",
    output: object = "munich-open-data.json",
    csv_output: object = "munich-open-data.csv",
    digest_output: object = "munich-open-data-digest.txt",
    fail_on_empty: object = False,
    endpoint: object = DEFAULT_ENDPOINT,
    now: datetime | None = None,
) -> dict:
    search = parse_query(query)
    limit = parse_int(max_results, "max_results", 1, MAX_RESULTS_LIMIT, DEFAULT_MAX_RESULTS)
    tag_list = parse_filter_list(tags, "tags")
    org_list = parse_filter_list(organizations, "organizations")
    expected = parse_dataset_names(expect_names)
    fail_missing = parse_bool(fail_on_missing, "fail_on_missing", False)
    if fail_missing and not expected:
        raise ValueError("fail_on_missing requires expect_names")
    only_new_value = parse_bool(only_new, "only_new", False)
    days = parse_int(state_days, "state_days", 1, MAX_STATE_DAYS, DEFAULT_STATE_DAYS)
    fail_empty = parse_bool(fail_on_empty, "fail_on_empty", False)
    cap = max_total_charge_usd(limit)
    moment = parse_now(now) if isinstance(now, str) else (now or datetime.now(timezone.utc))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc)
    return {
        "actor": f"benthepythondev/{SOURCE_NAME}",
        "actor_url": ACTOR_URL,
        "source": SOURCE_NAME,
        "endpoint": str(endpoint),
        "query": search,
        "max_results": limit,
        "requests": [
            {
                "actor_input": {"query": search, "maxResults": limit},
                "max_total_charge_usd": cap,
            }
        ],
        "max_total_charge_usd": cap,
        "filters": {
            "tags": tag_list,
            "organizations": org_list,
        },
        "expectation": {
            "names": expected,
            "fail_on_missing": fail_missing,
        },
        "dedupe": {
            "only_new": only_new_value,
            "state_file": str(state_file) if state_file else "",
            "state_days": days,
        },
        "outputs": {
            "output_path": str(output),
            "csv_path": str(csv_output) if csv_output else "",
            "digest_path": str(digest_output) if digest_output else "",
        },
        "fail_on_empty": fail_empty,
        "now_utc": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def normalize_row(
    row: object,
    *,
    query: str = "",
    tags: tuple[str, ...] | list[str] = (),
    organizations: tuple[str, ...] | list[str] = (),
    collected_at: str = "",
) -> dict | None:
    if not isinstance(row, dict):
        return None
    dataset_id = clean(row.get("id"))
    name = clean(row.get("name"))
    if not dataset_id and not name:
        return None
    tag = clean(row.get("tags_name"))
    if tags:
        allowed_tags = {clean(item).lower() for item in tags}
        if tag.lower() not in allowed_tags:
            return None
    organization_name = clean(row.get("organization_name"))
    organization_title = clean(row.get("organization_title"))
    if organizations:
        allowed_orgs = {clean(item).lower() for item in organizations}
        if organization_name.lower() not in allowed_orgs and organization_title.lower() not in allowed_orgs:
            return None
    return {
        "query": query,
        "id": dataset_id,
        "name": name,
        "title": clean(row.get("title")),
        "organization_id": clean(row.get("organization_id")),
        "organization_name": organization_name,
        "organization_title": organization_title,
        "tag": tag,
        "tag_id": clean(row.get("tags_id")),
        "resource_name": clean(row.get("resources_name")),
        "resource_id": clean(row.get("resources_id")),
        "resource_url": clean(row.get("resources_url")),
        "dataset_url": dataset_url_for(name),
        "description": clean(row.get("description")),
        "type": clean(row.get("type")),
        "source": clean(row.get("source")) or SOURCE,
        "scraped_at": clean(row.get("scraped_at")),
        "collected_at": collected_at,
    }


def extract_rows(response: object) -> list:
    rows: object = response
    if isinstance(response, dict):
        if isinstance(response.get("data"), list):
            rows = response["data"]
        elif isinstance(response.get("items"), list):
            rows = response["items"]
        elif isinstance(response.get("results"), list):
            rows = response["results"]
        else:
            rows = [response]
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        return []
    return rows


def row_key(record: dict) -> str:
    dataset_id = clean(record.get("id"))
    if dataset_id:
        return dataset_id
    return "name:" + clean(record.get("name")).lower()


def parse_records(
    response: object,
    *,
    query: str = "",
    tags: tuple[str, ...] | list[str] = (),
    organizations: tuple[str, ...] | list[str] = (),
    collected_at: str = "",
) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for row in extract_rows(response):
        if not isinstance(row, dict) or row.get("status") == "no_results":
            continue
        record = normalize_row(
            row,
            query=query,
            tags=tags,
            organizations=organizations,
            collected_at=collected_at,
        )
        if not record:
            continue
        key = row_key(record)
        if key in seen:
            continue
        seen.add(key)
        out.append(record)
    return out


def apply_seen(
    records: list[dict],
    seen: dict,
    *,
    only_new: bool = False,
    state_days: int = DEFAULT_STATE_DAYS,
    now_ms: int | None = None,
) -> tuple[dict, list[dict]]:
    stamp = int(now_ms if now_ms is not None else datetime.now(timezone.utc).timestamp() * 1000)
    window_ms = state_days * 86400000
    for key in list(seen.keys()):
        try:
            age = stamp - float(seen[key])
        except (TypeError, ValueError):
            del seen[key]
            continue
        if not math.isfinite(age) or age > window_ms:
            del seen[key]
    fresh: list[dict] = []
    for record in records:
        key = row_key(record)
        already_seen = key in seen
        if only_new and already_seen:
            continue
        if not already_seen:
            seen[key] = stamp
        fresh.append(record)
    return seen, fresh


def expectation_status(records: list[dict], expected: list[str]) -> dict:
    live_names = {clean(record.get("name")).lower() for record in records if clean(record.get("name"))}
    missing = [name for name in expected if name.lower() not in live_names]
    return {
        "expected": list(expected),
        "missing": missing,
        "found": len(expected) - len(missing),
        "ok": not missing,
    }


def gate_status(records: list[dict], expectation: dict) -> dict:
    if not records:
        return {
            "ok": False,
            "reason": "no dataset rows returned by the Actor",
        }
    missing = expectation.get("missing") or []
    if missing:
        shown = ", ".join(missing[:10])
        more = f" and {len(missing) - 10} more" if len(missing) > 10 else ""
        return {
            "ok": False,
            "reason": f"missing expected dataset name(s): {shown}{more}",
        }
    expected = expectation.get("expected") or []
    if expected:
        noun = "dataset name" if len(expected) == 1 else "dataset names"
        return {
            "ok": True,
            "reason": f"all {len(expected)} expected {noun} found",
        }
    return {
        "ok": True,
        "reason": "no expected dataset names configured",
    }


def format_subject(records: list[dict], query: str, *, only_new: bool = False) -> str:
    prefix = f"Munich Open Data {query}" if query else "Munich Open Data"
    count = len(records)
    noun = "dataset" if count == 1 else "datasets"
    fresh = "new " if only_new else ""
    return f"{prefix}: {count} {fresh}{noun}"


def _record_lines(record: dict) -> list[str]:
    name = record.get("name") or "unnamed dataset"
    tag = record.get("tag")
    header = f"{name} ({tag})" if tag else name
    lines = [header]
    title = record.get("title")
    if title:
        lines.append(f"   {title}")
    organization = record.get("organization_title") or record.get("organization_name")
    if organization:
        lines.append(f"   organization {organization}")
    resource = record.get("resource_name")
    resource_url = record.get("resource_url")
    if resource or resource_url:
        parts = []
        if resource:
            parts.append(f"resource {resource}")
        if resource_url:
            parts.append(resource_url)
        lines.append("   " + " | ".join(parts))
    if record.get("dataset_url"):
        lines.append(f"   dataset {record['dataset_url']}")
    if record.get("description"):
        lines.append(f"   description {record['description']}")
    return lines


def _expectation_line(expected: list[str], missing: list[str]) -> str:
    if not expected:
        return ""
    if missing:
        shown = ", ".join(missing[:10])
        more = f" and {len(missing) - 10} more" if len(missing) > 10 else ""
        return (
            f"Expected datasets: {len(expected) - len(missing)} of {len(expected)} found; "
            f"missing {shown}{more}"
        )
    noun = "dataset name" if len(expected) == 1 else "dataset names"
    return f"Expected datasets: all {len(expected)} {noun} found"


def format_digest_body(
    records: list[dict],
    query: str,
    *,
    total_matched: int | None = None,
    only_new: bool = False,
    expected: tuple[str, ...] | list[str] = (),
    missing: tuple[str, ...] | list[str] = (),
) -> str:
    header = (
        f"Munich Open Data datasets for {query}"
        if query
        else "Munich Open Data catalog datasets"
    )
    expect_line = _expectation_line(list(expected), list(missing))
    if not records:
        if only_new and total_matched:
            body = (
                f"No new datasets matched. "
                f"{total_matched} already-seen dataset(s) were skipped."
            )
        else:
            body = "No datasets matched."
        sections = [header, body]
        if expect_line:
            sections.append(expect_line)
        sections.extend([ATTRIBUTION, LICENSE_NOTICE, LICENSE_NOTE])
        return "\n\n".join(sections)
    blocks: list[str] = []
    for number, record in enumerate(records[:DIGEST_MAX_ROWS], start=1):
        lines = _record_lines(record)
        lines[0] = f"{number}. {lines[0]}"
        blocks.append("\n".join(lines))
    if len(records) > DIGEST_MAX_ROWS:
        blocks.append(
            f"... and {len(records) - DIGEST_MAX_ROWS} more datasets in the JSON and CSV files."
        )
    sections = [header, "\n\n".join(blocks)]
    if expect_line:
        sections.append(expect_line)
    if only_new and total_matched is not None and total_matched > len(records):
        skipped = total_matched - len(records)
        sections.append(f"{skipped} already-seen dataset(s) were skipped.")
    sections.extend([ATTRIBUTION, LICENSE_NOTICE, LICENSE_NOTE])
    return "\n\n".join(sections)


def format_digest(
    records: list[dict],
    query: str,
    *,
    total_matched: int | None = None,
    only_new: bool = False,
    expected: tuple[str, ...] | list[str] = (),
    missing: tuple[str, ...] | list[str] = (),
) -> tuple[str, str]:
    subject = format_subject(records, query, only_new=only_new)
    body = format_digest_body(
        records,
        query,
        total_matched=total_matched,
        only_new=only_new,
        expected=expected,
        missing=missing,
    )
    return subject, subject + "\n\n" + body


def _csv_value(value: object) -> object:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def write_csv(path: pathlib.Path, records: list[dict]) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow({column: _csv_value(record.get(column)) for column in CSV_COLUMNS})


def write_text_file(path: pathlib.Path, text: str) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_state_file(path: pathlib.Path, seen: dict) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps({"seen": seen}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def request_records(
    endpoint: str,
    payload: dict,
    max_charge_usd: str,
    token: str,
    *,
    probe: bool = False,
    timeout: int = 120,
    sleep=None,
) -> object:
    params = urllib.parse.urlencode(
        {
            "timeout": timeout,
            "format": "json",
            "clean": "true",
            "maxTotalChargeUsd": max_charge_usd,
        }
    )
    separator = "&" if "?" in endpoint else "?"
    url = f"{endpoint}{separator}{params}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "munich-open-data-action/1.0",
    }
    if probe:
        headers["X-IE-Probe"] = "1"
    data = json.dumps(payload).encode("utf-8")
    attempts = len(RETRY_DELAYS) + 1
    sleep_fn = sleep or time.sleep
    raw = ""
    for attempt in range(attempts):
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout + 30) as response:
                raw = response.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            if exc.code in RETRY_STATUSES and attempt < attempts - 1:
                sleep_fn(RETRY_DELAYS[attempt])
                continue
            if exc.code in (401, 403):
                raise RuntimeError(
                    f"Apify Actor request failed with HTTP {exc.code}: {detail}. "
                    "Check that apify_token is a valid Apify API token with permission to run Actors."
                ) from exc
            if exc.code == 402:
                raise RuntimeError(
                    f"Apify Actor request failed with HTTP 402: {detail}. "
                    "The Apify account has reached a usage limit."
                ) from exc
            if exc.code == 408:
                raise RuntimeError(f"Apify Actor run timed out with HTTP 408: {detail}") from exc
            raise RuntimeError(f"Apify Actor request failed with HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < attempts - 1:
                sleep_fn(RETRY_DELAYS[attempt])
                continue
            reason = getattr(exc, "reason", exc)
            raise RuntimeError(f"Apify Actor request failed: {reason}") from exc
    if not raw.strip():
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Apify Actor returned non-JSON output: {raw[:200]}") from exc


def write_github_output(path: str, outputs: dict[str, str]) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            if "\n" in value:
                handle.write(f"{key}<<MUNICH_EOF\n{value}\nMUNICH_EOF\n")
            else:
                handle.write(f"{key}={value}\n")


def write_step_summary(
    path: str,
    records: list[dict],
    plan: dict,
    expectation: dict,
    gate: dict,
    matched_rows: int,
) -> None:
    lines = [
        "## Munich Open Data catalog lookup",
        "",
        f"- Query: {plan['query'] or '(none)'}",
        f"- Actor rows returned: {matched_rows}",
        f"- Datasets saved: {len(records)}",
        f"- Tag filter: {', '.join(plan['filters']['tags']) or 'none'}",
        f"- Organization filter: {', '.join(plan['filters']['organizations']) or 'none'}",
        f"- Expected dataset names: {', '.join(plan['expectation']['names']) or 'none configured'}",
        f"- Expectation gate: {'pass' if gate['ok'] else 'fail'} ({gate['reason']})",
        "",
    ]
    if records:
        lines.append("| Dataset | Title | Organization | Tag |")
        lines.append("| --- | --- | --- | --- |")
        for record in records[:DIGEST_MAX_ROWS]:
            title = clean(record.get("title")).replace("|", "\\|")
            organization = clean(
                record.get("organization_title") or record.get("organization_name")
            ).replace("|", "\\|")
            lines.append(
                f"| {record.get('name')} | {title} | {organization} | {record.get('tag')} |"
            )
        if len(records) > DIGEST_MAX_ROWS:
            lines.append("")
            lines.append(
                f"Showing {DIGEST_MAX_ROWS} of {len(records)} datasets. "
                "Full rows are in the output files."
            )
    else:
        lines.append("No new datasets matched.")
    lines.extend(["", ATTRIBUTION, "", LICENSE_NOTICE, "", LICENSE_NOTE, ""])
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Munich Open Data Scraper Actor and normalize Munich Open Data datasets."
    )
    parser.add_argument("--token", default=os.environ.get("APIFY_TOKEN", ""))
    parser.add_argument("--query", default=os.environ.get("MUNICH_QUERY", DEFAULT_QUERY))
    parser.add_argument(
        "--max-results", default=os.environ.get("MUNICH_MAX_RESULTS", str(DEFAULT_MAX_RESULTS))
    )
    parser.add_argument("--tags", default=os.environ.get("MUNICH_TAGS", ""))
    parser.add_argument("--organizations", default=os.environ.get("MUNICH_ORGANIZATIONS", ""))
    parser.add_argument("--expect-names", default=os.environ.get("MUNICH_EXPECT_NAMES", ""))
    parser.add_argument("--fail-on-missing", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--only-new", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument(
        "--state-days", default=os.environ.get("MUNICH_STATE_DAYS", str(DEFAULT_STATE_DAYS))
    )
    parser.add_argument(
        "--state-file", default=os.environ.get("MUNICH_STATE_FILE", "munich-open-data-state.json")
    )
    parser.add_argument(
        "--output", default=os.environ.get("MUNICH_OUTPUT_PATH", "munich-open-data.json")
    )
    parser.add_argument(
        "--csv-output", default=os.environ.get("MUNICH_CSV_PATH", "munich-open-data.csv")
    )
    parser.add_argument(
        "--digest-output",
        default=os.environ.get("MUNICH_DIGEST_PATH", "munich-open-data-digest.txt"),
    )
    parser.add_argument("--fail-on-empty", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--github-output", default="")
    parser.add_argument("--github-summary", default="")
    parser.add_argument("--now-utc", default="", help="Optional ISO UTC reference time for tests and reports")
    parser.add_argument(
        "--endpoint", default=os.environ.get("MUNICH_ENDPOINT", DEFAULT_ENDPOINT)
    )
    parser.add_argument("--timeout", default=os.environ.get("MUNICH_TIMEOUT", "120"))
    parser.add_argument("--probe", action="store_true", help="Add the X-IE-Probe header for live QA checks")
    parser.add_argument("--dry-run", action="store_true", help="Print the resolved plan and exit without a request")
    args = parser.parse_args(argv)

    try:
        fail_on_missing = (
            args.fail_on_missing
            if args.fail_on_missing is not None
            else env_bool("MUNICH_FAIL_ON_MISSING", False)
        )
        only_new = args.only_new if args.only_new is not None else env_bool("MUNICH_ONLY_NEW", False)
        fail_on_empty = (
            args.fail_on_empty
            if args.fail_on_empty is not None
            else env_bool("MUNICH_FAIL_ON_EMPTY", False)
        )
        timeout = parse_int(args.timeout, "timeout_seconds", 1, 300, 120)
        now = parse_now(args.now_utc)
        plan = build_plan(
            query=args.query,
            max_results=args.max_results,
            tags=args.tags,
            organizations=args.organizations,
            expect_names=args.expect_names,
            fail_on_missing=fail_on_missing,
            only_new=only_new,
            state_days=args.state_days,
            state_file=args.state_file,
            output=args.output,
            csv_output=args.csv_output,
            digest_output=args.digest_output,
            fail_on_empty=fail_on_empty,
            endpoint=args.endpoint,
            now=now,
        )
    except ValueError as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return 0

    if not args.token:
        print("Set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2

    request = plan["requests"][0]
    try:
        response = request_records(
            plan["endpoint"],
            request["actor_input"],
            request["max_total_charge_usd"],
            args.token,
            probe=args.probe,
            timeout=timeout,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    returned_rows = len(extract_rows(response))
    records = parse_records(
        response,
        query=plan["query"],
        tags=plan["filters"]["tags"],
        organizations=plan["filters"]["organizations"],
        collected_at=plan["now_utc"],
    )
    expectation = expectation_status(records, plan["expectation"]["names"])
    state_path = pathlib.Path(args.state_file) if args.state_file else None
    seen: dict = {}
    if state_path and state_path.is_file():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("seen"), dict):
                seen = loaded["seen"]
        except (OSError, json.JSONDecodeError):
            seen = {}
    now_ms = int(now.timestamp() * 1000)
    seen, fresh = apply_seen(
        records,
        seen,
        only_new=plan["dedupe"]["only_new"],
        state_days=plan["dedupe"]["state_days"],
        now_ms=now_ms,
    )
    if state_path:
        write_state_file(state_path, seen)

    output_path = pathlib.Path(args.output)
    write_text_file(output_path, json.dumps(fresh, indent=2, ensure_ascii=False) + "\n")
    if args.csv_output:
        write_csv(pathlib.Path(args.csv_output), fresh)
    subject, digest = format_digest(
        fresh,
        plan["query"],
        total_matched=len(records),
        only_new=plan["dedupe"]["only_new"],
        expected=plan["expectation"]["names"],
        missing=expectation["missing"],
    )
    if args.digest_output:
        write_text_file(pathlib.Path(args.digest_output), digest + "\n")

    gate = gate_status(records, expectation)
    if args.github_output:
        outputs = {
            "count": str(len(fresh)),
            "matched": str(len(records)),
            "returned": str(returned_rows),
            "subject": subject,
            "digest": digest,
            "output_path": str(output_path),
            "csv_path": str(args.csv_output) if args.csv_output else "",
            "digest_path": str(args.digest_output) if args.digest_output else "",
            "state_path": str(state_path) if state_path else "",
            "query": plan["query"],
            "names": ",".join(record["name"] for record in fresh if record.get("name")),
            "ids": ",".join(record["id"] for record in fresh if record.get("id")),
            "tags": ",".join(record["tag"] for record in fresh if record.get("tag")),
            "expected_names": ",".join(plan["expectation"]["names"]),
            "missing_names": ",".join(expectation["missing"]),
            "expect_ok": "true" if expectation["ok"] else "false",
            "gate_ok": "true" if gate["ok"] else "false",
            "gate_reason": gate["reason"],
            "attribution": ATTRIBUTION,
        }
        write_github_output(args.github_output, outputs)
    if args.github_summary:
        write_step_summary(args.github_summary, fresh, plan, expectation, gate, len(records))

    print(digest)
    print(f"\nSaved {len(fresh)} dataset rows to {output_path}")
    if plan["expectation"]["fail_on_missing"] and expectation["missing"]:
        print(f"Dataset name expectation gate failed: {gate['reason']}.", file=sys.stderr)
        return 1
    if plan["fail_on_empty"] and not fresh:
        print("No datasets were saved and fail_on_empty is true.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
