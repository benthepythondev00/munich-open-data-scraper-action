# Launch week: Munich Open Data Scraper GitHub Action

Date: 2026-12-25
Store: github_actions_marketplace

## Day 1

- Engine job publishes `benthepythondev00/munich-open-data-scraper-action`, pushes the verified bundle, sets description, homepage and topics, creates the `v1.0.0` release, reads back the raw README, `action.yml`, runner, snapshot, examples and docs, verifies the public repository page links to https://apify.com/benthepythondev/munich-open-data-scraper, and records the route through the job callback.
- GitHub Marketplace listing: the repository and release are public immediately, but the Marketplace publish checkbox requires the repository owner to accept the GitHub Marketplace Developer Agreement and click `Publish this Action to the GitHub Marketplace` while publishing the release with 2FA. The engine opens one owner step with the exact release edit page `https://github.com/benthepythondev00/munich-open-data-scraper-action/releases/edit/v1.0.0` and that button.
- After the owner completes that click, the engine checks `https://github.com/marketplace/actions/munich-open-data-scraper-action` for HTTP 200 and reads back the Marketplace page link to the Apify Actor offer.

## Day 2 to 3

- Engine reads GitHub repository traffic (views, clones), stars, forks and release downloads for `munich-open-data-scraper-action`.
- Draft for Ben only: one factual reply in a GitHub issue or discussion where someone asks how to monitor Munich Open Data or assert CKAN dataset presence in CI, disclosing authorship and linking the repository. No unsolicited posts and no community node submission.
- Engine checks the Apify Actor run baseline from 2026-12-25: 127 total runs, 2 total users, 1 monthly user, 0 ratings and 0 reviews. Watch for new runs after the Action goes live.

## Day 4 to 7

- Engine compares Apify Actor total runs, monthly users and users with the 2026-12-25 baseline to check for referral runs from the repository.
- Engine reruns `python3 scripts/generate_snapshot.py --check`; if the Actor price or field set changes, refresh `data/actor.json` and the README Cost and output tables.
- Engine answers any GitHub issue with setup problems and fixes the runner or workflow example if a real failure is reported.
- Engine re-checks the portal terms page and a sample dataset page for license or attribution changes.

## Measure

- First use: GitHub repository views at least 30 by day 7, clones and release downloads at least 10 by day 7, at least 1 new Apify run for `munich-open-data-scraper` attributable to the Action by day 7.
- Marketplace discovery: listing page indexed with the primary category `continuous-integration` and secondary category `monitoring`; install clicks or workflow references counted from the Marketplace page.
- Paid conversion: baseline is 1 monthly user and 2 total users on 2026-12-25; target at least 1 paid Apify run or paying user attributable to the Action by day 30. A default 3-row request is capped at `$0.00755` in Actor events, so attribution from even one paid run is visible in the run history.
- Support quality: 0 unresolved workflow or CLI setup failures reported by day 7.
