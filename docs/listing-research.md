# Listing research: Munich Open Data Scraper GitHub Action

Date: 2026-12-25
Store: github_actions_marketplace
Actor: `benthepythondev/munich-open-data-scraper` (`xF7oBPgNZGUkw51tD`)
Offer URL: https://apify.com/benthepythondev/munich-open-data-scraper

## Search terms

- GitHub repository search `munich open data action.yml` on 2026-12-25 returned 0 results.
- GitHub repository search `ckan github action` returned 5 repositories: `KSP-CKAN/xKAN-meta_testing` (validates `.netkan` and `.ckan` files), `dathere/datapusher-plus_testing`, `datopian/github-actions-for-ckan` (demo repository for CKAN harvesting workflows), `KSP-CKAN/CKAN-ModInstaller` and `benwebber/get-ckan-package` (downloads resources from a CKAN server). None wraps an Apify Actor or the Munich portal or ships dataset-name assertions.
- GitHub Marketplace action pages `munich-open-data-scraper-action`, `munich-open-data-scraper`, `munich-open-data-action`, `munich-opendata-action` and `ckan-open-data-action` all answered HTTP 404 on 2026-12-25.
- Target repository `benthepythondev00/munich-open-data-scraper-action` answered HTTP 404 through `gh api`, and `gh api users/munich-open-data-scraper-action` answered HTTP 404 on 2026-12-25.
- Apify Store search `munich` returned 16 results and `munich open data` returned 30 results on 2026-12-25; the target Actor was the only Munich Open Data catalog scraper. Rival open-data Actors and CKAN actions are listed below.
- GitHub Marketplace Action category slugs read from the GitHub docs and Marketplace on 2026-12-25 include `api-management`, `continuous-integration`, `monitoring`, `publishing`, `ai-assisted` and `utilities`; the brief names API management, Monitoring, Publishing and AI Assisted categories. The best fit for this Action is `continuous-integration` primary with `monitoring` secondary.
- Source portal: `https://opendata.muenchen.de/` and `https://opendata.muenchen.de/api/3/action/package_search?rows=100` answered HTTP 200 on 2026-12-25; the portal reported 338 datasets, returned 100 in the first page, and listed licenses `dl-by-de/2.0` and `CC-BY-4.0`. Dataset page `https://opendata.muenchen.de/dataset/abfall_kompost_opendata` answered HTTP 200 and a random nonexistent dataset page answered HTTP 404.

## Rivals

Measured from the Apify Store search API and live Actor API on 2026-12-25. No compared Munich or CKAN Actor ships a GitHub Action for this Actor.

- [benthepythondev/munich-open-data-scraper](https://apify.com/benthepythondev/munich-open-data-scraper) (this Actor): `Munich Open Data Scraper`; 1 monthly user, 2 total users, 127 total runs at snapshot time (126 before this job's live example run), 0 ratings and 0 reviews; Free plan `$0.00005` per Actor start plus `$0.0025` per saved result row; returns dataset rows with id, organization, first tag, first resource, title, description, type, source and scraped time. Public 30-day run stats at snapshot time: 29 succeeded out of 29.
- [themineworks/socrata-open-data](https://apify.com/themineworks/socrata-open-data): `Socrata Open Data Scraper | SoQL Filters, No API Key`; 1 monthly user; Socrata portals, not Munich. No GitHub Action found.
- [parseforge/dnit-brazil-traffic-scraper](https://apify.com/parseforge/dnit-brazil-traffic-scraper): `DNIT Brazil Highway Traffic Scraper`; 52 monthly users; Brazil traffic data, not Munich. No GitHub Action found.
- [benwebber/get-ckan-package](https://github.com/benwebber/get-ckan-package): GitHub Action that downloads resources from a CKAN server. Generic script action, not an Apify Actor wrapper and has no catalog assertion or digest.
- [datopian/github-actions-for-ckan](https://github.com/datopian/github-actions-for-ckan): demo repository for testing CKAN harvesting workflows. Not a published Marketplace Action wrapper for Munich.
- [KSP-CKAN/xKAN-meta_testing](https://github.com/KSP-CKAN/xKAN-meta_testing): GitHub Action to validate `.netkan` and `.ckan` files for Kerbal Space Program mods. Different domain.
- Existing in-repository assets checked for reuse: `_marketing/ecosystem/rapidapi-llms-txt/repo/apis/munich-open-data-scraper.md` is an API reference file, `_marketing/ecosystem/apify-llms-txt/repo/actors.json` is an actor directory entry, `_marketing/ecosystem/apify-nlweb/repo/data/actors.json` is a catalog entry, and `_marketing/ecosystem/ops-pack-n8n-make-templates` references Munich only as an example city in unrelated templates. No GitHub Action, workflow wrapper or shared listing wrapped `munich-open-data-scraper`.

## Applied

- Action name: `Munich Open Data Scraper Action` (31 characters, unique slug `munich-open-data-scraper-action`).
- Repository: `benthepythondev00/munich-open-data-scraper-action` with release tag `v1.0.0` so workflows can use `uses: benthepythondev00/munich-open-data-scraper-action@v1.0.0`.
- Repository description: `Composite GitHub Action and Python CLI for the Munich Open Data Scraper Apify Actor: tag and organization filters, dataset name gate, JSON, CSV and digest.`
- Action description (105 characters): `Fetch Munich Open Data catalog datasets in CI, filter by tag or organization, and gate on expected names.`
- Branding: database icon, blue color.
- Headline: Composite GitHub Action and standard-library Python CLI that run the Munich Open Data Scraper Apify Actor, filter Munich Open Data catalog datasets by tag or organization, assert expected dataset names and write JSON, CSV, digest and step outputs.
- Why: open-data monitors and urban data pipelines need repeatable catalog lookups and a CI check that tracked datasets are still listed. The raw Actor takes `query` and `maxResults` and returns flat dataset rows. This Action adds input validation, a computed spend cap, exact tag and organization filters, constructed dataset URLs, dataset-name assertions, cross-run id dedupe, files, step outputs and a digest carrying the portal license attribution.

## Feature baseline

- Run the Actor from a workflow with one `apify_token` secret: baseline (raw Actor takes `query` and `maxResults`); ours: input validation for query length, numeric bounds, filter lengths and CKAN dataset names, tested by `test_build_plan_validation`.
- Exact tag filter on the Actor's first tag: differentiator; ours: `tags` input matched case-insensitively, tested by `test_normalize_row_fields_and_filtering` and `test_cli_tag_and_organization_filters`.
- Exact organization filter on name or title: differentiator; ours: `organizations` input matched case-insensitively, tested by `test_normalize_row_fields_and_filtering` and `test_cli_tag_and_organization_filters`.
- Direct portal dataset URL per row: differentiator; ours: `dataset_url` built as `https://opendata.muenchen.de/dataset/<name>` and checked HTTP 200 for the live first row; tested by `test_dataset_url_for`.
- Expected dataset name gate with `expect_names`, `fail_on_missing`, `expect_ok` and `missing_names`: differentiator; ours: checked against the filtered Actor response before dedupe, tested by `test_expectation_and_gate_status` and `test_cli_fail_on_missing_fail_on_empty_and_missing_token`.
- `only_new` cross-run dataset dedupe with a JSON state file: differentiator; ours: 30-day default state keyed by dataset id, tested by `test_apply_seen_only_new_and_prune` and `test_cli_only_new_second_run_keeps_expect_gate_on_live_row`.
- JSON, flat CSV, digest, GitHub step summary and 19 step outputs: differentiator; ours: yes, tested by `test_cli_live_against_mock_endpoint_and_outputs`.
- Computed `maxTotalChargeUsd` cap: differentiator in a workflow wrapper; ours: `0.00005 + max_results * 0.0025`, `$0.00755` for the default 3 rows, tested by `test_build_plan_defaults_and_charge_cap` and verified live on run `82lPDqwqxb7vyY4Uw`.
- Retry on HTTP 429 and 5xx: baseline (Actor retries upstream errors); ours: runner retries Apify responses twice with backoff and surfaces HTTP 400 no-matching-records clearly, tested by `test_request_records_retry_and_error_messages`.
- `fail_on_empty` CI gate: differentiator; ours: yes, tested by `test_cli_fail_on_missing_fail_on_empty_and_missing_token`.
- Resource download, pagination beyond `maxResults`, multiple tags or resources per dataset, CKAN `package_show`: baseline (the Actor wraps `package_search` with rows and first tag/resource only); ours: missing, stated in README limitations.

## AI search (GEO/AEO)

Skills opened on 2026-12-25 and applied:

- `/home/paseo/.claude/skills/seo-content/SKILL.md`: answer-first intro with who, how and why in the first 100 words; question-style H2/H3 headings; specific dated numbers instead of vague claims; no em dashes, en dashes (outside the exact German license attribution string required by the portal terms) or AI tell phrases in generated copy.
- `/home/paseo/.claude/skills/seo-geo/SKILL.md`: self-contained answer blocks, FAQ Q&A pairs and comparison tables; dated primary-source links; `llms.txt` included as a map for non-Google assistants with no claim that it affects Google rankings; no invented citations or reviews.
- `/home/paseo/.claude/skills/seo-schema/SKILL.md`: active schema types only in `docs/structured-data.json` (`Person`, `SoftwareApplication`, `Offer`, `WebPage`); no deprecated `HowTo`; no `FAQPage` rich-result claim; no fake `aggregateRating`.
- `/home/paseo/.claude/skills/seo-agentic/SKILL.md`: machine-readable `action.yml` and `llms.txt`, copy-paste workflow, exact `uses:` reference and explicit output names. The repository has no server-rendered HTML surface or WAF of its own, so the Lighthouse Agentic Browsing and WAF matrix checks do not apply to a GitHub README; that limit is stated instead of scored.

Questions the repository answers for buyers and assistants:

- "Is there a GitHub Action for Munich Open Data?": answered by the README H1, intro and Quick start, plus `action.yml`.
- "How do I assert that a Munich Open Data dataset is still listed in CI?": answered by README "Expected dataset name gate: how CI assertions work" and FAQ.
- "How do I filter Munich Open Data datasets by tag or organization?": answered by README "Tag and organization filters and cross-run dataset dedupe" and FAQ.
- "How much does the Munich Open Data Scraper cost on Apify?": answered by README "Cost and spend cap" with dated Free plan prices and the Store page line.
- "Does the Action need a Munich Open Data or CKAN account?": answered by README intro and FAQ.
- "How do I stop duplicate datasets across scheduled runs?": answered by README "How it works", the dedupe section and FAQ.
- "How do I read saved dataset names or ids from step outputs?": answered by README outputs table and FAQ.

## Source rights and limits

- Open Data Portal München `Nutzungsbedingungen` page checked on 2026-12-25 says datasets use Datenlizenz Deutschland Namensnennung 2.0 (`dl-de/by-2-0`, `https://www.govdata.de/dl-de/by-2-0`) unless marked otherwise, requires attribution as `Datenquelle: dl-de/by-2-0: Landeshauptstadt München – opendata.muenchen.de` for non-GeodatenService datasets (GeodatenService datasets have a separate GeodatenService attribution), forbids use of city logos, trademarks and official-looking publications, and forbids use of personal data and criminal, racist, discriminatory or similar applications. The Actor reads `package_search` without login or cookie; the README, digest, step summary and `llms.txt` carry the general attribution and state independence, and README says to check each dataset page and use the GeodatenService form for its datasets.
- The portal dataset list on 2026-12-25 included both `dl-de/by-2-0` and `CC-BY-4.0` licenses, so the README tells users to check the specific dataset page before redistribution.
- The Actor stores only catalog metadata (id, organization, first tag, first resource, title, description, type, source, scraped time) and does not copy resource payloads.

## Rank after live

(day 7 and day 30 reads are appended here by the engine)
