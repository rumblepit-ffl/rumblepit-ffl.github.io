# Rumble Pit contract rules

The rules the Rosters section and the sync apply. Confirmed with Kody, Dec 16 2026.
Historical baseline: the "Rumble Pit - Rosters" Google Sheet, Team Rosters tab
(owned by Pico). In that sheet, the year cell Y1 = 2027, the upcoming season.

## Contracts

- New contracts run **3 seasons**, starting in the season the player is
  acquired (sheet column "Draft Yr" = contract start year).
- **Price:**
  - auction draft: the draft price;
  - rookie draft: priced by pick ("Rookie Draft Cost by Pick" tab);
  - waiver claim: the FAAB bid, **$5 minimum**;
  - straight free-agent add (no bid): **$5**.
- Years left after the current season = start + 3 − next season, or
  start + 4 − next season if traded.
- **Trades:** the contract moves with the player. The **first** trade adds one
  extra year at the same base salary. Later trades add nothing.
- **Dropped, then re-added** (by anyone): a brand-new contract under the pickup rule.
- Rookie draft picks: same 3-year contract, priced by pick. Picks themselves
  can be traded; they're noted in trade details but don't affect contracts.

## Tags (keeping a player after his contract ends)

- Years left 0 → next season is **Tag 1**. Years left −1 → next season is
  **Tag 2**. After the Tag 2 season the player must go back to the draft.
- Position Tag 1 price = average of the 3 highest base salaries at that
  position among players **not** currently tag-priced (computed live from
  rosters). Tag 2 = Tag 1 × 1.5. (The sheet's header says "× 120%" for year 1,
  but its formula, which is correct, doesn't apply it.)
- Player's tag price: if his base salary ≥ the position Tag 1 → salary × 1.2
  for Tag 1; if his base > the position Tag 2 → salary × 1.5 for Tag 2;
  otherwise the position tag. Always from his original base salary.
- 2026 exception: Jahmyr Gibbs is on Tag 1 in 2026 at $87 (base $19).

## Draft budget (cap)

- 2027 cap **$301** (follows the NFL cap).
- Budget before keepers = cap + carryover draft $ + draft-dollar trades.
- In trades, "$" means next season's **draft** budget unless labeled FAAB.
  The site tracks draft dollars only, never FAAB.
- Don't show cap after keepers until keepers are chosen.

## ESPN quirks

- **ESPN keeper prices are deliberately wrong.** ESPN can't give teams
  different draft budgets, so the commissioner adjusts keeper prices to back
  into each team's real budget. Always use the real base salary from
  `sync/baseline.json` (built from the Team Rosters tab), never ESPN's keeper bid.

## Site decisions

- Rosters section: each team's players, salary, years left, how acquired,
  next-year cost; budget before keepers; the draft-dollar trade log.
- No commissioner screen or entry form (Kody, Dec 16 2026): rosters come from
  ESPN via the sync, trade terms from the Trade Submissions form.
- Team pages show no start-year column; All Contracts does. A trade shows as a
  "T" badge next to the signed-through year.
- When sources disagree (sheet vs. ESPN), settle from ESPN rosters and
  transaction history during the season; the site's own records in the
  offseason (see data-sync.md).
