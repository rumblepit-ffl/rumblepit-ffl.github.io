# Pulling data from ESPN

League: RumblePit, ESPN leagueId **1428116297**. The league is publicly
viewable (since Dec 17 2026), so these endpoints answer plain requests with no
login. From Claude's workspace, `lm-api-reads.fantasy.espn.com` must be on the
account's allowed-domains list (Settings › Capabilities).

Base (change the season each year):

```
https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/2026/segments/0/leagues/1428116297
```

| Need | Request | Notes |
|---|---|---|
| Box scores (lineups, points, projections) | `?view=mBoxscore&view=mMatchupScore&scoringPeriodId=N` | Filter `schedule` by `matchupPeriodId=N`; read `home/away.rosterForCurrentScoringPeriod.entries`. Points = `playerPoolEntry.appliedStatTotal`; projection = `player.stats` where `statSourceId=1` and `scoringPeriodId=N` (`appliedTotal`). |
| Records, PF/PA, seeds | `?view=mTeam&view=mMatchupScore` | `teams[].record.overall`, `teams[].playoffSeed` |
| Next week's matchups | schedule entries with `matchupPeriodId=N+1` | |
| Rosters, acquisition type/date | `?view=mTeam&view=mRoster` | `acquisitionType` DRAFT / ADD / TRADE, `acquisitionDate` |
| Injury status | `?view=mRoster` | `player.injuryStatus` |
| Draft and keepers | `?view=mDraftDetail` | `bidAmount`, `keeper` (keeper prices are deliberately off; see contract-rules.md) |
| Transactions | `?view=mTransactions2&scoringPeriodId=N`, N = 0…final | DRAFT, WAIVER (`bidAmount` = FAAB), FREEAGENT, TRADE_ACCEPT. Public view returns most trades without players; see data-sync.md for the workaround. |
| League status / final week | `?view=mSettings&view=mStatus` | `status.finalScoringPeriod`, `currentMatchupPeriod` |
| Every active NFL player | `/players?view=players_wl` (on the season base, without `/leagues/…`) with header `X-Fantasy-Filter: {"filterActive":{"value":true},"limit":2500,"sortPercOwned":{"sortPriority":1,"sortAsc":false}}` | A limit needs a sort, or ESPN returns 400. Use `{"filterIds":{"value":[…]}}` to look up specific ids. |

Lineup slot ids: 0 QB, 2 RB, 4 WR, 6 TE, 7 OP, 16 D/ST, 17 K, 20 BE, 21 IR.
Position ids: 1 QB, 2 RB, 3 WR, 4 TE, 5 K, 16 D/ST.

`proTeamId` → NFL team: 1 ATL, 2 BUF, 3 CHI, 4 CIN, 5 CLE, 6 DAL, 7 DEN, 8 DET,
9 GB, 10 TEN, 11 IND, 12 KC, 13 LV, 14 LAR, 15 MIA, 16 MIN, 17 NE, 18 NO,
19 NYG, 20 NYJ, 21 PHI, 22 ARI, 23 PIT, 24 LAC, 25 SF, 26 SEA, 27 TB, 28 WSH,
29 CAR, 30 JAX, 33 BAL, 34 HOU, 0 FA.

Real NFL games (for newsletter research):
`https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week=N&dates=2026`
and `/summary?event=<id>` for full box scores. This host may also need to be
on the allowed-domains list.

The box-score output can be shaped into the `wk.json` format that
`docs/rumble-report/lineup_math.py` expects.
