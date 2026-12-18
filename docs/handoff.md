# Handing off Rumble Pit HQ

How a new person takes over running the site with their own Claude account.
Kody set this up in December 2026; everything below is what his setup uses.

## 1. Accounts and access the new person needs

| What | Why | How to get it |
|---|---|---|
| **GitHub account** with admin (or at least write) access to the `rumblepit-ffl` org | Push site changes; change Pages and repo settings | The current owner invites them: GitHub › `rumblepit-ffl` org › People › Invite, role Owner. To hand off fully, make them an org owner. |
| **Claude paid plan** (Pro or higher) | Projects, scheduled tasks, connectors, the code workspace | claude.ai |
| **GitHub connected to Claude** | Claude clones and pushes the repo | In Claude, the first time a chat asks to add the repo, follow the prompt to connect GitHub and grant access to `rumblepit-ffl/rumblepit-ffl.github.io` |
| **Google Drive connector** in Claude | The sync reads the Trade Log tab of the league sheet | claude.ai › Settings › Connectors › Google Drive |
| **View access to the "Rumble Pit - Rosters" Google Sheet** | Trade Log tab (draft-dollar trades), Team Rosters tab (keepers), League History Data tab | Ask the sheet's owner (Pico) to share it with the new person's Google account |
| **ESPN's API host allowed in Claude** | The sync calls ESPN from Claude's workspace | claude.ai › Settings › Capabilities › allowed domains: add `lm-api-reads.fantasy.espn.com` |
| **GoatCounter analytics login** | Site usage dashboard (rumblepit-ffl.goatcounter.com) | The current owner adds them as a user in GoatCounter's settings |
| **The ESPN league is publicly viewable** | The sync reads ESPN with no login | A league manager sets it in ESPN league settings (it is public as of Dec 2026) |

## 2. Set up a Claude Project

1. Create a Project (e.g. "Rumble Pit Media").
2. Project instructions, something like:
   > This project runs Rumble Pit HQ (https://rumblepit-ffl.github.io), the
   > RumblePit fantasy league's website, and its weekly newsletters. The code and
   > all documentation live in the GitHub repo rumblepit-ffl/rumblepit-ffl.github.io.
   > At the start of any site, sync or newsletter task, add that repo with push
   > access, clone it, and read docs/README.md and the doc it points to for the
   > task. Keep the docs current when anything changes.
3. Add the team logo images and the Rumble Report masthead as project files if
   you'll be building newsletter PDFs (the site's own copies are in `img/`;
   originals are in Kody's Google Drive under FFL › Rumble Pit HQ › Images).

## 3. Recreate the scheduled sync

Scheduled tasks belong to one Claude account, so a new operator creates their
own (and the old one should be turned off so two accounts don't push at once).

In a chat inside the Project, ask Claude to create a scheduled task with:

- **Name:** Rumble Pit roster sync
- **Schedule (in season):** 5:37am, 11:37am, 5:37pm, 11:37pm Central, daily
  (cron `CRON_TZ=America/Chicago 37 5,11,17,23 * * *`)
- **Prompt:** the template below, with `<SHEET_ID>` replaced by the Drive file
  id of "Rumble Pit - Rosters" (Claude can look it up with the Drive connector;
  keep the id out of this repo) and `<TASK_ID>` by the new task's own id
  (Claude fills it in after creating the task).

```
Run the in-season Rumble Pit HQ sync for the RumblePit fantasy league site
(https://rumblepit-ffl.github.io): Rosters, All Contracts, Draft Budget,
Standings, Playoffs and the homepage score ticker. It runs four times a day
during the season.

1. Attach and clone the repo: add_repo owner "rumblepit-ffl", repo
   "rumblepit-ffl.github.io", access "push"; clone it, then read sync/README.md
   and follow its "Each run" steps exactly. The README is the source of truth;
   if anything below disagrees with it, the README wins.
2. Download the Google Sheet "Rumble Pit - Rosters" (Drive file id <SHEET_ID>)
   as .xlsx with the Google Drive connector (download_file_content, exportMimeType
   application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, save to
   file), then run: python3 sync/export_trade_log.py <xlsx> sync/trade_log.csv.
   If Drive fails, run without --trade-log and mention it to the operator.
3. Dry run, read sync/report.md, and use judgment on every "Needs review" item
   as the README describes. Never guess on draft dollars or contract prices; if
   there's real doubt, leave it flagged. Never edit the sync logic or the
   site's page code in this run.
4. Run with --write. If the script refuses because a sanity check failed, do
   not use --force: stop, don't push, and tell the operator what failed.
   Otherwise check the pages the README lists at 390px wide in a headless
   browser, commit index.html, sync/report.md and any sync/overrides.json
   change, and push to main on every run. Never commit sync/trade_log.csv.
5. Message the operator only if something needs them: an open review item, a
   failed check, a stat correction that changes a result, or a run that
   couldn't finish. Don't repeat an item an earlier run already reported
   unless it changed.
6. End of season: after the sync, fetch
   https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/<YEAR>/segments/0/leagues/1428116297?view=mMatchupScore
   and look at the schedule entries whose matchupPeriodId equals
   status.finalScoringPeriod. If every one has a winner other than "UNDECIDED",
   the Rumble Bowl is over: turn this scheduled task off (update_trigger,
   trigger_id <TASK_ID>, enabled false) and tell the operator. Do not turn it
   off for any other reason.
```

Each season, update `<YEAR>` in the prompt and `SEASON` in `sync/sync.py`
(see data-sync.md, "Season calendar").

## 4. Weekly newsletter

Follow [rumble-report/instructions.md](rumble-report/instructions.md). In short:
the operator gives Claude the week's ESPN screenshots (or Claude pulls the data
from ESPN, see espn-api.md), and Claude writes the edition straight onto the
site as `rr/w<N>.html` from `edition-template.html`, adds it to the `ED` array
in `index.html`, previews it, and pushes.

The 2026 Weeks 1–14 editions were PDFs (posted in the league's Google Chat and
kept in Kody's Claude project); their web versions are in `rr/`.

## 5. What stays manual

- Team names, owners and logos (`T` in index.html; `img/`).
- History, once a season after the Rumble Bowl (site-build-notes.md §9).
- News editions and their homepage overrides.
- Keeper data (`sync/baseline.json`) each offseason, and the offseason trade
  process (data-sync.md).

## 6. Checklist for a clean handoff

- [ ] New operator is an owner of the `rumblepit-ffl` GitHub org.
- [ ] New operator can view "Rumble Pit - Rosters" in Google Drive.
- [ ] New operator's Claude has GitHub and Google Drive connected and
      `lm-api-reads.fantasy.espn.com` allowed.
- [ ] New scheduled task created and one test run finished cleanly.
- [ ] Old operator's scheduled task turned off.
- [ ] League told who to contact about the site.
