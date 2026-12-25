# Munich Open Data Scraper GitHub Action

This repository ships a composite GitHub Action named **Munich Open Data Scraper Action** that runs the [Munich Open Data Scraper](https://apify.com/benthepythondev/munich-open-data-scraper) Apify Actor inside a GitHub Actions workflow, filters returned Munich Open Data catalog datasets by tag or organization, checks expected dataset names for CI assertions, and writes JSON, CSV, a plain-text digest and step outputs.

On 25 December 2026 the runner completed a live Apify run `82lPDqwqxb7vyY4Uw` (dataset `hnq8FxcRmvxcmIylk`) with `{"query": "", "maxResults": 3}`. It returned 3 dataset rows (all tag `Abfall`, organization `referat-fuer-klima-und-umweltschutz`) in 4.4 seconds: `abfall_kompost_opendata`, `abfall_papier_opendata` and `abfall_gewerbemisch_opendata`. The Actor uses pay-per-event pricing at `$0.00005` per run start plus `$0.0025` per saved result (dataset row) on the Apify Free plan, so that 3-row request is capped at `$0.00755` in Actor events. The Action needs one Apify API token and no portal login, cookie, proxy or database. It is built for public-sector analysts, urban data teams, open-data engineers, sustainability and mobility researchers and CI maintainers who want Munich Open Data catalog lookups, filters and name assertions inside a workflow or on a schedule.

## What this Action returns

Each saved row is one Munich Open Data (CKAN) dataset record from the Apify Actor dataset, normalized into a flat object with a direct dataset URL on `opendata.muenchen.de`.

| Row field | Example from the live run on 25 December 2026 |
| --- | --- |
| `query` | empty string |
| `id` | `b23266ed-c048-41af-8255-5f01a673beaa` |
| `name` | `abfall_kompost_opendata` |
| `title` | `Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata)` |
| `organization_id` | `df580724-4199-4fcd-8c74-0b0c32a146aa` |
| `organization_name` | `referat-fuer-klima-und-umweltschutz` |
| `organization_title` | `Referat für Klima- und Umweltschutz der Landeshauptstadt München` |
| `tag` | `Abfall` |
| `tag_id` | `69ee6a14-33d3-4d00-84da-ae1952e97666` |
| `resource_name` | `Metadaten (XML)` |
| `resource_id` | `f4b3ad15-3b16-4e23-bbd4-154cf075a5b9` |
| `resource_url` | `https://geoportal.muenchen.de/csw?service=CSW&...&id=0e27105a-999a-47fd-a3cd-6faf48fdd6e9` |
| `dataset_url` | `https://opendata.muenchen.de/dataset/abfall_kompost_opendata` |
| `description` | Organization description text returned by the Actor |
| `type` | `dataset` |
| `source` | `Munich Open Data` |
| `scraped_at` | `2026-12-25T17:34:41.175944+00:00` |
| `collected_at` | `2026-12-25T17:34:37Z` |

A representative row from [`examples/real-run.json`](examples/real-run.json):

```json
{
  "query": "",
  "id": "b23266ed-c048-41af-8255-5f01a673beaa",
  "name": "abfall_kompost_opendata",
  "title": "Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata)",
  "organization_id": "df580724-4199-4fcd-8c74-0b0c32a146aa",
  "organization_name": "referat-fuer-klima-und-umweltschutz",
  "organization_title": "Referat für Klima- und Umweltschutz der Landeshauptstadt München",
  "tag": "Abfall",
  "tag_id": "69ee6a14-33d3-4d00-84da-ae1952e97666",
  "resource_name": "Metadaten (XML)",
  "resource_id": "f4b3ad15-3b16-4e23-bbd4-154cf075a5b9",
  "resource_url": "https://geoportal.muenchen.de/csw?service=CSW&request=GetRecordById&version=2.0.2&elementsetname=full&id=0e27105a-999a-47fd-a3cd-6faf48fdd6e9",
  "dataset_url": "https://opendata.muenchen.de/dataset/abfall_kompost_opendata",
  "description": "Das 2021 gegründete Referat für Klima- und Umweltschutz (RKU) übernimmt eine führende Rolle in allen Fragen des Klimaschutzes, der Klimaanpassung, des Umwelt- und Naturschutzes und der Nachhaltigkeit. https://muenchen.de/rku",
  "type": "dataset",
  "source": "Munich Open Data",
  "scraped_at": "2026-12-25T17:34:41.175944+00:00",
  "collected_at": "2026-12-25T17:34:37Z"
}
```

The Action writes a JSON array to `output_path`, a flat CSV to `csv_path`, a plain-text digest to `digest_path`, a Markdown table to the GitHub job step summary, and these step outputs:

| Output | Example from the live run | Meaning |
| --- | --- | --- |
| `count` | `3` | Dataset rows saved after cross-run dedupe |
| `matched` | `3` | Unique dataset rows returned by the Actor after tag and organization filters |
| `returned` | `3` | Raw rows returned by the Actor |
| `subject` | `Munich Open Data: 3 datasets` | One-line subject for Slack or email |
| `digest` | Multi-line digest | Plain-text digest with datasets, the Actor link and the license notice |
| `query` | empty | Query filter sent to the Actor |
| `names` | `abfall_kompost_opendata,abfall_papier_opendata,abfall_gewerbemisch_opendata` | Comma-separated CKAN dataset names saved |
| `ids` | 3 comma-separated UUIDs | Dataset ids saved |
| `tags` | `Abfall,Abfall,Abfall` | First tag names of the saved datasets |
| `expected_names` | empty when not configured, else `abfall_kompost_opendata` | Normalized `expect_names` input |
| `missing_names` | empty when all found, else `missing_dataset` | Expected dataset names not found in the Actor response |
| `expect_ok` | `true` | True when every expected dataset name is present, or none was configured |
| `gate_ok` | `true` | True when at least one dataset came back and every expected name is present |
| `gate_reason` | `no expected dataset names configured` | Short explanation of the expectation gate result |
| `output_path`, `csv_path`, `digest_path`, `state_path` | `munich-open-data.json` | Paths of written files |
| `attribution` | `Data source: https://apify.com/benthepythondev/munich-open-data-scraper` | Data source line with the live Actor URL |

## Quick start: add the Action to a workflow

Create a repository secret named `APIFY_TOKEN` with an Apify API token that can run Actors, then add `.github/workflows/munich-open-data.yml`:

```yaml
name: Check Munich Open Data catalog

on:
  workflow_dispatch:
  schedule:
    - cron: "0 6 * * 1"

jobs:
  munich-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Look up Munich Open Data datasets
        id: munich
        uses: benthepythondev00/munich-open-data-scraper-action@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          query: ""
          max_results: "3"
          tags: "Abfall"
          expect_names: "abfall_kompost_opendata"
          fail_on_missing: "true"
      - name: Print datasets
        run: |
          echo "Datasets: ${{ steps.munich.outputs.names }}"
          echo "Gate: ${{ steps.munich.outputs.gate_ok }} (${{ steps.munich.outputs.gate_reason }})"
          printf '%s\n' "${{ steps.munich.outputs.digest }}"
```

The repository includes a scheduled workflow with state caching and artifact upload at [`examples/workflow.yml`](examples/workflow.yml). Set `fail_on_missing: "true"` when a missing expected dataset name should fail the job. Leave it `false` and branch on the `expect_ok`, `missing_names` or `gate_ok` outputs when you want a custom action.

## Inputs

| Input | Default | Description |
| --- | --- | --- |
| `apify_token` | required | Apify API token. Store it as a repository secret; never commit it |
| `query` | empty | Optional case-insensitive filter applied by the Actor to returned dataset names, titles, notes and ids, up to 200 characters |
| `max_results` | `3` | Maximum dataset rows requested from the Actor, 1 to 1000. Each row is charged as one result |
| `tags` | empty | Optional comma-separated tag filter such as `Abfall` or `Digitaler Zwilling München`. Exact case-insensitive match on the first tag name |
| `organizations` | empty | Optional comma-separated organization filter such as `referat-fuer-klima-und-umweltschutz`. Matches the organization name or title |
| `expect_names` | empty | Optional comma-separated CKAN dataset names such as `abfall_kompost_opendata` that must appear in the returned rows |
| `fail_on_missing` | `false` | Exit 1 when any expected dataset name is missing. Requires `expect_names` |
| `only_new` | `false` | Skip datasets already recorded by id in `state_file` within `state_days` |
| `state_file` | `munich-open-data-state.json` | JSON state file for cross-run dataset dedupe. Empty skips state |
| `state_days` | `30` | Days a seen dataset id stays suppressed, 1 to 3650 |
| `output_path` | `munich-open-data.json` | JSON array output path |
| `csv_path` | `munich-open-data.csv` | Flat dataset CSV output path. Empty skips the file |
| `digest_path` | `munich-open-data-digest.txt` | Digest text output path. Empty skips the file |
| `fail_on_empty` | `false` | Exit 1 when no datasets are saved after dedupe |
| `timeout_seconds` | `120` | HTTP timeout per Actor run, 1 to 300 seconds |

## Quick start from the command line

The same runner is a standard-library Python 3.9+ CLI:

```bash
export APIFY_TOKEN="your-apify-token"
python3 scripts/run_munich_open_data.py \
  --query "" \
  --max-results 3 \
  --tags Abfall \
  --organizations referat-fuer-klima-und-umweltschutz \
  --expect-names abfall_kompost_opendata \
  --fail-on-missing \
  --output munich-open-data.json \
  --csv-output munich-open-data.csv \
  --digest-output munich-open-data-digest.txt
```

Use `--dry-run` to print the resolved Actor input, spend cap, filters, expected names and output paths without making a request. Add `--only-new` and `--state-file` to persist dataset dedupe across runs. Other flags mirror the Action inputs: `--fail-on-empty`, `--state-days`, `--timeout`, `--now-utc`, `--endpoint`, `--github-output`, `--github-summary` and `--probe`.

## Live run on 25 December 2026

Input from [`examples/input-real-run.json`](examples/input-real-run.json):

```json
{
  "query": "",
  "maxResults": 3
}
```

Live run `82lPDqwqxb7vyY4Uw` on dataset `hnq8FxcRmvxcmIylk` started at `2026-12-25T17:34:37.172Z` and finished at `2026-12-25T17:34:41.534Z` with status `SUCCEEDED`. It returned 3 rows:

| # | Dataset name | Title | Organization | Tag |
| --- | --- | --- | --- | --- |
| 1 | `abfall_kompost_opendata` | Anlagen zur Lagerung und Behandlung von Kompost, Biomüll und Erden (Opendata) | Referat für Klima- und Umweltschutz | `Abfall` |
| 2 | `abfall_papier_opendata` | Anlagen zur Lagerung und Behandlung von Altpapier (Opendata) | Referat für Klima- und Umweltschutz | `Abfall` |
| 3 | `abfall_gewerbemisch_opendata` | Anlagen zur Sortierung von Baustellen- und Gewerbemischabfällen (Opendata) | Referat für Klima- und Umweltschutz | `Abfall` |

The raw Actor rows are in [`examples/raw-run.json`](examples/raw-run.json), the normalized rows in [`examples/real-run.json`](examples/real-run.json), the flat CSV in [`examples/real-run.csv`](examples/real-run.csv) and the digest in [`examples/digest.txt`](examples/digest.txt). Dataset pages `https://opendata.muenchen.de/dataset/<name>` answered HTTP 200 for the first row on 25 December 2026.

## How it works

1. The runner validates every input before any paid call and computes the `maxTotalChargeUsd` cap from the live Actor price.
2. It calls Apify `POST /v2/acts/benthepythondev~munich-open-data-scraper/run-sync-get-dataset-items` with `{"query": "<text>", "maxResults": <n>}`.
3. The Actor reads the public CKAN API `https://opendata.muenchen.de/api/3/action/package_search` and writes one normalized dataset row per item with id, organization, first tag, first resource, title, description, type, source and scraped time.
4. The runner filters rows by `tags` and `organizations` when configured, normalizes each row, builds `dataset_url` as `https://opendata.muenchen.de/dataset/<name>`, and removes duplicate ids.
5. It checks `expect_names` against the filtered rows, applies optional `only_new` id dedupe with `state_file`, and evaluates `expect_ok`, `gate_ok` and `gate_reason`.
6. JSON, flat CSV, digest, GitHub outputs and the job step summary are written. `fail_on_missing` and `fail_on_empty` exit 1 when their conditions trigger.

## Expected dataset name gate: how CI assertions work

Set `expect_names` to a comma-separated list of CKAN dataset names to turn the Action into a CI assertion that a known Munich Open Data catalog entry still exists in the returned rows. The runner compares that list with dataset `name` values present in the filtered Actor response, before cross-run dedupe, and reports:

- `expect_ok`: `true` when every expected name is present, or when no name was configured.
- `missing_names`: comma-separated names that did not appear.
- `gate_ok` and `gate_reason`: combined gate result, also true only when at least one dataset came back.
- Exit code 1 when `fail_on_missing: "true"` and a name is missing.

For example, to fail a catalog monitor when a tracked dataset disappears:

```yaml
      - name: Assert Munich Open Data datasets
        id: munich
        uses: benthepythondev00/munich-open-data-scraper-action@v1.0.0
        with:
          apify_token: ${{ secrets.APIFY_TOKEN }}
          query: "abfall"
          expect_names: "abfall_kompost_opendata,abfall_papier_opendata"
          fail_on_missing: "true"
```

The check reads the response before dedupe, so a workflow that also sets `only_new: "true"` still verifies its expected names on every run instead of reporting them missing once they were seen.

## Tag and organization filters and cross-run dataset dedupe

- `tags` accepts comma-separated tag names such as `Abfall` or `Digitaler Zwilling München` and keeps rows whose first tag matches exactly, case-insensitive. The Actor returns only the first tag per dataset in `tag` (`tags_name`), so a dataset whose tag list contains the requested tag in second place is not matched.
- `organizations` accepts comma-separated organization names or titles such as `referat-fuer-klima-und-umweltschutz` or `Mobilitätsreferat der Landeshauptstadt München` and keeps rows whose `organization_name` or `organization_title` matches exactly, case-insensitive.
- `only_new: "true"` skips any dataset whose id already exists in `state_file` within `state_days`, and reports the skipped count in the digest.
- Persist `state_file` between runs with `actions/cache` or an artifact. The key is the dataset id, falling back to the normalized dataset name when no id is present.

## Cost and spend cap

The live Apify Actor snapshot on 25 December 2026 records these pay-per-event prices on the Free plan:

| Event | Free plan price | Charged |
| --- | --- | --- |
| `apify-actor-start` | `$0.00005` | Once per Actor run, with one event per GB of memory and a minimum of one event |
| `apify-default-dataset-item` | `$0.0025` | Per saved dataset row in the default dataset |

Higher Apify plans reduce both events, down to `$0.000035` per start and `$0.00175` per row on Diamond. The Store page lists the Actor from `$2.00` per 1,000 results, which is the Gold tier; the Free plan effective price is `$2.50` per 1,000 result rows.

The runner sets `maxTotalChargeUsd` to `0.00005 + max_results * 0.0025`, which is `$0.00755` for the default 3 rows and `$2.50005` at 1000 rows. The cap is a maximum, not a charge. Apify bills only events that occur. The live 3-row run on 25 December 2026 returned 3 rows, so it produced 3 result events plus the start event. Use `--dry-run` to read the resolved cap before spending.

## Comparison with other open-data tools and Actors

Measured from the Apify Store search API (search `munich` returned 16 results and search `munich open data` returned 30 results on 25 December 2026), GitHub repository search and Marketplace slug checks on 25 December 2026.

| Tool | Source | Access | Ships a GitHub Action for this Actor |
| --- | --- | --- | --- |
| [Munich Open Data Scraper](https://apify.com/benthepythondev/munich-open-data-scraper) (this Actor) | CKAN `package_search` on `opendata.muenchen.de` through Apify | Dataset rows with id, organization, first tag, first resource and description; Free plan `$0.00005` start plus `$0.0025` per row | Yes, this repository |
| `themineworks/socrata-open-data` | Socrata open data portals through Apify | Socrata datasets and SoQL filters, not Munich | No GitHub Action found |
| `parseforge/dnit-brazil-traffic-scraper` | DNIT Brazil traffic data | Brazil traffic rows, not Munich | No GitHub Action found |
| `benwebber/get-ckan-package` (GitHub) | Direct CKAN API | Downloads resources from any CKAN server; a plain script action, not a Munich catalog wrapper | No Apify Actor wrapper |
| `datopian/github-actions-for-ckan` (GitHub) | Direct CKAN API | Demo repository for CKAN harvesting workflows | No Apify Actor wrapper |

GitHub repository searches `munich open data action.yml` returned 0 results; Marketplace slugs `munich-open-data-scraper-action`, `munich-open-data-scraper`, `munich-open-data-action`, `munich-opendata-action` and `ckan-open-data-action` all answered HTTP 404. No GitHub Action wrapping this Actor was found.

The Action is a narrow wrapper around one Actor. It adds input validation, a computed spend cap, tag and organization filters, dataset URLs, dataset-name assertions, cross-run dedupe, step outputs and a digest with the license attribution. It does not download dataset resources, query Socrata portals or replace the compared tools.

## Limitations and what it does not do

- **One Actor request per run.** The Actor calls `package_search` with `rows = maxResults` and filters the returned page client-side by `query`. It does not paginate beyond `maxResults` (1 to 1000; the portal reported 338 datasets on 25 December 2026) and does not run CKAN `package_show` or fetch resource files.
- **First tag and first resource only.** The Actor maps `tags.0` and `resources.0` into flat fields. A dataset with several tags or resources exposes only the first of each; the Action's `tags` filter matches that first tag only.
- **Dataset URL built from name.** `dataset_url` is `https://opendata.muenchen.de/dataset/<name>` and was checked HTTP 200 for `abfall_kompost_opendata` on 25 December 2026. The portal could change its URL pattern later.
- **Data changes and licenses vary by dataset.** Most datasets use Datenlizenz Deutschland Namensnennung 2.0 (`dl-de/by-2-0`), and the portal's dataset list also showed `CC-BY-4.0` entries on 25 December 2026. Check each dataset page before redistribution. This Action is not legal advice.
- **Attribution required by the portal terms.** The portal terms ask for `Datenquelle: dl-de/by-2-0: Landeshauptstadt München – opendata.muenchen.de` for non-GeodatenService datasets and a GeodatenService form for its datasets. The digest, step summary, README and `llms.txt` carry the general form; GeodatenService datasets need the GeodatenService wording when you publish them. The Action uses no Munich city name as a logo or trademark and does not imply official endorsement.
- **Pricing and fields can drift.** Prices, stats and Actor metadata are snapshotted from 25 December 2026. `python3 scripts/generate_snapshot.py --check` compares live Actor metadata and Free plan prices with `data/actor.json` and fails when they drift.
- **Actor reliability is measured separately.** The public Apify API reported 29 succeeded runs out of 29 in the 30-day public run stats on 25 December 2026, 127 total runs and 1 monthly user at snapshot time. The runner retries HTTP 429 and 5xx responses twice with backoff, but a portal outage or an Actor failure still fails the job.
- **No browser, database or LLM key.** The runner uses only the Python standard library and calls the Apify HTTPS API.
- **Independent product.** This Action and the Actor are independent products and are not affiliated with or endorsed by the Landeshauptstadt München. The city name is used only to describe the data source.

## FAQ

### Do I need a Munich Open Data or CKAN account?

No. The only credential is an Apify API token stored in the `APIFY_TOKEN` repository secret. The Actor reads the public CKAN endpoint `https://opendata.muenchen.de/api/3/action/package_search` without login, cookie or proxy.

### How do I assert that a Munich dataset is still listed in CI?

Set `expect_names` to CKAN dataset names such as `abfall_kompost_opendata,abfall_papier_opendata` and set `fail_on_missing: "true"` to exit 1 when any name is missing. The outputs `expect_ok`, `missing_names` and `gate_reason` are available when you want to branch or post a notice instead. The assertion runs against the filtered Actor response before dedupe.

### How do I filter datasets by tag or organization?

Set `tags` to a comma-separated list of exact tag names such as `Abfall` or `Digitaler Zwilling München`, or `organizations` to organization names or titles such as `referat-fuer-klima-und-umweltschutz` or `Mobilitätsreferat der Landeshauptstadt München`. Matching is exact and case-insensitive against the Actor's first tag and organization fields.

### How do I stop duplicate datasets on a scheduled workflow?

Set `only_new: "true"` and persist `state_file` between runs with `actions/cache` or an artifact. A dataset whose id was seen within `state_days` days is skipped, and the digest reports how many datasets were skipped.

### How much does one Action run cost on Apify?

On the Free plan, one run costs `$0.00005` for the start event plus `$0.0025` per dataset row returned, with a cap set by the runner to `0.00005 + max_results * 0.0025`. Three rows cost `$0.00755` at most. Higher Apify plans reduce both event prices.

### Why did my run return fewer rows than max_results?

The Actor requests `rows = maxResults` from the portal and then applies the optional `query` filter client-side, so a query can reduce the rows below `maxResults`. If no rows match, the Actor raises an error and the runner exits non-zero with the message. The `returned` output shows the raw row count before tag and organization filters; `matched` shows the count after filters and before dedupe.

### What happens when the Actor returns no rows?

The Actor fails clearly when the portal returns no matching records, and the runner exits 1 with the error message. If a successful response has an empty dataset, the JSON file is `[]`, the CSV has only the header, and the digest says no datasets matched. Set `fail_on_empty: "true"` to fail the workflow in that case, or when `only_new` and dedupe remove every row.

### How do I read one saved dataset or its id from the step outputs?

Use `${{ steps.munich.outputs.names }}` for dataset names, `${{ steps.munich.outputs.ids }}` for UUIDs, `${{ steps.munich.outputs.tags }}` for first tags, and `${{ steps.munich.outputs.gate_ok }}` with `${{ steps.munich.outputs.gate_reason }}` for the expectation gate. Full rows are in `${{ steps.munich.outputs.output_path }}` and `${{ steps.munich.outputs.csv_path }}`.

### Is this Action affiliated with the Landeshauptstadt München?

No. This is an independent MIT-licensed GitHub Action wrapping an independent Apify Actor that reads a public CKAN endpoint of the Open Data Portal München. The city name describes the data source and is not a logo, trademark claim or endorsement.

### How do I run the tests locally?

Run `python3 -m unittest discover -s tests -v` from the repository root. The offline tests cover input validation, charge caps, filter parsing, normalization and filtering, response shapes, dataset dedupe state, expectation gates, digest and CSV formatting, HTTP mapping and retries against a local mock server, CLI dry runs, env mapping, a live mock run with outputs and step summary, only-new second run keeping the gate on the live row, tag and organization filters, fail-on-missing, fail-on-empty, missing token, Action metadata and runner parity, snapshot contract, live examples and prohibited-link and dash scan.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q scripts tests
python3 scripts/run_munich_open_data.py --dry-run --query abfall --max-results 3 --tags Abfall --expect-names abfall_kompost_opendata --fail-on-missing
python3 scripts/generate_snapshot.py --check
```

`scripts/generate_snapshot.py --check` uses the public Apify API and checks `data/actor.json` for price, title, description, category and Actor id drift.

## Data source and attribution

- Live Actor: https://apify.com/benthepythondev/munich-open-data-scraper
- Actor markdown twin: https://apify.com/benthepythondev/munich-open-data-scraper.md
- Actor API snapshot source: https://api.apify.com/v2/acts/benthepythondev~munich-open-data-scraper
- Open Data Portal München: https://opendata.muenchen.de/
- Portal terms of use (Nutzungsbedingungen): https://opendata.muenchen.de/pages/nutzungsbedingungen
- Datenlizenz Deutschland Namensnennung 2.0: https://www.govdata.de/dl-de/by-2-0
- CKAN 2.9 package_search API documentation: https://docs.ckan.org/en/2.9/api/index.html
- Apify Actor run-sync API: https://docs.apify.com/api/v2/act-run-sync-get-dataset-items-post
- Apify pay-per-event docs: https://docs.apify.com/actors/monetize/pay-per-event
- GitHub Action metadata syntax: https://docs.github.com/en/actions/reference/workflows-and-actions/metadata-syntax
- GitHub Marketplace action publishing: https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace

Data comes from the Open Data Portal München through the Apify Actor. Keep the `source`, `scraped_at`, `id`, `name` and `dataset_url` fields when you redistribute rows, and check each dataset's license.

Datenquelle: dl-de/by-2-0: Landeshauptstadt München – opendata.muenchen.de

## License

MIT. See [LICENSE](LICENSE).
