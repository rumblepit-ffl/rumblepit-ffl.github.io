# Data sync: ESPN → site

How rosters, contracts, draft budgets, standings, playoffs and the score ticker
get onto the site, and how that changes through the year. The step-by-step
runbook for each run is [../sync/README.md](../sync/README.md).

## How it works in season

- A **Claude scheduled task** runs four times a day (5:37am, 11:37am, 5:37pm,
  11:37pm Central). The times sit a little before the hour because top-of-hour
  runs get delayed. It turns itself off after the run that finds every
  final-week matchup decided (the Rumble Bowl).
- Each run executes the same saved script, `sync/sync.py`, so the results are
  repeatable. Claude adds judgment on top: it reads the script's report,
  resolves clear issues (misspelled names, a player the form left off), records
  each call in `sync/overrides.json` with a reason, and flags anything doubtful
  to the operator instead of guessing.
- The script refuses to publish if the data looks broken (a team outside 14–20
  players, a league total outside 180–240, more than 25 non-date roster changes
  in one run, standings that don't add up).
- It pushes on every run, because the "Updated" time and scores change each time.

### Sources

| Data | Source |
|---|---|
| Rosters, how/when each player was acquired | ESPN league 1428116297 (public), rosters + transactions |
| Contract prices | ESPN draft bids, waiver bids; keepers from `sync/baseline.json` |
| Draft-dollar trades | **Trade Log** tab of the "Rumble Pit - Rosters" Google Sheet (Applied rows), filled by Watson's Trade Submissions form |
| Carryover draft $ | `sync/baseline.json` |
| Standings, scores, ticker, brackets | ESPN |

### Things learned the hard way

- ESPN's **public** view hides most trade details (trade-accept records come
  back without players, and the communication feed needs a login). The script
  rebuilds trades by grouping traded players by their roster
  `acquisitionDate`, which equals the trade's process time exactly.
- The Trade Log was backfilled on 11/19/2026, so its timestamps aren't trade
  dates. Rows are matched to ESPN trades by teams and players instead.
- The Trade Submissions form does **no** checking: it's pure input. Spelling
  mistakes ("Malik Wahsington"), old team names ("Tittsburg Feelers" = Joe's
  1-2-3 Packers) and missing throw-in players all happen.
- Dates on the site are Central time (the 2026 draft shows as 9/7/26).

## Season calendar

| When | Mode | What happens |
|---|---|---|
| Draft (Sept) → Rumble Bowl (late Dec) | **In season** | ESPN is the source of truth. Scheduled sync four times a day. |
| Rumble Bowl final | Switch | The sync turns itself off. Update History by hand. |
| Offseason (Jan → Sept) | **Offseason** | The site is the source of record (see below). |
| Aug/Sept | Keepers | Keepers are chosen; rebuild `sync/baseline.json` for the new season. |
| Right after the September draft | Switch back | The operator provides a full **draft results file** with every newly drafted player's contract value. Load it, update `SEASON` in `sync/sync.py` (and the year in the scheduled task's prompt), then resume in-season mode with ESPN as the source. The league rolls over in ESPN after the draft. |

## Offseason plan (confirmed Dec 18 2026; to be built before the Rumble Bowl ends)

- After the Rumble Bowl, **the site is the source of record**: rosters and
  budgets are frozen as of the last in-season sync (`ROS` / `DTX` in index.html).
- Offseason trades **never show up in ESPN**. They come only through the Trade
  Submissions form (Trade Log tab).
- Because the form checks nothing, every trade is verified against the site's
  own rosters before it's applied: each player on the sending team, one clear
  match for any misspelling, enough draft $ to send. Clean trades are applied
  (contract carries over; extra year added once). Anything unclear is flagged
  to the operator, not applied.
- Rookie draft picks can be traded: show them in the trade details only; they
  don't affect contracts. Rookie draft tracking will be built later.
- Lighter cadence (e.g. daily), publishing only when there's a new Applied row.
- At the September draft, ESPN becomes the source again: the first in-season
  run compares ESPN against the site's offseason rosters and flags differences.

## Files (in `sync/`)

| File | What |
|---|---|
| `sync.py` | ESPN pull, contract rules, trade matching, standings; writes `ROS`, `NFL`, `IR`, `DTX`, `LG`, `GAMES`, `TICK`, `PO`, `SYNC_AT` into index.html |
| `export_trade_log.py` | Pulls the Trade Log tab out of an .xlsx download of the sheet |
| `baseline.json` | Keepers' base salary, start year, traded flag (keyed by ESPN player id) and each team's carryover |
| `overrides.json` | Judgment calls, each with a `why`: `team_aliases`, `trade_matches`, `ignore_log_rows`, `players`, `acknowledged` |
| `report.md` | The last run's report |
| `trade_log.csv` | Per-run export; git-ignored (contains emails) |

ESPN team ids → site keys: 1 pico, 2 kody, 3 marcus, 4 dave, 5 kevin, 6 craig,
7 watson, 8 jeff, 9 brian, 10 josh, 11 darren, 12 joe.
