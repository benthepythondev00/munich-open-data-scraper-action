#!/usr/bin/env python3
"""Offline tests for the Munich Open Data Scraper GitHub Action and bundle."""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNNER_PATH = ROOT / "scripts" / "run_munich_open_data.py"
ACTION_URL = "https://apify.com/benthepythondev/munich-open-data-scraper"
REPO_URL = "https://github.com/benthepythondev00/munich-open-data-scraper-action"
PROHIBITED = (
    "github.io",
    "stripe.com",
    "gumroad.com",
    "rapidapi.com",
    "api.market",
    "mcpize.com",
    "paypal.com",
    "lemonsqueezy",
    "apify_api_",
)
FIXED_NOW = datetime(2026, 12, 25, 17, 40, 0, tzinfo=timezone.utc)
TMP_BASE = ROOT / ".test-tmp"
ROW_KOMPOST = {
    "id": "b23266ed-c048-41af-8255-5f01a673beaa",
    "organization_id": "df580724-4199-4fcd-8c74-0b0c32a146aa",
    "tags_id": "69ee6a14-33d3-4d00-84da-ae1952e97666",
    "resources_id": "f4b3ad15-3b16-4e23-bbd4-154cf075a5b9",
    "name": "abfall_kompost_opendata",
    "organization_name": "referat-fuer-klima-und-umweltschutz",
    "tags_name": "Abfall",
    "resources_name": "Metadaten (XML)",
    "title": "Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata)",
    "organization_title": "Referat für Klima- und Umweltschutz der Landeshauptstadt München",
    "url": None,
    "resources_url": "https://geoportal.muenchen.de/csw?service=CSW&request=GetRecordById&version=2.0.2&elementsetname=full&id=0e27105a-999a-47fd-a3cd-6faf48fdd6e9",
    "description": "Das 2021 gegründete Referat für Klima- und Umweltschutz (RKU) übernimmt eine führende Rolle.",
    "type": "dataset",
    "source": "Munich Open Data",
    "scraped_at": "2026-12-25T17:34:41.175944+00:00",
}
ROW_PAPIER = {
    "id": "0245916e-3ebd-4f63-a366-f0edf885e2ac",
    "organization_id": "df580724-4199-4fcd-8c74-0b0c32a146aa",
    "tags_id": "69ee6a14-33d3-4d00-84da-ae1952e97666",
    "resources_id": "143b939e-791f-4ee5-8f98-9a7314eb58dc",
    "name": "abfall_papier_opendata",
    "organization_name": "referat-fuer-klima-und-umweltschutz",
    "tags_name": "Abfall",
    "resources_name": "Metadaten (XML)",
    "title": "Anlagen zur Lagerung und Behandlung von Altpapier (Opendata)",
    "organization_title": "Referat für Klima- und Umweltschutz der Landeshauptstadt München",
    "url": None,
    "resources_url": "https://geoportal.muenchen.de/csw?service=CSW&request=GetRecordById&version=2.0.2&elementsetname=full&id=520c93ee-1626-42f8-b93f-759e2b757719",
    "description": "Das 2021 gegründete Referat für Klima- und Umweltschutz (RKU) übernimmt eine führende Rolle.",
    "type": "dataset",
    "source": "Munich Open Data",
    "scraped_at": "2026-12-25T17:34:41.176034+00:00",
}
ROW_MOBILITAET = {
    "id": "2ed1d9a2-6a1b-4e7f-9d21-0b7d58c1c001",
    "organization_id": "16f3f8e2-2c25-4dc1-9bb1-3f9a5b5b0001",
    "tags_id": "69ee6a14-33d3-4d00-84da-ae1952e90001",
    "resources_id": "aa10c6c0-4f9e-4f0e-9c1c-000000000001",
    "name": "raddauerzaehlstellen_opendata",
    "organization_name": "mobilitaetsreferat",
    "tags_name": "Radverkehr",
    "resources_name": "CSV",
    "title": "Raddauerzählstellen München",
    "organization_title": "Mobilitätsreferat der Landeshauptstadt München",
    "url": "https://opendata.muenchen.de/dataset/raddauerzaehlstellen_opendata",
    "resources_url": "https://opendata.muenchen.de/dataset/raddauerzaehlstellen_opendata/resource/aa10c6c0.csv",
    "description": "Daten der Münchner Raddauerzählstellen.",
    "type": "dataset",
    "source": "Munich Open Data",
    "scraped_at": "2026-12-25T17:34:41.176900+00:00",
}


def load_runner():
    spec = importlib.util.spec_from_file_location("run_munich_open_data", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def parse_action_yml(text: str) -> dict:
    data = {"inputs": {}, "outputs": {}, "env": {}, "run": []}
    section = ""
    current = ""
    in_run = False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if indent == 0:
            current = ""
            in_run = False
            if ":" not in stripped:
                continue
            key, value = stripped.split(":", 1)
            key = key.strip()
            section = key
            value = value.strip().strip('"').strip("'")
            if key in ("name", "description", "author"):
                data[key] = value
            continue
        if in_run:
            if indent >= 8:
                data["run"].append(stripped)
            continue
        if section == "inputs":
            if indent == 2 and stripped.endswith(":"):
                current = stripped[:-1].strip()
                data["inputs"][current] = {}
            elif current and ":" in stripped:
                key, value = stripped.split(":", 1)
                data["inputs"][current][key.strip()] = value.strip().strip('"').strip("'")
        elif section == "outputs":
            if indent == 2 and stripped.endswith(":"):
                current = stripped[:-1].strip()
                data["outputs"][current] = {}
            elif current and ":" in stripped:
                key, value = stripped.split(":", 1)
                data["outputs"][current][key.strip()] = value.strip().strip('"').strip("'")
        elif section == "branding" and ":" in stripped:
            key, value = stripped.split(":", 1)
            data[key.strip()] = value.strip().strip('"').strip("'")
        elif section == "runs":
            if stripped.startswith("using:"):
                data["using"] = stripped.split(":", 1)[1].strip().strip('"').strip("'")
            elif stripped == "env:":
                pass
            elif indent == 8 and ":" in stripped:
                key, value = stripped.split(":", 1)
                data["env"][key.strip()] = value.strip()
            elif stripped == "run: |":
                in_run = True
    return data


class MockApify:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length).decode("utf-8", "replace")
                outer.requests.append(
                    {
                        "path": self.path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "body": body,
                    }
                )
                if not outer.responses:
                    payload = []
                    status = 200
                else:
                    item = outer.responses.pop(0)
                    if isinstance(item, tuple):
                        status, payload = item
                    else:
                        status, payload = 200, item
                raw = payload if isinstance(payload, str) else json.dumps(payload)
                data = raw.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args, **kwargs):
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def endpoint(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}/run"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        return False


def make_tempdir():
    TMP_BASE.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=TMP_BASE)


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = load_runner()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP_BASE, ignore_errors=True)

    def test_build_plan_defaults_and_charge_cap(self):
        plan = self.runner.build_plan(now=FIXED_NOW)
        self.assertEqual(plan["actor"], "benthepythondev/munich-open-data-scraper")
        self.assertEqual(plan["query"], "")
        self.assertEqual(plan["max_results"], 3)
        self.assertEqual(
            plan["requests"][0]["actor_input"], {"query": "", "maxResults": 3}
        )
        self.assertEqual(plan["max_total_charge_usd"], "0.00755")
        self.assertEqual(plan["filters"], {"tags": [], "organizations": []})
        self.assertEqual(
            plan["expectation"], {"names": [], "fail_on_missing": False}
        )
        self.assertEqual(
            plan["dedupe"],
            {"only_new": False, "state_file": "munich-open-data-state.json", "state_days": 30},
        )
        self.assertEqual(
            plan["outputs"],
            {
                "output_path": "munich-open-data.json",
                "csv_path": "munich-open-data.csv",
                "digest_path": "munich-open-data-digest.txt",
            },
        )
        self.assertFalse(plan["fail_on_empty"])
        self.assertEqual(plan["now_utc"], "2026-12-25T17:40:00Z")

    def test_build_plan_options_and_charge_caps(self):
        plan = self.runner.build_plan(
            query="Abfall",
            max_results=25,
            tags="Abfall, Radverkehr, abfall",
            organizations="referat-fuer-klima-und-umweltschutz, Mobilitätsreferat",
            expect_names="abfall_kompost_opendata, raddauerzaehlstellen_opendata, abfall_kompost_opendata",
            fail_on_missing=True,
            only_new=True,
            state_days=7,
            now=FIXED_NOW,
        )
        self.assertEqual(plan["query"], "Abfall")
        self.assertEqual(plan["max_results"], 25)
        self.assertEqual(plan["max_total_charge_usd"], "0.06255")
        self.assertEqual(plan["filters"]["tags"], ["Abfall", "Radverkehr"])
        self.assertEqual(
            plan["filters"]["organizations"],
            ["referat-fuer-klima-und-umweltschutz", "Mobilitätsreferat"],
        )
        self.assertEqual(
            plan["expectation"],
            {
                "names": ["abfall_kompost_opendata", "raddauerzaehlstellen_opendata"],
                "fail_on_missing": True,
            },
        )
        self.assertTrue(plan["dedupe"]["only_new"])
        self.assertEqual(plan["dedupe"]["state_days"], 7)
        self.assertEqual(self.runner.build_plan(max_results=1)["max_total_charge_usd"], "0.00255")
        self.assertEqual(
            self.runner.build_plan(max_results=1000)["max_total_charge_usd"], "2.50005"
        )

    def test_build_plan_validation(self):
        invalid_cases = [
            {"max_results": 0},
            {"max_results": 1001},
            {"max_results": "abc"},
            {"query": "x" * 201},
            {"tags": "x" * 101},
            {"organizations": "x" * 101},
            {"expect_names": "bad name!"},
            {"expect_names": "-starts-with-dash"},
            {"fail_on_missing": True},
            {"only_new": "sometimes"},
            {"state_days": 0},
            {"state_days": 3651},
            {"now": "not-a-date"},
        ]
        for kwargs in invalid_cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    self.runner.build_plan(**kwargs)

    def test_dataset_url_for(self):
        self.assertEqual(
            self.runner.dataset_url_for("abfall_kompost_opendata"),
            "https://opendata.muenchen.de/dataset/abfall_kompost_opendata",
        )
        self.assertEqual(
            self.runner.dataset_url_for("dataset with space"),
            "https://opendata.muenchen.de/dataset/dataset%20with%20space",
        )
        self.assertEqual(self.runner.dataset_url_for(""), "")

    def test_normalize_row_fields_and_filtering(self):
        row = self.runner.normalize_row(
            ROW_KOMPOST, query="Abfall", collected_at="2026-12-25T17:34:37Z"
        )
        assert row is not None
        self.assertEqual(row["query"], "Abfall")
        self.assertEqual(row["id"], "b23266ed-c048-41af-8255-5f01a673beaa")
        self.assertEqual(row["name"], "abfall_kompost_opendata")
        self.assertEqual(
            row["title"],
            "Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata)",
        )
        self.assertEqual(row["organization_id"], "df580724-4199-4fcd-8c74-0b0c32a146aa")
        self.assertEqual(row["organization_name"], "referat-fuer-klima-und-umweltschutz")
        self.assertEqual(
            row["organization_title"],
            "Referat für Klima- und Umweltschutz der Landeshauptstadt München",
        )
        self.assertEqual(row["tag"], "Abfall")
        self.assertEqual(row["tag_id"], "69ee6a14-33d3-4d00-84da-ae1952e97666")
        self.assertEqual(row["resource_name"], "Metadaten (XML)")
        self.assertEqual(row["resource_id"], "f4b3ad15-3b16-4e23-bbd4-154cf075a5b9")
        self.assertIn("geoportal.muenchen.de", row["resource_url"])
        self.assertEqual(
            row["dataset_url"],
            "https://opendata.muenchen.de/dataset/abfall_kompost_opendata",
        )
        self.assertEqual(row["source"], "Munich Open Data")
        self.assertEqual(row["scraped_at"], "2026-12-25T17:34:41.175944+00:00")
        self.assertEqual(row["collected_at"], "2026-12-25T17:34:37Z")

        self.assertIsNone(self.runner.normalize_row(ROW_KOMPOST, tags=("Radverkehr",)))
        self.assertIsNotNone(self.runner.normalize_row(ROW_KOMPOST, tags=("abfall",)))
        self.assertIsNone(
            self.runner.normalize_row(ROW_KOMPOST, organizations=("mobilitaetsreferat",))
        )
        self.assertIsNotNone(
            self.runner.normalize_row(
                ROW_MOBILITAET, organizations=("Mobilitätsreferat der Landeshauptstadt München",)
            )
        )
        self.assertIsNotNone(
            self.runner.normalize_row(ROW_MOBILITAET, organizations=("MOBILITAETSREFERAT",))
        )

        fallback = {"name": "Only_Name_Dataset", "title": "Only name"}
        fallback_row = self.runner.normalize_row(fallback)
        assert fallback_row is not None
        self.assertEqual(fallback_row["id"], "")
        self.assertEqual(
            fallback_row["dataset_url"],
            "https://opendata.muenchen.de/dataset/Only_Name_Dataset",
        )
        self.assertEqual(fallback_row["source"], "Munich Open Data")
        self.assertIsNone(self.runner.normalize_row({"title": "No id or name"}))
        self.assertIsNone(self.runner.normalize_row("oops"))

    def test_parse_records_response_shapes_and_dedupe(self):
        rows = self.runner.parse_records(
            [ROW_KOMPOST, ROW_KOMPOST, ROW_PAPIER],
            query="Abfall",
            collected_at="2026-12-25T17:34:37Z",
        )
        self.assertEqual(
            [row["name"] for row in rows],
            ["abfall_kompost_opendata", "abfall_papier_opendata"],
        )
        duplicate_name = dict(ROW_MOBILITAET, id=ROW_KOMPOST["id"])
        self.assertEqual(
            len(self.runner.parse_records([ROW_KOMPOST, duplicate_name])),
            1,
        )
        self.assertEqual(len(self.runner.parse_records({"data": [ROW_KOMPOST]})), 1)
        self.assertEqual(len(self.runner.parse_records({"items": [ROW_KOMPOST]})), 1)
        self.assertEqual(len(self.runner.parse_records({"results": [ROW_KOMPOST]})), 1)
        self.assertEqual(len(self.runner.parse_records(ROW_KOMPOST)), 1)
        self.assertEqual(self.runner.parse_records([]), [])
        self.assertEqual(self.runner.parse_records([{"status": "no_results"}]), [])
        self.assertEqual(self.runner.parse_records("oops"), [])
        filtered = self.runner.parse_records(
            [ROW_KOMPOST, ROW_MOBILITAET], tags=("Radverkehr",)
        )
        self.assertEqual([row["name"] for row in filtered], ["raddauerzaehlstellen_opendata"])
        org_filtered = self.runner.parse_records(
            [ROW_KOMPOST, ROW_MOBILITAET], organizations=("mobilitaetsreferat",)
        )
        self.assertEqual(
            [row["name"] for row in org_filtered], ["raddauerzaehlstellen_opendata"]
        )
        self.assertEqual(
            self.runner.parse_records([ROW_KOMPOST], tags=("Radverkehr",)), []
        )

    def test_apply_seen_only_new_and_prune(self):
        records = self.runner.parse_records(
            [ROW_KOMPOST, ROW_MOBILITAET], query="", collected_at="2026-12-25T17:34:37Z"
        )
        now_ms = int(FIXED_NOW.timestamp() * 1000)
        seen = {"old-id": now_ms - 40 * 86400000, "bad": "value"}
        seen, fresh = self.runner.apply_seen(
            records, seen, only_new=True, state_days=30, now_ms=now_ms
        )
        self.assertEqual(len(fresh), 2)
        self.assertEqual(
            set(seen.keys()),
            {
                "b23266ed-c048-41af-8255-5f01a673beaa",
                "2ed1d9a2-6a1b-4e7f-9d21-0b7d58c1c001",
            },
        )
        seen, fresh = self.runner.apply_seen(
            records, seen, only_new=True, state_days=30, now_ms=now_ms + 1000
        )
        self.assertEqual(fresh, [])
        seen, fresh = self.runner.apply_seen(
            records, seen, only_new=False, state_days=30, now_ms=now_ms + 2000
        )
        self.assertEqual(len(fresh), 2)
        partial_seen = {"b23266ed-c048-41af-8255-5f01a673beaa": now_ms}
        _, partial = self.runner.apply_seen(
            records, partial_seen, only_new=True, state_days=30, now_ms=now_ms
        )
        self.assertEqual(
            [row["name"] for row in partial], ["raddauerzaehlstellen_opendata"]
        )
        _, none_left = self.runner.apply_seen(
            records, dict(partial_seen, **{"2ed1d9a2-6a1b-4e7f-9d21-0b7d58c1c001": now_ms}),
            only_new=True, state_days=30, now_ms=now_ms,
        )
        self.assertEqual(none_left, [])

    def test_expectation_and_gate_status(self):
        records = self.runner.parse_records([ROW_KOMPOST, ROW_PAPIER])
        missing = self.runner.expectation_status(
            records, ["abfall_kompost_opendata", "missing_dataset"]
        )
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["missing"], ["missing_dataset"])
        self.assertEqual(missing["found"], 1)
        found = self.runner.expectation_status(
            records, ["Abfall_Kompost_Opendata", "abfall_papier_opendata"]
        )
        self.assertTrue(found["ok"])
        self.assertEqual(found["missing"], [])
        empty = self.runner.expectation_status(records, [])
        self.assertTrue(empty["ok"])
        self.assertEqual(empty["found"], 0)

        no_rows = self.runner.gate_status([], found)
        self.assertFalse(no_rows["ok"])
        self.assertIn("no dataset rows", no_rows["reason"])
        failed = self.runner.gate_status(records, missing)
        self.assertFalse(failed["ok"])
        self.assertEqual(
            failed["reason"], "missing expected dataset name(s): missing_dataset"
        )
        many = self.runner.expectation_status(
            records, [f"missing_{index}" for index in range(12)]
        )
        self.assertIn("and 2 more", self.runner.gate_status(records, many)["reason"])
        passed = self.runner.gate_status(records, found)
        self.assertTrue(passed["ok"])
        self.assertEqual(passed["reason"], "all 2 expected dataset names found")
        unconfigured = self.runner.gate_status(records, empty)
        self.assertTrue(unconfigured["ok"])
        self.assertEqual(unconfigured["reason"], "no expected dataset names configured")

    def test_format_digest_subject_body_and_cap(self):
        kompost = self.runner.normalize_row(
            ROW_KOMPOST, query="", collected_at="2026-12-25T17:34:37Z"
        )
        mob = self.runner.normalize_row(
            ROW_MOBILITAET, query="", collected_at="2026-12-25T17:34:37Z"
        )
        subject, digest = self.runner.format_digest([kompost, mob], "")
        self.assertEqual(subject, "Munich Open Data: 2 datasets")
        self.assertIn("1. abfall_kompost_opendata (Abfall)", digest)
        self.assertIn(
            "Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata)",
            digest,
        )
        self.assertIn(
            "organization Referat für Klima- und Umweltschutz der Landeshauptstadt München",
            digest,
        )
        self.assertIn("resource Metadaten (XML)", digest)
        self.assertIn(
            "dataset https://opendata.muenchen.de/dataset/abfall_kompost_opendata", digest
        )
        self.assertIn("2. raddauerzaehlstellen_opendata (Radverkehr)", digest)
        self.assertIn(ACTION_URL, digest)
        self.assertIn(self.runner.LICENSE_NOTICE, digest)
        self.assertIn(self.runner.LICENSE_URL, digest)

        _, with_missing = self.runner.format_digest(
            [kompost],
            "",
            expected=["abfall_kompost_opendata", "missing_dataset"],
            missing=["missing_dataset"],
        )
        self.assertIn(
            "Expected datasets: 1 of 2 found; missing missing_dataset", with_missing
        )
        _, with_found = self.runner.format_digest(
            [kompost], "", expected=["abfall_kompost_opendata"], missing=[]
        )
        self.assertIn("Expected datasets: all 1 dataset name found", with_found)

        queri = self.runner.normalize_row(
            ROW_KOMPOST, query="Abfall", collected_at="2026-12-25T17:34:37Z"
        )
        query_subject, _ = self.runner.format_digest([queri], "Abfall")
        self.assertEqual(query_subject, "Munich Open Data Abfall: 1 dataset")
        new_subject, _ = self.runner.format_digest([queri], "Abfall", only_new=True)
        self.assertEqual(new_subject, "Munich Open Data Abfall: 1 new dataset")

        empty_subject, empty_digest = self.runner.format_digest(
            [], "", only_new=True, total_matched=2
        )
        self.assertEqual(empty_subject, "Munich Open Data: 0 new datasets")
        self.assertIn(
            "No new datasets matched. 2 already-seen dataset(s) were skipped.",
            empty_digest,
        )
        plain_subject, plain_digest = self.runner.format_digest([], "")
        self.assertEqual(plain_subject, "Munich Open Data: 0 datasets")
        self.assertIn("No datasets matched.", plain_digest)

        many_rows = [
            {
                "query": "",
                "id": f"id-{index}",
                "name": f"dataset_{index}",
                "title": f"Dataset {index}",
                "organization_id": "org",
                "organization_name": "org",
                "organization_title": "Org Title",
                "tag": "Abfall",
                "tag_id": "tag",
                "resource_name": "CSV",
                "resource_id": "res",
                "resource_url": "https://example.test/resource.csv",
                "dataset_url": f"https://opendata.muenchen.de/dataset/dataset_{index}",
                "description": "",
                "type": "dataset",
                "source": "Munich Open Data",
                "scraped_at": "",
                "collected_at": "",
            }
            for index in range(30)
        ]
        subject_many, capped = self.runner.format_digest(
            many_rows, "", only_new=True, total_matched=200
        )
        self.assertEqual(subject_many, "Munich Open Data: 30 new datasets")
        self.assertEqual(capped.count("   dataset https://opendata.muenchen.de/dataset/"), 25)
        self.assertIn(
            "... and 5 more datasets in the JSON and CSV files.", capped
        )
        self.assertIn("170 already-seen dataset(s) were skipped.", capped)

    def test_csv_writing_columns_and_escaping(self):
        rows = self.runner.parse_records(
            [dict(ROW_KOMPOST, title='Kompost, "Biomüll"'), ROW_MOBILITAET],
            query="",
            collected_at="2026-12-25T17:34:37Z",
        )
        with make_tempdir() as tmp:
            path = pathlib.Path(tmp) / "datasets.csv"
            self.runner.write_csv(path, rows)
            with path.open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(reader.fieldnames, self.runner.CSV_COLUMNS)
                written = list(reader)
            self.assertEqual(len(written), 2)
            self.assertEqual(written[0]["name"], "abfall_kompost_opendata")
            self.assertEqual(written[0]["title"], 'Kompost, "Biomüll"')
            self.assertEqual(written[0]["organization_name"], "referat-fuer-klima-und-umweltschutz")
            self.assertEqual(written[0]["tag"], "Abfall")
            self.assertEqual(written[0]["resource_name"], "Metadaten (XML)")
            self.assertEqual(
                written[0]["dataset_url"],
                "https://opendata.muenchen.de/dataset/abfall_kompost_opendata",
            )
            self.assertEqual(written[0]["source"], "Munich Open Data")
            self.assertEqual(written[0]["collected_at"], "2026-12-25T17:34:37Z")
            self.assertEqual(written[1]["tag"], "Radverkehr")
            self.assertEqual(
                written[1]["organization_title"],
                "Mobilitätsreferat der Landeshauptstadt München",
            )

    def test_request_records_mapping_and_auth_header(self):
        with MockApify([[ROW_KOMPOST]]) as mock:
            response = self.runner.request_records(
                mock.endpoint,
                {"query": "", "maxResults": 3},
                "0.00755",
                "secret-token",
                probe=True,
            )
        self.assertEqual(len(response), 1)
        request = mock.requests[0]
        url = urlparse(request["path"])
        params = parse_qs(url.query)
        self.assertEqual(params["timeout"], ["120"])
        self.assertEqual(params["format"], ["json"])
        self.assertEqual(params["clean"], ["true"])
        self.assertEqual(params["maxTotalChargeUsd"], ["0.00755"])
        self.assertEqual(request["headers"]["authorization"], "Bearer secret-token")
        self.assertEqual(request["headers"]["x-ie-probe"], "1")
        self.assertEqual(json.loads(request["body"]), {"query": "", "maxResults": 3})

    def test_request_records_retry_and_error_messages(self):
        with MockApify([(500, "boom"), (429, "slow"), [ROW_KOMPOST]]) as mock:
            response = self.runner.request_records(
                mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token",
                sleep=lambda _: None,
            )
        self.assertEqual(response[0]["name"], "abfall_kompost_opendata")
        self.assertEqual(len(mock.requests), 3)

        with MockApify([(401, "bad token")]) as mock:
            with self.assertRaises(RuntimeError) as ctx:
                self.runner.request_records(
                    mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token",
                    sleep=lambda _: None,
                )
        self.assertIn("valid Apify API token", str(ctx.exception))

        with MockApify([(402, "limit")]) as mock:
            with self.assertRaises(RuntimeError) as ctx:
                self.runner.request_records(
                    mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token",
                    sleep=lambda _: None,
                )
        self.assertIn("usage limit", str(ctx.exception))

        with MockApify([(408, "timeout")]) as mock:
            with self.assertRaises(RuntimeError) as ctx:
                self.runner.request_records(
                    mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token",
                    sleep=lambda _: None,
                )
        self.assertIn("timed out", str(ctx.exception))

        with MockApify([(400, "no matching records")]) as mock:
            with self.assertRaises(RuntimeError) as ctx:
                self.runner.request_records(
                    mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token"
                )
        self.assertIn("HTTP 400", str(ctx.exception))
        self.assertIn("no matching records", str(ctx.exception))

        with MockApify(["<html>not json</html>"]) as mock:
            with self.assertRaises(RuntimeError) as ctx:
                self.runner.request_records(
                    mock.endpoint, {"query": "", "maxResults": 3}, "0.00755", "token"
                )
        self.assertIn("non-JSON", str(ctx.exception))


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = load_runner()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP_BASE, ignore_errors=True)

    def run_cli(self, args, env_extra=None):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.setdefault("IE_DISABLE_FUNNEL_FORWARD", "1")
        env.setdefault("IE_FUNNEL_STEP_URL", "http://127.0.0.1:9/qa-isolated")
        env.setdefault("IE_PUBLIC_CAPTURE_URL", "http://127.0.0.1:9/qa-isolated")
        for key in list(env):
            if key.startswith("MUNICH_") or key == "APIFY_TOKEN":
                env.pop(key)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(RUNNER_PATH), *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            env=env,
            timeout=60,
        )

    def test_cli_dry_run_no_network(self):
        proc = self.run_cli([
            "--dry-run", "--query", "Abfall", "--max-results", "2",
            "--tags", "Abfall", "--organizations", "referat-fuer-klima-und-umweltschutz",
            "--expect-names", "abfall_kompost_opendata", "--fail-on-missing",
            "--no-only-new", "--now-utc", "2026-12-25T17:40:00Z",
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        plan = json.loads(proc.stdout)
        self.assertEqual(plan["requests"][0]["actor_input"], {"query": "Abfall", "maxResults": 2})
        self.assertEqual(plan["max_total_charge_usd"], "0.00505")
        self.assertEqual(plan["filters"]["tags"], ["Abfall"])
        self.assertEqual(
            plan["filters"]["organizations"], ["referat-fuer-klima-und-umweltschutz"]
        )
        self.assertEqual(
            plan["expectation"],
            {"names": ["abfall_kompost_opendata"], "fail_on_missing": True},
        )
        self.assertFalse(plan["dedupe"]["only_new"])
        self.assertEqual(plan["now_utc"], "2026-12-25T17:40:00Z")

    def test_cli_env_mapping(self):
        proc = self.run_cli(
            ["--dry-run", "--now-utc", "2026-12-25T17:40:00Z"],
            env_extra={
                "MUNICH_QUERY": "Abfall",
                "MUNICH_MAX_RESULTS": "2",
                "MUNICH_TAGS": "Abfall",
                "MUNICH_ORGANIZATIONS": "referat-fuer-klima-und-umweltschutz",
                "MUNICH_EXPECT_NAMES": "abfall_kompost_opendata",
                "MUNICH_FAIL_ON_MISSING": "true",
                "MUNICH_ONLY_NEW": "true",
                "MUNICH_STATE_DAYS": "7",
                "MUNICH_STATE_FILE": "custom-state.json",
                "MUNICH_OUTPUT_PATH": "custom.json",
                "MUNICH_CSV_PATH": "custom.csv",
                "MUNICH_DIGEST_PATH": "custom.txt",
                "MUNICH_FAIL_ON_EMPTY": "true",
            },
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        plan = json.loads(proc.stdout)
        self.assertEqual(plan["query"], "Abfall")
        self.assertEqual(plan["requests"][0]["actor_input"], {"query": "Abfall", "maxResults": 2})
        self.assertEqual(plan["filters"]["tags"], ["Abfall"])
        self.assertEqual(
            plan["expectation"],
            {"names": ["abfall_kompost_opendata"], "fail_on_missing": True},
        )
        self.assertEqual(
            plan["dedupe"], {"only_new": True, "state_file": "custom-state.json", "state_days": 7}
        )
        self.assertEqual(
            plan["outputs"],
            {"output_path": "custom.json", "csv_path": "custom.csv", "digest_path": "custom.txt"},
        )
        self.assertTrue(plan["fail_on_empty"])

    def test_cli_live_against_mock_endpoint_and_outputs(self):
        with MockApify([[ROW_KOMPOST, ROW_PAPIER, ROW_MOBILITAET]]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                gh_output = tmp_path / "github-output.txt"
                summary = tmp_path / "summary.md"
                state = tmp_path / "state.json"
                proc = self.run_cli([
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--max-results", "3",
                    "--expect-names", "abfall_kompost_opendata,raddauerzaehlstellen_opendata",
                    "--no-fail-on-missing",
                    "--no-only-new",
                    "--state-file", str(state),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", str(tmp_path / "datasets.csv"),
                    "--digest-output", str(tmp_path / "digest.txt"),
                    "--github-output", str(gh_output),
                    "--github-summary", str(summary),
                    "--now-utc", "2026-12-25T17:40:00Z",
                ])
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = json.loads((tmp_path / "datasets.json").read_text(encoding="utf-8"))
                self.assertEqual(
                    [row["name"] for row in rows],
                    [
                        "abfall_kompost_opendata",
                        "abfall_papier_opendata",
                        "raddauerzaehlstellen_opendata",
                    ],
                )
                self.assertTrue((tmp_path / "datasets.csv").is_file())
                with (tmp_path / "datasets.csv").open(encoding="utf-8") as handle:
                    csv_rows = list(csv.DictReader(handle))
                self.assertEqual(len(csv_rows), 3)
                self.assertIn("Munich Open Data: 3 datasets", proc.stdout)
                self.assertTrue((tmp_path / "digest.txt").is_file())
                state_data = json.loads(state.read_text(encoding="utf-8"))
                self.assertEqual(
                    set(state_data["seen"].keys()),
                    {
                        "b23266ed-c048-41af-8255-5f01a673beaa",
                        "0245916e-3ebd-4f63-a366-f0edf885e2ac",
                        "2ed1d9a2-6a1b-4e7f-9d21-0b7d58c1c001",
                    },
                )
                output_text = gh_output.read_text(encoding="utf-8")
                self.assertIn("count=3", output_text)
                self.assertIn("matched=3", output_text)
                self.assertIn("returned=3", output_text)
                self.assertIn("subject=Munich Open Data: 3 datasets", output_text)
                self.assertIn("digest<<MUNICH_EOF", output_text)
                self.assertIn("query=\n", output_text)
                self.assertIn(
                    "names=abfall_kompost_opendata,abfall_papier_opendata,raddauerzaehlstellen_opendata",
                    output_text,
                )
                self.assertIn(
                    "ids=b23266ed-c048-41af-8255-5f01a673beaa,0245916e-3ebd-4f63-a366-f0edf885e2ac,2ed1d9a2-6a1b-4e7f-9d21-0b7d58c1c001",
                    output_text,
                )
                self.assertIn("tags=Abfall,Abfall,Radverkehr", output_text)
                self.assertIn(
                    "expected_names=abfall_kompost_opendata,raddauerzaehlstellen_opendata",
                    output_text,
                )
                self.assertIn("missing_names=\n", output_text)
                self.assertIn("expect_ok=true", output_text)
                self.assertIn("gate_ok=true", output_text)
                self.assertIn("gate_reason=all 2 expected dataset names found", output_text)
                self.assertIn(ACTION_URL, output_text)
                summary_text = summary.read_text(encoding="utf-8")
                self.assertIn("## Munich Open Data catalog lookup", summary_text)
                self.assertIn("Query: (none)", summary_text)
                self.assertIn("Actor rows returned: 3", summary_text)
                self.assertIn("Datasets saved: 3", summary_text)
                self.assertIn("Expectation gate: pass", summary_text)
                self.assertIn("| abfall_kompost_opendata |", summary_text)
                self.assertIn(ACTION_URL, summary_text)
                self.assertIn(self.runner.LICENSE_NOTICE, summary_text)
                self.assertEqual(len(mock.requests), 1)

    def test_cli_only_new_second_run_keeps_expect_gate_on_live_row(self):
        with MockApify([[ROW_KOMPOST], [ROW_KOMPOST]]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                common = [
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--expect-names", "abfall_kompost_opendata",
                    "--no-fail-on-missing",
                    "--only-new",
                    "--state-file", str(tmp_path / "state.json"),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", "",
                    "--digest-output", str(tmp_path / "digest.txt"),
                    "--github-output", str(tmp_path / "out.txt"),
                    "--now-utc", "2026-12-25T17:40:00Z",
                ]
                first = self.run_cli(common)
                self.assertEqual(first.returncode, 0, first.stderr)
                self.assertIn("Munich Open Data: 1 new dataset", first.stdout)
                second = self.run_cli(common)
                self.assertEqual(second.returncode, 0, second.stderr)
                self.assertIn("Munich Open Data: 0 new datasets", second.stdout)
                self.assertIn("1 already-seen dataset(s) were skipped.", second.stdout)
                rows = json.loads((tmp_path / "datasets.json").read_text(encoding="utf-8"))
                self.assertEqual(rows, [])
                outputs = (tmp_path / "out.txt").read_text(encoding="utf-8")
                self.assertIn("count=0", outputs)
                self.assertIn("matched=1", outputs)
                self.assertIn("expect_ok=true", outputs)
                self.assertIn("gate_ok=true", outputs)
                self.assertIn("names=\n", outputs)
                self.assertIn("ids=\n", outputs)

    def test_cli_tag_and_organization_filters(self):
        with MockApify([[ROW_KOMPOST, ROW_PAPIER, ROW_MOBILITAET]]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                proc = self.run_cli([
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--tags", "Radverkehr",
                    "--no-only-new",
                    "--state-file", str(tmp_path / "state.json"),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", "",
                    "--digest-output", str(tmp_path / "digest.txt"),
                    "--github-output", str(tmp_path / "out.txt"),
                ])
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = json.loads((tmp_path / "datasets.json").read_text(encoding="utf-8"))
                self.assertEqual(
                    [row["name"] for row in rows], ["raddauerzaehlstellen_opendata"]
                )
                outputs = (tmp_path / "out.txt").read_text(encoding="utf-8")
                self.assertIn("count=1", outputs)
                self.assertIn("matched=1", outputs)
                self.assertIn("returned=3", outputs)
                self.assertIn("tags=Radverkehr", outputs)
        with MockApify([[ROW_KOMPOST, ROW_MOBILITAET]]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                proc = self.run_cli([
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--organizations", "referat-fuer-klima-und-umweltschutz",
                    "--no-only-new",
                    "--state-file", str(tmp_path / "state.json"),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", "",
                    "--digest-output", str(tmp_path / "digest.txt"),
                ])
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = json.loads((tmp_path / "datasets.json").read_text(encoding="utf-8"))
                self.assertEqual([row["name"] for row in rows], ["abfall_kompost_opendata"])

    def test_cli_fail_on_missing_fail_on_empty_and_missing_token(self):
        with MockApify([[ROW_KOMPOST], [ROW_KOMPOST]]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                base = [
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--state-file", str(tmp_path / "state.json"),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", "",
                    "--digest-output", str(tmp_path / "digest.txt"),
                    "--github-output", str(tmp_path / "out.txt"),
                    "--no-only-new",
                ]
                failed = self.run_cli([
                    *base, "--expect-names", "missing_dataset", "--fail-on-missing"
                ])
                self.assertEqual(failed.returncode, 1)
                self.assertIn("Dataset name expectation gate failed", failed.stderr)
                self.assertIn(
                    "missing expected dataset name(s): missing_dataset", failed.stderr
                )
                rows = json.loads((tmp_path / "datasets.json").read_text(encoding="utf-8"))
                self.assertEqual(len(rows), 1)
                outputs = (tmp_path / "out.txt").read_text(encoding="utf-8")
                self.assertIn("expect_ok=false", outputs)
                self.assertIn("gate_ok=false", outputs)
                self.assertIn("missing_names=missing_dataset", outputs)
        with MockApify([[], []]) as mock:
            with make_tempdir() as tmp:
                tmp_path = pathlib.Path(tmp)
                base = [
                    "--token", "test-token",
                    "--endpoint", mock.endpoint,
                    "--state-file", str(tmp_path / "state.json"),
                    "--output", str(tmp_path / "datasets.json"),
                    "--csv-output", "",
                    "--digest-output", str(tmp_path / "digest.txt"),
                ]
                ok = self.run_cli([*base, "--no-only-new"])
                self.assertEqual(ok.returncode, 0, ok.stderr)
                self.assertIn("No datasets matched.", ok.stdout)
                empty_failed = self.run_cli([*base, "--no-only-new", "--fail-on-empty"])
                self.assertEqual(empty_failed.returncode, 1)
                self.assertIn("fail_on_empty", empty_failed.stderr)
        missing = self.run_cli(["--dry-run"])
        self.assertEqual(missing.returncode, 0)
        live_missing = self.run_cli([
            "--no-only-new", "--output", "/dev/null",
            "--csv-output", "", "--digest-output", "", "--state-file", "",
        ])
        self.assertEqual(live_missing.returncode, 2)
        self.assertIn("APIFY_TOKEN", live_missing.stderr)
        invalid = self.run_cli(["--dry-run", "--max-results", "0"])
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("Invalid input", invalid.stderr)
        invalid_gate = self.run_cli(["--dry-run", "--fail-on-missing"])
        self.assertEqual(invalid_gate.returncode, 2)
        self.assertIn("fail_on_missing requires expect_names", invalid_gate.stderr)
        invalid_names = self.run_cli(["--dry-run", "--expect-names", "bad name!"])
        self.assertEqual(invalid_names.returncode, 2)
        self.assertIn(
            "expect_names must be comma-separated CKAN dataset names", invalid_names.stderr
        )
        invalid_timeout = self.run_cli(["--dry-run", "--timeout", "0"])
        self.assertEqual(invalid_timeout.returncode, 2)
        self.assertIn("timeout_seconds", invalid_timeout.stderr)


class BundleContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.action_text = (ROOT / "action.yml").read_text(encoding="utf-8")
        cls.action = parse_action_yml(cls.action_text)
        cls.runner = load_runner()
        cls.runner_text = RUNNER_PATH.read_text(encoding="utf-8")

    def test_action_metadata_matches_runner(self):
        self.assertEqual(self.action["name"], "Munich Open Data Scraper Action")
        self.assertLessEqual(len(self.action["description"]), 125)
        self.assertEqual(self.action["author"], "benthepythondev")
        self.assertEqual(self.action["icon"], "database")
        self.assertEqual(self.action["color"], "blue")
        self.assertEqual(self.action["using"], "composite")
        self.assertIn("${{ github.action_path }}", self.action_text)
        expected_inputs = {
            "apify_token", "query", "max_results", "tags", "organizations",
            "expect_names", "fail_on_missing", "only_new", "state_file",
            "state_days", "output_path", "csv_path", "digest_path", "fail_on_empty",
            "timeout_seconds",
        }
        self.assertEqual(set(self.action["inputs"]), expected_inputs)
        self.assertEqual(self.action["inputs"]["apify_token"]["required"], "true")
        expected_env = {
            "APIFY_TOKEN", "MUNICH_QUERY", "MUNICH_MAX_RESULTS", "MUNICH_TAGS",
            "MUNICH_ORGANIZATIONS", "MUNICH_EXPECT_NAMES", "MUNICH_FAIL_ON_MISSING",
            "MUNICH_ONLY_NEW", "MUNICH_STATE_DAYS", "MUNICH_STATE_FILE",
            "MUNICH_OUTPUT_PATH", "MUNICH_CSV_PATH", "MUNICH_DIGEST_PATH",
            "MUNICH_FAIL_ON_EMPTY", "MUNICH_TIMEOUT",
        }
        self.assertEqual(set(self.action["env"]), expected_env)
        for key in expected_env:
            if key != "APIFY_TOKEN":
                self.assertIn(key, self.runner_text, f"runner missing env {key}")
        expected_outputs = {
            "count", "matched", "returned", "subject", "digest", "output_path",
            "csv_path", "digest_path", "state_path", "query", "names", "ids", "tags",
            "expected_names", "missing_names", "expect_ok", "gate_ok", "gate_reason",
            "attribution",
        }
        self.assertEqual(set(self.action["outputs"]), expected_outputs)
        for output in expected_outputs:
            self.assertIn("steps.run.outputs." + output, self.action["outputs"][output]["value"])
            self.assertIn(f'"{output}"', self.runner_text)
        run_command = " ".join(self.action["run"])
        self.assertIn("run_munich_open_data.py", run_command)
        self.assertIn("--github-output", run_command)
        self.assertIn("--github-summary", run_command)
        self.assertIn("GITHUB_OUTPUT", run_command)
        self.assertIn("GITHUB_STEP_SUMMARY", run_command)

    def test_snapshot_contract(self):
        snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"], "benthepythondev/munich-open-data-scraper")
        self.assertEqual(snapshot["actor_id"], "xF7oBPgNZGUkw51tD")
        self.assertEqual(snapshot["store_url"], ACTION_URL)
        self.assertEqual(snapshot["title"], "Munich Open Data Scraper")
        self.assertEqual(snapshot["categories"], ["BUSINESS", "AUTOMATION", "OTHER"])
        prices = {event["event"]: event["price_usd"] for event in snapshot["pricing_events"]}
        self.assertEqual(
            prices, {"apify-actor-start": 0.00005, "apify-default-dataset-item": 0.0025}
        )
        gold = {event["event"]: event["gold_price_usd"] for event in snapshot["pricing_events"]}
        self.assertEqual(
            gold, {"apify-actor-start": 0.00004, "apify-default-dataset-item": 0.002}
        )
        self.assertIsNone(snapshot["upcoming_pricing"])
        self.assertIn("total_users", snapshot["stats"])
        self.assertIn("monthly_users", snapshot["stats"])

    def test_real_run_examples(self):
        raw = json.loads((ROOT / "examples" / "raw-run.json").read_text(encoding="utf-8"))
        real = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        actor_input = json.loads((ROOT / "examples" / "input-real-run.json").read_text(encoding="utf-8"))
        self.assertEqual(actor_input, {"query": "", "maxResults": 3})
        self.assertEqual(
            [row["name"] for row in raw],
            [
                "abfall_kompost_opendata",
                "abfall_papier_opendata",
                "abfall_gewerbemisch_opendata",
            ],
        )
        self.assertEqual(
            [row["id"] for row in raw],
            [
                "b23266ed-c048-41af-8255-5f01a673beaa",
                "0245916e-3ebd-4f63-a366-f0edf885e2ac",
                "dc83372b-850f-4d8c-baa7-be97132f112c",
            ],
        )
        self.assertEqual([row["tags_name"] for row in raw], ["Abfall", "Abfall", "Abfall"])
        self.assertEqual([row["name"] for row in real], [row["name"] for row in raw])
        self.assertTrue(all(row["collected_at"] == "2026-12-25T17:34:37Z" for row in real))
        for raw_row, real_row in zip(raw, real):
            expected = self.runner.normalize_row(
                raw_row,
                query="",
                collected_at=real_row["collected_at"],
            )
            self.assertEqual(real_row, expected)
        with (ROOT / "examples" / "real-run.csv").open(encoding="utf-8") as handle:
            csv_rows = list(csv.DictReader(handle))
        self.assertEqual(len(csv_rows), 3)
        self.assertEqual(csv_rows[0]["name"], "abfall_kompost_opendata")
        self.assertEqual(csv_rows[0]["tag"], "Abfall")
        self.assertEqual(csv_rows[0]["collected_at"], "2026-12-25T17:34:37Z")
        self.assertEqual(
            csv_rows[0]["dataset_url"],
            "https://opendata.muenchen.de/dataset/abfall_kompost_opendata",
        )
        digest = (ROOT / "examples" / "digest.txt").read_text(encoding="utf-8")
        self.assertTrue(digest.startswith("Munich Open Data: 3 datasets"))
        self.assertIn("1. abfall_kompost_opendata (Abfall)", digest)
        self.assertIn("2. abfall_papier_opendata (Abfall)", digest)
        self.assertIn("3. abfall_gewerbemisch_opendata (Abfall)", digest)
        self.assertIn(ACTION_URL, digest)
        self.assertIn(self.runner.LICENSE_NOTICE, digest)
        self.assertIn(self.runner.LICENSE_URL, digest)
        workflow = (ROOT / "examples" / "workflow.yml").read_text(encoding="utf-8")
        self.assertIn("benthepythondev00/munich-open-data-scraper-action@v1.0.0", workflow)
        self.assertIn("secrets.APIFY_TOKEN", workflow)
        self.assertIn("actions/upload-artifact", workflow)
        self.assertIn("actions/cache", workflow)

    def test_docs_links_and_no_prohibited_text(self):
        canonical = self.runner.LICENSE_NOTICE
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if ".git" in path.parts or "__pycache__" in path.parts or "tests" in path.parts:
                continue
            if ".test-tmp" in path.parts or ".test-run" in path.parts:
                continue
            if path.suffix == ".pyc":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            lowered = text.lower()
            for bad in PROHIBITED:
                self.assertNotIn(bad, lowered, f"prohibited text {bad!r} in {path.relative_to(ROOT)}")
            # Only the exact German license attribution string may carry an en dash.
            scrubbed = text.replace(canonical, "")
            self.assertNotIn("\u2014", scrubbed, f"em dash in {path.relative_to(ROOT)}")
            self.assertNotIn("\u2013", scrubbed, f"en dash in {path.relative_to(ROOT)}")

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(ACTION_URL, readme)
        self.assertIn("benthepythondev00/munich-open-data-scraper-action@v1.0.0", readme)
        self.assertIn("2026-12-25", readme)
        self.assertIn("82lPDqwqxb7vyY4Uw", readme)
        self.assertIn("$0.0025", readme)
        self.assertIn("$0.00755", readme)
        self.assertIn("FAQ", readme)
        self.assertIn("apify_token", readme)
        self.assertIn("MIT", readme)
        self.assertIn("## Expected dataset name gate", readme)
        self.assertIn("Landeshauptstadt München", readme)
        self.assertIn("not affiliated with or endorsed by the Landeshauptstadt München", readme)
        self.assertIn("dl-de/by-2-0", readme)
        self.assertNotIn("AI-generated", readme)

        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertTrue(llms.startswith("# "))
        self.assertIn("> ", llms)
        self.assertIn(ACTION_URL, llms)
        self.assertIn("82lPDqwqxb7vyY4Uw", llms)
        self.assertIn("benthepythondev00/munich-open-data-scraper-action@v1.0.0", llms)
        self.assertIn("$0.00755", llms)

        schema = json.loads((ROOT / "docs" / "structured-data.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertIn("@graph", schema)
        types = {node.get("@type") for node in schema["@graph"]}
        self.assertIn("SoftwareApplication", types)
        self.assertIn("Offer", types)
        self.assertIn("WebPage", types)
        for node in schema["@graph"]:
            if node.get("@type") == "SoftwareApplication":
                self.assertEqual(node["url"], REPO_URL)
                self.assertEqual(node["sameAs"], [ACTION_URL])
            self.assertNotIn("aggregateRating", node)

        research = (ROOT / "docs" / "listing-research.md").read_text(encoding="utf-8")
        self.assertIn("# Listing research:", research)
        self.assertIn("## Feature baseline", research)
        self.assertIn("## AI search", research)
        self.assertIn("munich-open-data-scraper-action", research)
        self.assertIn("404", research)
        self.assertIn("dl-de/by-2-0", research)
        launch = (ROOT / "docs" / "launch-plan.md").read_text(encoding="utf-8")
        self.assertIn("# Launch week:", launch)
        self.assertIn("## Measure", launch)


if __name__ == "__main__":
    unittest.main(verbosity=2)
