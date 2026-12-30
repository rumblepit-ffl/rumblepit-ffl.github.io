# Rumble Pit HQ — site build notes

How the league website is built, where everything lives, and how to change it.

## 1. Where things live

| What | Where |
|---|---|
| The live site | **https://rumblepit-ffl.github.io** (GitHub Pages since Dec 16 2026), served from the `main` branch root of this public repo. `.nojekyll` at the root. |
| Source of truth for the code | This repo. With Claude: add the repo (`add_repo`, owner `rumblepit-ffl`, repo `rumblepit-ffl.github.io`, access `push`), clone, edit, commit, push to `main`; Pages republishes in a minute or two. Big redesigns: branch first, get the owner's OK, then merge. |
| Older copy | Before Dec 16 2026 the site was a claude.ai artifact in Kody's account. It's no longer live; don't publish there. |
| Image assets (backup) | Kody's Google Drive › FFL › Rumble Pit HQ › Images › `Team Logos` and `Branding` (same file names the site uses) |
| History dataset (copy) | Kody's Google Drive › FFL › Rumble Pit HQ › Data › "Rumble Pit HQ - League History Dataset" (a README tab explains every column) |
| Original history source | Google Sheet "Rumble Pit - Rosters", **League History Data** tab ("Owner Stats" tab holds the pivots) |
| Edition template | `docs/rumble-report/edition-template.html` (editions are written as web pages since Dec 18 2026; `tools/converter/` only for old PDFs) |
| Weekly publishing steps | `docs/rumble-report/instructions.md`, steps 8–11 |

**The site reads nothing live.** All data is baked into `index.html` as
JavaScript arrays. To change data, edit the arrays and push.

### Data map

| Site section | Source of truth | How it gets to the site | Array / file |
|---|---|---|---|
| Scores, ticker, standings, playoff bracket | ESPN league 1428116297 (public) | Scheduled sync, `sync/sync.py` | `GAMES`, `LG` (merged into `T`), `TICK`, `PO`, `SYNC_AT` |
| Home hero score bug and "On Deck" preview | The newest Rumble Report page `rr/w<N>.html` | Read in the browser at load: bug = the Big Story game (its final scores appear in the Big Story; else the week's top score); preview = featured On Deck matchups, first sentence of each write-up, plus byes. Optional overrides on the `ED` entry: `g`, `pv`, `pv:false` | `ED[0]` + `rr/` page |
| News: Rumble Report, Monday Night Sweat | Written each week as web pages (Weeks 1–14 of 2026 were converted from PDFs) | Written by Claude from `edition-template.html` | `rr/w*.html`, `rr/m*.html`; listed in `ED`, `MNS` |
| History (champions, records, owner stats) | "Rumble Pit - Rosters", League History Data tab (through 2025) | Copied once; updated by hand at season end | `HIST` |
| History details missing from the sheet | Kody, plus the pride sticker deck | Hand-entered | `XCH`, `STK`, `ONAME`, `OTEAM` |
| Rosters: who's on each team, how and when acquired | ESPN rosters and transactions | Scheduled sync (see data-sync.md) | `ROS` |
| NFL team per rostered player (logo + position tag) | ESPN player data | Scheduled sync | `NFL` |
| Keeper base salary, contract start, traded flag | Team Rosters tab → `sync/baseline.json` (ESPN keeper prices are deliberately off; ours win) | Merged during the sync | `ROS` |
| Draft budgets and draft-dollar trades | Trade Log tab (Applied rows); carryover in `sync/baseline.json` | Scheduled sync matches each row to its ESPN trade | `DTX` |
| Contract and tag rules (How Contracts Work) | `docs/contract-rules.md` | Written into the page | page text; `TAGS`, `RP` |
| Logos and branding | Original logo files; backups in Drive | Cropped and committed once | `img/` |

Computed in the page, not stored: full standings (from `GAMES`); history
leaderboards, best/worst seasons and owner stats (`H`, `BEST`, `WORST`,
`NONCH`, from `HIST`); tag prices (from `ROS`).

Not feeding the site: the Drive "League History Dataset" (a copy, the starting
point for moving off the sheet) and visitors' browser localStorage (`rp-owner`,
`rp-team` dropdown choices only).

Watch-outs: Rosters, All Contracts, Draft Budget, Standings, Playoffs and the
ticker update automatically in season, and those five tabs show an
"Updated <date> · <time> CT" line (gold sync icon) from `SYNC_AT`. News is
manual. The "Rumble Pit - Rosters" sheet is owned by Pico and read-only to the
operator; the plan is to turn it into an archive and keep the data elsewhere.

### Analytics

GoatCounter (free, cookie-free): dashboard at https://rumblepit-ffl.goatcounter.com
(account owned by Kody). The script sits at the end of `<head>` in index.html and
counts every hash page (`/#week-14`, `/#rosters`, …) as its own page view, on
load and on each navigation. Visits from localhost aren't counted.

## 2. Publishing rules

- Publish by committing and pushing `main`. Every push goes live to the league.
- The repo is public: never commit credentials, Google file ids, phone numbers
  or email addresses.
- GitHub settings (Pages, secrets) are changed in GitHub's web settings by an
  org owner; Claude's workspace can't change them.
- Check at phone width (390px and 360px) in a headless browser before
  publishing. Most readers are on phones.

## 3. File layout (repo root)

```
index.html            whole app: CSS, markup shell, data arrays, views, router
img/                  logos and branding (section 8)
rr/w1.html … w<N>     Rumble Report editions (article HTML fragments)
rr/m9.html … m<N>     Monday Night Sweat editions
sync/                 scheduled data sync (see docs/data-sync.md)
tools/converter/      old-edition PDF → web page converter (legacy)
docs/                 these docs
```

Edition pages are fragments (`<article class="rr rr|mns">…`), fetched into the
page by `load()` and styled by `index.html`. Non-ASCII characters are written
as HTML entities.

## 4. App structure (index.html)

Single page, no framework. One `<script>` wrapped in a block `{ … }` (so
constants aren't globals; to pull data out, extract the `const` lines and run
them in node).

**Routes** (hash-based, `render()` picks `V[route]`). Nav order: Home, News,
Rosters, 2026 Season, History. Footer links use the same order, plus
"Submit a Trade ↗" (Watson's Trade Submissions form). In the Rosters sub-bar it
sits second, right after Team Rosters (Kody, Dec 23 2026).

| Top nav | data-s | Sub-tabs (route) |
|---|---|---|
| Home | `home` | — (score ticker shows only here) |
| News | `news` | Latest `#news`, Rumble Report `#rumble-report`, Monday Night Sweat `#monday-night-sweat`. Editions: `#week-N`, `#sweat-N` |
| Rosters | `rosters` | Team Rosters `#rosters`, All Contracts `#contracts`, Draft Budget `#draft-budget`, How Contracts Work `#how-contracts-work` (sub-bar `#sub4`). Team pages show no start-year column; All Contracts does. Trades show as a "T" badge next to the signed-thru year. `#rosters/<team key>` (e.g. `#rosters/kody`) opens Team Rosters on that team and remembers it; changing the dropdown updates the hash. Standings team names (logo + name) link there. |
| 2026 Season | `season` (links to `#standings`) | Standings `#standings`, Playoffs `#playoffs` (sub-bar `#sub3`) |
| History | `history` | Champions `#history`, Best & Worst `#best-worst`, All-Time Records `#records`, Owner Stats `#owners` (sub-bar `#sub2`). Old `#stats` = `#records`. |

To add a top-level section: add a link to `#nav`, an optional sub-bar
`<div class="sub" id="subN">`, `V.<route>` view functions, and extend the
`top=` mapping and sub-bar `hidden` / `aria-current` lines in `render()`, plus
the `document.title` map.

**Data arrays:**

| Array | Holds |
|---|---|
| `T` | 12 current teams: key → `{n: team, o: owner, l: logo file stem, r: record, pf, s: seed, st: status}`. `n`, `o`, `l` are hand-kept; `r`, `pf`, `s`, `st` come from `LG` (synced). |
| `LG`, `TICK`, `PO`, `SYNC_AT` | Synced: standings `{t:{key:{r,pf,s,st}}, wk, done}`; ticker `[[header, a, pts, b, pts], …]`; bracket `{r:[QF, SF, Rumble Bowl games], c:[[week, games], …]}` with games `[a, pts, b, pts, 'pre'\|'live'\|'final', winner]`; last-run time |
| `ROS` | Synced rosters/contracts: `[team, name, pos, salary, base, start, traded, how, bid, srcTeam, srcDate, acqDate]`. `how`: D draft, K keeper, W waiver, F free agent, plus T if acquired by trade. |
| `DTX` | Synced draft budgets: `{team: {carry, tx: [[date, amount received, partner, players received, players sent], …]}}` |
| `NFL` | Synced: player name → NFL team abbreviation |
| `IR` | Synced: names of rostered players in their team's fantasy IR slot (ESPN roster `lineupSlotId` 21; Kody's choice over NFL injury status, Dec 20 2026). Team Rosters and All Contracts show a red "IR" badge (`.ir`, built by `irb()`) after the player tag. |
| `ED` | Rumble Report editions, newest first: `{w, tag, t: headline, d: dek}`, plus optional homepage overrides `hd` (hero subtitle text; falls back to `d`), `g:{a,b,tag}` and `pv:{h,m:[[a,b,text,label]],byes}` / `pv:{t:{team:'text'}}` / `pv:false` |
| `MNS` | Monday Night Sweat editions, same shape, plus optional `top:{kick,hd,g:[a,b],tag,pv:{h,m,byes}}` = homepage takeover: while that Sweat's week is newer than `ED[0]`, it replaces the hero, score bug (live from `PO`, playoff games only) and preview cards. Publishing that week's Rumble Report hands the homepage back automatically |
| `PUB` | Config tying `ED`/`MNS` to routes and `rr/` file prefixes |
| `GAMES` | All results by week `[week, [[a, sa, b, sb], …]]`. Full standings (PCT, GB, PF, PA, DIFF, AVG, HIGH, LOW, STRK, LAST 5, PF RK) are computed from it. |
| `HIST` | League history, one row per owner-season: `[owner, year, reg_w, reg_l, reg_stndg, plyf, sb_app, sb_w, plyf_app, p_w, p_l]`. `plyf`: 0 missed, 1 lost quarters, 2 lost semis, 3 runner-up, 4 champion. Derived `H` adds `tw`/`tl` (overall W-L) and a season score. |
| `XCH` | Champions missing from `HIST`: 2016 Sean (5 seed, 9-7; corrected by Kody Dec 28 2026), 2012 Jerod, 2005 Jeff (a former owner, not today's Jeff). `x:1` = former owner (letter badge). |
| `STK` | Pride sticker text per year `[[lines], font pt]` |
| `ONAME` | Display names: Mike → **Watson** |
| `OTEAM` | Owner → current team key (for logos). Munson's owner is "Munson" in history, "Dave" in `T`. |

## 5. History section rules

- **Champions:** one card per year, newest first. Left: pride sticker. Middle:
  champion name with seed as a subscript, then "Runner-up" + name + seed
  (omitted when unknown). Right: champion's overall record, vertically
  centered. Name/record use `clamp()` sizes (about 41px on a phone).
- **Pride stickers** use the CSS class `.psk` (edition pages use `.stk` for
  leaderboard name stacks; never reuse an edition class name in index.html's
  own styles). From the deck "RumblePit_PrideStickers_PRINT_HOMENEW_20230805
  w_wheelbuttons.pptx": circle `#00467A` fill and 0.75pt outline, 1.19in at full
  scale (`--s` scales it); two-digit year in Bahnschrift SemiCondensed / Barlow
  Condensed Bold 78pt, gold darkened to `#EDB000`, centered (`text-box:
  trim-both cap alphabetic` with a fallback nudge); team name in white at the
  deck's pt size. The 2025 sticker reads "GOD BLESS / CHARLIE / KIRK".
  Champions list uses `--s:.64`.
- **Best & Worst:** Best seasons (top 5 by the sheet's best_rank; columns
  Owner, Year, OVR W-L, OVR %, Seed, Finish, Reg W-L, Reg %, PLYF W-L), Best
  teams to not win the title (top-3 seeds short of a title; note "Top teams
  that came up short."), Worst seasons (top 5 by worst_rank). Headers centered
  over their values.
- **All-Time Records:** leaderboard only. Grouped columns (All-Time / Regular
  Season / Playoffs / Rumble Bowl) separated by faint vertical lines. Tap any
  header to sort (numbers high-to-low first; Owner A–Z and Avg Std low-to-high
  first; tap again to flip; ties by all-time win %). Default: all-time win %.
- **Owner Stats:** owner dropdown (remembered in localStorage `rp-owner`).
  Owner card: logo, name, "N× Rumble Pit champion"; below a divider,
  "CHAMPIONSHIP / PRIDE STICKERS" with the owner's stickers oldest → newest,
  sized by JS (`fitCase`) so 4 fit across, max 64px. Then season KPIs, a record
  table, and the year-by-year table capped at 15 rows with sticky headers.
- Owner playoff W/L per season: none if plyf = 0; wins = plyf − 2 for a top-2
  seed or 2004, else plyf − 1; losses = 1 unless champion.
- History footnote: "Source: League History Data tab, Rumble Pit - Rosters,
  through the 2025 season."

## 6. Season section

- **Standings:** full metrics table. On phones it runs edge to edge, the rank
  folds into the sticky team column, team names use Barlow Condensed and owners
  are hidden. Gold line under seed 6 = playoff cutoff.
- **Playoffs:** "Six teams. Three rounds. One champion." Quarterfinals,
  Semifinals, Rumble Bowl. Semifinals reseed (1 seed plays the worst remaining
  seed, 2 seed the best remaining). Rounds sit side by side; under 860px the
  bracket swipes sideways with the next round peeking in (Dec 28 2026).
  Consolation bracket below.

## 7. Design system

- **Official league colors are locked in `docs/brand-colors.md`** (League Blue #014B92, League Gold #FCBA02, White #FFFFFF).
- Colors: `--navy #00335F`, `--blue #014A88`, `--gold #FCBA02`; light and dark
  mode via `light-dark()`.
- Fonts (Google Fonts): Barlow (body), Barlow Condensed 600–800 (headings,
  numbers, labels), Roboto Condensed, Arimo.
- Header: league logo top-left on a white panel with a diagonal right edge and
  a thin gold slash, navy behind the nav. Drawn by `.bar::before` (white;
  starts at the `.wrap` edge, so on phones it reaches the screen edge; on
  desktop, 1272px+, it's a parallelogram aligned with the score ticker) and
  `.bar::after` (gold slash, overlapping the white by 3px). A small script sets
  `--lx` on `.bar` to the logo's right edge (on load and resize). `#nav` sits in
  a `.navw` wrapper with `margin-left:12px` to clear the slant (logo padding tightened Dec 18 2026: panel `--lx + 36px`, slash at `--lx - 5px`, logo `margin-left:-6px`; desktop `margin-left:8px`, panel `--lx + 28px`). `.navw` also
  holds two scroll-hint buttons (`.nvh.l` / `.nvh.r`), shown via `.cl` / `.cr`
  only when the menu can scroll that way. Nav scrolls sideways. Sub-tabs are
  short pills on a blue bar. All four sub-bars have the same ‹ › hints (Dec 23
  2026, classes on `.sub`, shared `hint()` script), and `render()` scrolls the
  current sub-tab into view. A new sub-bar needs the two `.nvh` buttons.
- League logo `img/league.png` uses the site gold #FCBA02 outline (referenced
  as `league.png?v=2`).
- League logo replaced Dec 18 2026 with Kody's new redraw: `img/league.png?v=3`
  (1000×358, header and footer), recolored to the old blue #014B92 and gold #FCBA02 (`?v=4`). Full-size source in Drive › Branding
  (`league-2026-12-18-full-size.png`; Kody's uncorrected original is in Logo Archive). Old versions are in `img/archive/`
  and Drive › Branding › Logo Archive.
- Dec 18 2026: tried the Rumble Pit HQ logo in the header, then reverted at
  Kody's request. The trial file stays at `img/league-hq.png` (unused).
- Footer: navy; league logo with a white glow. On phones (<700px) the links
  come first, then the logo bottom-left with the copyright beside it.
- News page subtitles: Latest "Read all about it. Then go yell in the group
  chat."; Rumble Report "Read by all 12 owners. Respected by none."; Monday
  Night Sweat "Somebody's down by 20 and praying for garbage time…".
- Monday Night Sweat index header (`.ph.mnsm`) shows `mns.jpg` on `#01335E`,
  the logo's own background, so it blends; subtitle one line on phones.
  `mns.jpg` is plain sRGB (referenced as `mns.jpg?v=2`).
- Page headers (`.ph`): navy band with gold bottom rule, uppercase condensed
  h1, light subtitle. Section subheads: bold condensed with a gold accent bar.
  Cards: white/dark rounded panels.
- Score ticker switches to the new week with Thursday morning's sync (last week's finals show Tuesday and Wednesday); upcoming games show 0.00 with neither team grayed.
- Score ticker (home only): names auto-shrink (15px down to 11px) to fit 196px cards.
- Live games: ticker headers starting "LIVE" and bracket games with status `live` show the `LIVE` marker (`.lv`: red text plus a pulsing red dot `.ld`, color `--live`; the pulse stops for reduced-motion users). Red is used only for this. Upcoming/Final stay gray.
- Roster tables (`.ro`): header and cell side padding match (6px; 3px on phones) so headers line up with values. The Signed thru column (`.thr`) keeps 24px right padding, and the traded "T" badge sits absolutely in that space, so years line up with or without it. On All Contracts the sort arrow sits above right-aligned labels, not beside them.
- Mobile-first: phone widths 360–430px are the main target.

## 8. Images (`img/`)

Team logos (square crops that fill the circle): `roosters` (Kody), `yakkum`
(Darren), `purpledrank` (Kevin), `packers` (Joe), `gronkypunch` (Josh),
`moneymakers` (Watson), `concepcion` (Jeff), `gingersnaps` (Brian), `munson`
(Dave), `tigersharks` (Marcus), `striblingwarriors` (Craig), `chasemeifyoucam`
(Pico); `helmet` is the generic fallback. All 192px `.jpg`.

Logo source (Kody, Dec 23 2026): every team uses its logo from the ESPN league
site, **except Munson**, which keeps the logo Kody provided. Never replace
Munson's from ESPN. The `mTeam` view lists each team's `logo` URL. Preset logos
(`g.espncdn.com`, SVG) download freely; custom uploads
(`mystique-api.fantasy.espn.com`) return 401 without an ESPN sign-in, so fetch
them from a signed-in browser page on fantasy.espn.com. The logos in use before
this change are in `img/archive/team-logos-2026-12-23/`. The daily sync tells
Kody when an owner changes a logo on ESPN; steps to update one are in
`sync/README.md`. When a logo changes,
raise the `?v=` number in `logo()` in index.html.

Roosters (Kody, Dec 28 2026): new logo Kody supplied directly, a lighter metallic
gold rooster on navy. Full size `brand/roosters-logo-master.png` (1024x1024); the
site copy is its centered 940px square at 192px. The one before it is in
`img/archive/team-logos-2026-12-28/`. ESPN still had the older logo that day, so
don't re-pull Roosters from ESPN unless Kody changes it there.

Player tags (`.ptag`, built by `ptag(pos, teamAbbr)`): a tiny NFL team logo
plus the position after player names on Team Rosters, All Contracts and edition
leaderboards. Logos are hot-linked from ESPN's image CDN
(`a.espncdn.com/combiner/i?img=/i/teamlogos/nfl/500[-dark]/<abbr>.png&h=48&w=48&transparent=true`),
not stored here.

Rumble Bowl heading: `rumble-bowl-2026.png` (wide block logo), class `.rbl`, over
the final on Playoffs. Replaced the trophy + text heading Dec 28 2026. Swap in a
new year's version each season. Since Dec 29 2026 it also tops the homepage matchup box
(`img` on an `ED` entry's `g:{up:...}`) and the Rumble Bowl box in an edition's On Deck
section (`<div class="rbl"><img ...></div>`).

Rumble Report pages have no sticky bottom week bar (removed Dec 29 2026 at Kody's
request; readers switch weeks with the number chips at the top). Monday Night Sweat
pages still have it (`.pager`, in `doc()`).

Champions page header (Dec 28 2026): helmet, then `rumble-bowl.png` (wide block
logo with the star, blue letters; Kody chose it over a white-letter version) with
white "CHAMPIONS" under it. The word is an inline SVG using `textLength`, so it
always spans the logo's width. Class `.rbc`. No subtitle.

Trophy icon: `trophy.png`, class `.tro` (the
All-Time Records "Rumble Bowl" column group, Owner Stats champion line).

Branding: `league.png` (script logo), `rumblereport.png` (Rumble Report
masthead, new logo Dec 18 2026 in league colors, `?v=2`; old one in `img/archive/`), `mns.jpg` (Monday Night Sweat logo), `champ-helmet.png` (champions
helmet, new version Dec 21 2026 in league colors, `?v=3`; master
`brand/champions-helmet-master.png`, old one in `img/archive/`), `feelers.jpg` (Joe's old Tittsburgh Feelers logo, used inside
older editions).

Favicon and phone icons (Dec 18 2026, Kody's pick: "RP" side by side, layout 1):
the R of "Rumble" and the P of "Pit" traced from `brand/league-logo-master.png`,
League Blue letters with a League Gold outline on site navy. The 16 px size uses
solid gold letters so it reads in a browser tab. Files: `favicon.ico` (16/32/48,
repo root), `img/icons/` (`favicon-16.png`, `favicon-32.png`,
`apple-touch-icon.png` 180, `icon-192.png`, `icon-512.png`), `site.webmanifest`,
master `brand/favicon-rp-master.png`. Rebuild all of them with
`python3 tools/make-favicon.py`; after a change, bump the `?v=` on the icon
`<link>` tags in `index.html` so browsers refetch.

## 9. Routine updates

- **Each week (in season):** write the editions as `rr/w<N>.html` /
  `rr/m<N>.html` from the template, add entries to the top of `ED` / `MNS`,
  preview, commit and push.
  Scores, standings, ticker and bracket sync automatically; the home score bug
  and preview read from the new edition.
- **After the Rumble Bowl:** add each owner's new row to `HIST` (and to the
  Drive dataset), the champion's sticker to `STK`, and update the History
  footnote year. Switch the sync to offseason mode (docs/data-sync.md).
  Kody's requests (Dec 28 2026):
  - **Archive the finished season first**, before any new-season rollover can
    overwrite it: final standings (`GAMES`, `LG`) and the full playoff and
    consolation brackets (`PO`), saved in the repo by year.
  - Check that **Owner Stats, All-Time Records and Best & Worst** all include
    the finished season (they compute from `HIST`), plus the champion on
    Champions.
  - **Planned feature:** a year drop-down in the upper right of the Standings
    and Playoffs tabs, so users can see past seasons' results from that archive.
    Years start at 2026; no backfill of earlier seasons (Kody, Dec 28 2026).
- **Each new season:** update the "2026 Season" label, `SEASON` in
  `sync/sync.py`, and `sync/baseline.json`.

- The "T" (traded) badge on Team Rosters and All Contracts opens a tooltip on tap/click: any `.tipt` element with `data-tip` uses the shared `#tip` popover (closes on outside tap, scroll, route change).
- Team Rosters: a player with the traded flag but no 2026 trade on record (keepers traded in earlier seasons) shows "Previously traded" under his name; 2026 trades show "Traded on <date>".
