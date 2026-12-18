# Rumble Pit HQ — operator's guide

Everything needed to run the RumblePit league website, its data syncs and the
weekly newsletters, written so a new person with their own Claude account can
pick it up. Start here.

**The site:** https://rumblepit-ffl.github.io — served by GitHub Pages from the
`main` branch of this repo (GitHub org `rumblepit-ffl`). Every push to `main`
goes live to the whole league in a minute or two.

## What's in this folder

| Doc | Read it when |
|---|---|
| [handoff.md](handoff.md) | You're taking over: accounts, access and setup, step by step |
| [site-build-notes.md](site-build-notes.md) | You're changing the site: structure, data arrays, design rules, images |
| [contract-rules.md](contract-rules.md) | Anything about contracts, tags, keepers or draft budgets |
| [data-sync.md](data-sync.md) | How rosters, standings and scores get from ESPN to the site, the season calendar and the offseason plan |
| [espn-api.md](espn-api.md) | You need data from ESPN (box scores, rosters, transactions) |
| [rumble-report/instructions.md](rumble-report/instructions.md) | Writing and publishing the weekly Rumble Report |
| [rumble-report/](rumble-report/) | Newsletter tools: the edition template, lineup math, and the old PDF build template |
| [../tools/converter/](../tools/converter/) | Legacy: turned the 2026 Weeks 1–14 PDF editions into web pages |
| [../sync/README.md](../sync/README.md) | The runbook the scheduled sync follows on every run |

## The short version

- **The site is static.** All data lives in JavaScript arrays inside
  `index.html`; nothing is fetched live. Updating the site means editing those
  arrays (by hand or by script) and pushing.
- **Rosters, contracts, draft budgets, standings, playoffs and the score ticker
  update automatically** during the season: a Claude scheduled task runs
  `sync/sync.py` four times a day and pushes the result (see data-sync.md).
- **News is written each week:** the Rumble Report and Monday Night Sweat are
  written directly as web pages in `rr/` from the edition template (see
  rumble-report/instructions.md). No PDFs since Dec 18 2026.
- **History** (champions, records, owner stats) is updated by hand once a
  season, after the Rumble Bowl.

## House rules

- The repo is **public**. Never commit email addresses, phone numbers, full
  names beyond what the site already shows, Google file IDs, passwords or
  tokens. The Trade Log export (`sync/trade_log.csv`) contains emails and is
  git-ignored for that reason.
- Check every change at phone width (390px and 360px). Most of the league
  reads on phones.
- Big redesigns go on a branch first and get the site owner's OK before
  merging to `main`.
- When a data source or rule changes, update the doc here in the same change,
  so the next person isn't working from stale notes.
