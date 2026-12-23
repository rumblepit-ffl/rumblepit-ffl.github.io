# Daily sync (Rosters, All Contracts, Draft Budget, Standings, Playoffs, score ticker)

During the season a Claude scheduled task runs this four times a day (about
5:37am, 11:37am, 5:37pm and 11:37pm Central, every day) and turns itself off
once the Rumble Bowl is final. The offseason will use a different cadence and method. The **script** does the repeatable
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
5. Pulls standings and every matchup from ESPN: records, points for, seeds and
   status (`LG`), every finished regular-season week (`GAMES`), the homepage
   score ticker (`TICK`: last week's finals on Tuesday and Wednesday, then this
   week's games from Thursday morning's run through Monday, or sooner if one kicks off early; in the playoffs, winners-bracket games only, no consolation
   games) and the playoff and consolation brackets (`PO`, with
   scores; rounds ESPN hasn't set yet show as "Quarterfinal winner" etc.).
6. With `--write`, rewrites `ROS`, `NFL`, `IR`, `DTX`, `LG`, `GAMES`, `TICK`, `PO` and
   `SYNC_AT` in `index.html` on **every** run, and writes `sync/report.md`.
   `SYNC_AT` is the "Updated …" line at the top of Rosters, All Contracts,
   Draft Budget, Standings and Playoffs, so it always shows when the sync last ran.
7. Compares each team's ESPN logo address with `logos.json` and lists changes under
   **Team logos**. It never changes a logo: custom uploads need an ESPN sign-in.

It never guesses quietly. Anything uncertain lands under **Needs review**.

## Each run (what the scheduled Claude task follows)

1. Clone the repo (`add_repo` rumblepit-ffl / rumblepit-ffl.github.io, push access).
2. Download the "Rumble Pit - Rosters" sheet as .xlsx through the Google Drive
   connector (search Drive for it by name; the file id is kept in the scheduled
   task's prompt, not here, because this repo is public), then
   `python3 sync/export_trade_log.py <xlsx> sync/trade_log.csv`.
   If Drive is unavailable, run without `--trade-log`: rosters still update and
   Draft Budget is left as it was (standings, scores and the timestamp still update).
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
   - more than 25 roster changes in one day (other than date-only) needs a look;
   - standings: all 12 teams, seeds 1–12, wins equal losses and match the
     finished weeks, 6 games in every finished week, and a non-empty ticker.
   Also read the report's "Standings, playoffs and scores" section. "Scores
   changed for a finished week" usually means an ESPN stat correction; mention
   it to Kody if it changes a result.
6. `python3 sync/sync.py --trade-log sync/trade_log.csv --write`, check the
   Rosters, All Contracts, Draft Budget, Standings and Playoffs pages and the
   homepage ticker at 390px in a headless browser, then commit `index.html`,
   `sync/report.md`, `sync/logos.json` and any `sync/overrides.json` change, and push `main`.
   Push on every run, even with no roster changes: the "Updated" time and the
   scores change on every run. Commit message: `Sync <date>: <n> roster changes`.
   **Logo changes:** always tell Kody, near the top of the message, when the
   report lists a NEW logo change: the team, the owner and the new logo's link,
   and that he can update it by asking Claude in the Claude app. While one is
   "Still waiting", keep a one-line reminder. Don't try to update logos in this run.
7. Message Kody only when something needs him (open review items, a failed
   check, a run that couldn't finish). Quiet runs need no message, and an open
   item an earlier run already reported isn't repeated unless it changed.
8. End of season: check the schedule entries with `matchupPeriodId` equal to
   `status.finalScoringPeriod` (17 in 2026; `?view=mMatchupScore`). Once every
   one has a winner other than `UNDECIDED`, the Rumble Bowl is over: that run is
   the last in-season sync. Turn the scheduled task off and tell Kody.

Never commit `sync/trade_log.csv` (it has email addresses; the repo is public).

## Files

| File | What | Who changes it |
|---|---|---|
| `baseline.json` | Keepers' base salary, contract start, traded flag (from the Team Rosters tab), each team's carryover draft $ | Offseason, after keepers are set |
| `overrides.json` | Judgment calls, each with a `why` | The daily run, when it resolves a flag |
| `logos.json` | The ESPN logo address each site logo came from; `pending` = changed on ESPN, not yet on the site; `keep` = site logo doesn't follow ESPN (Munson) | Every run; and whoever updates a logo |
| `report.md` | Last run's report | Every run |
| `trade_log.csv` | Trade Log tab export | Every run (git-ignored) |

## Updating a team logo (when Kody asks)

1. Get the new image from the address in `logos.json` (`pending`). Custom uploads
   need a signed-in ESPN page in Kody's browser; see `docs/site-build-notes.md`, section 8.
2. Copy the old `img/<team>.jpg` to `img/archive/`, save the new one at 192 x 192 (sRGB
   JPEG), and raise the `?v=` number in `logo()` in `index.html`.
3. In `logos.json`, set that team's `url` to the new address and remove `pending` and `since`.

Munson (`dave`) keeps the logo Kody provided; never replace it from ESPN.

## Offseason

After keepers are chosen and before the draft, rebuild `baseline.json` for the
new season (keepers keyed by ESPN player id) and update `SEASON` in `sync.py`.
