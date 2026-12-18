# Daily roster sync (Rosters, All Contracts, Draft Budget)

A Claude scheduled task runs this once a day. The **script** does the repeatable
work the same way every time; **Claude** handles the judgment calls and decides
whether the result is safe to publish. Every push to `main` goes live to the league.

## What the script does (`sync.py`)

1. Pulls the public ESPN league 1428116297: rosters, draft, every transaction.
2. Works out each rostered player's contract under the league rules:
   draft price; waiver claim = FAAB bid, $5 minimum; free-agent add = $5;
   keepers use `baseline.json` (ESPN keeper prices are deliberately off);
   a trade adds one year, once; a drop ends the contract.
3. Rebuilds trades. ESPN's public view hides most trade details, but each traded
   player's roster `acquisitionDate` equals the trade's process time, so the
   script groups players by that time.
4. Ties each **Applied** Trade Log row to its ESPN trade by the players that
   moved (fuzzy names, so "Malik Wahsington" works) and builds Draft Budget from
   the draft $ in those rows. Track draft $ only, never FAAB.
5. Writes `ROS`, `NFL`, `DTX` and `ROS_ASOF` in `index.html` (with `--write`)
   and a report at `sync/report.md`.

It never guesses quietly. Anything uncertain lands under **Needs review**.

## Daily run (what the scheduled Claude task follows)

1. Clone the repo (`add_repo` rumblepit-ffl / rumblepit-ffl.github.io, push access).
2. Download the "Rumble Pit - Rosters" sheet as .xlsx through Google Drive
   (file id `1jY8jTNYyAqe-b6CqPzsZF80j3cG51LcYsDaYdbwba9g`), then
   `python3 sync/export_trade_log.py <xlsx> sync/trade_log.csv`.
   If Drive is unavailable, run without `--trade-log`: rosters still update and
   Draft Budget is left as it was.
3. Dry run: `python3 sync/sync.py --trade-log sync/trade_log.csv`. Read `sync/report.md`.
4. For each **Needs review** item, decide:
   - **Clear fix** (misspelled team name, form left off a throw-in player, wrong
     trade picked): record it in `sync/overrides.json` with a `why`, rerun.
   - **Reviewed, no change needed**: add it to `acknowledged` with a `why`.
   - **Real doubt** (draft $ may be wrong, a contract looks off, data
     contradicts itself): do not guess. Leave it flagged and tell Kody.
5. Sanity checks before publishing (the script enforces the roster-size and change-count checks itself and refuses to write). Stop and tell Kody instead of pushing if any fail:
   - every team has 14–20 players and the total is 180–240;
   - no team's Draft Budget total moved without an Applied Trade Log row explaining it;
   - no contract changed for a player who didn't move, unless an override explains it;
   - more than 25 roster changes in one day (other than date-only) needs a look.
6. `python3 sync/sync.py --trade-log sync/trade_log.csv --write`, check the
   Rosters pages at 390px in a headless browser, then commit `index.html`,
   `sync/report.md` and any `sync/overrides.json` change, and push `main`.
   Commit message: `Roster sync <date>: <n> changes`.
7. Message Kody only when something needs him (open review items, a failed
   check, a run that couldn't finish). Quiet days need no message.

Never commit `sync/trade_log.csv` (it has email addresses; the repo is public).

## Files

| File | What | Who changes it |
|---|---|---|
| `baseline.json` | Keepers' base salary, contract start, traded flag (from the Team Rosters tab), each team's carryover draft $ | Offseason, after keepers are set |
| `overrides.json` | Judgment calls, each with a `why` | The daily run, when it resolves a flag |
| `report.md` | Last run's report | Every run |
| `trade_log.csv` | Trade Log tab export | Every run (git-ignored) |

## Offseason

After keepers are chosen and before the draft, rebuild `baseline.json` for the
new season (keepers keyed by ESPN player id) and update `SEASON` in `sync.py`.
