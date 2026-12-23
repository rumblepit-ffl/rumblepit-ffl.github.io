#!/usr/bin/env python3
"""Rumble Pit HQ sync: rosters, contracts, draft budget, standings, playoffs, scores.

Pulls the public ESPN league, applies the league's contract rules, ties each
Trade Log row (Watson's Trade Submissions form) to its ESPN trade, and rewrites
the ROS, NFL, IR, DTX, LG, GAMES, TICK, PO and SYNC_AT data lines in index.html
(rosters, contracts, draft budget, standings, results, score ticker, playoff bracket).

It never guesses quietly: anything it can't settle with confidence goes into
sync/report.md under "Needs review", for Claude (or a person) to judge and fix
through sync/overrides.json.

Usage:
  python3 sync/sync.py --trade-log sync/trade_log.csv          # dry run, report only
  python3 sync/sync.py --trade-log sync/trade_log.csv --write  # also update index.html

Files:
  sync/baseline.json   keepers' contract history (base, start year, traded) and
                       each team's carryover draft $. Changes only in the offseason.
  sync/overrides.json  judgment calls: name aliases, forced trade matches,
                       per-player fixes, items to ignore. Every entry has a "why".
  sync/trade_log.csv   the "Trade Log" tab of the Rumble Pit - Rosters sheet,
                       exported fresh before each run (not committed).
  sync/logos.json      the ESPN logo address each site logo came from, to spot changes.
  sync/report.md       what changed and what needs review (committed each run).
"""
import argparse, csv, difflib, http.client, json, re, sys, time, unicodedata, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SYNC = ROOT / "sync"
LEAGUE = 1428116297
SEASON = 2026
BASE = f"https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{SEASON}/segments/0/leagues/{LEAGUE}"
CT = ZoneInfo("America/Chicago")
TEAM_KEY = {1: "pico", 2: "kody", 3: "marcus", 4: "dave", 5: "kevin", 6: "craig",
            7: "watson", 8: "jeff", 9: "brian", 10: "josh", 11: "darren", 12: "joe"}
POS = {1: "QB", 2: "RB", 3: "WR", 4: "TE", 5: "K", 16: "D/ST"}
PRO = {1: "ATL", 2: "BUF", 3: "CHI", 4: "CIN", 5: "CLE", 6: "DAL", 7: "DEN", 8: "DET", 9: "GB",
       10: "TEN", 11: "IND", 12: "KC", 13: "LV", 14: "LAR", 15: "MIA", 16: "MIN", 17: "NE", 18: "NO",
       19: "NYG", 20: "NYJ", 21: "PHI", 22: "ARI", 23: "PIT", 24: "LAC", 25: "SF", 26: "SEA", 27: "TB",
       28: "WSH", 29: "CAR", 30: "JAX", 33: "BAL", 34: "HOU", 0: "FA"}
FA_PRICE = 5          # straight free-agent add
WAIVER_MIN = 5        # waiver claim = FAAB bid, $5 minimum
MATCH_OK = 0.80       # fuzzy player-name score needed to accept a trade match


# ---------------------------------------------------------------- helpers
def get(url, filt=None):
    req = urllib.request.Request(url, headers={"User-Agent": "rumblepit-hq-sync"})
    if filt:
        req.add_header("x-fantasy-filter", json.dumps(filt))
    for attempt in range(3):      # ESPN / proxy occasionally drops a large response mid-stream
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except (OSError, ValueError, http.client.HTTPException):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if a in b or b in a:          # "Ollie Gordon" vs "Ollie Gordon II", "Kenneth Walker"
        return 0.95
    return difflib.SequenceMatcher(None, a, b).ratio()


def day(ms, year=True):
    d = datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(CT)
    return f"{d.month}/{d.day}/{d.strftime('%y')}" if year else f"{d.month}/{d.day}"


def money(v):
    try:
        return float(str(v).replace("$", "").strip() or 0)
    except ValueError:
        return None


def load_json(p, default):
    return json.loads(p.read_text()) if p.exists() else default


# ---------------------------------------------------------------- ESPN
def fetch_espn():
    data = {"league": get(f"{BASE}?view=mTeam&view=mRoster&view=mSettings"),
            "draft": get(f"{BASE}?view=mDraftDetail"), "tx": [],
            # records, seeds and every matchup (live points too) for standings, playoffs and the ticker
            "sched": get(f"{BASE}?view=mTeam&view=mMatchupScore&view=mScoreboard&view=mStatus&view=mSettings")}
    seen = set()
    for n in range(0, 19):
        for t in get(f"{BASE}?view=mTransactions2&scoringPeriodId={n}").get("transactions", []):
            if t["id"] not in seen:
                seen.add(t["id"])
                data["tx"].append(t)
    rostered = {e["playerId"] for t in data["league"]["teams"] for e in t["roster"]["entries"]}
    want = sorted({it["playerId"] for t in data["tx"] for it in t.get("items") or []
                   if it["type"] == "TRADE" and it["playerId"] not in rostered})
    data["names"] = {}
    # every active NFL player, for spelling fixes ("Malik Wahsington")
    data["universe"] = [p["fullName"] for p in get(
        f"https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{SEASON}/players?view=players_wl",
        {"filterActive": {"value": True}, "limit": 2500, "sortPercOwned": {"sortPriority": 1, "sortAsc": False}})]
    if want:
        for p in get(f"https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{SEASON}/players?view=players_wl",
                     {"filterIds": {"value": want}}):
            data["names"][str(p["id"])] = p["fullName"]
    return data


def build_players(espn):
    """playerId -> {name, pos, pro} for everyone ESPN mentions on a roster."""
    P = {}
    for t in espn["league"]["teams"]:
        for e in t["roster"]["entries"]:
            p = e["playerPoolEntry"]["player"]
            P[p["id"]] = {"name": p["fullName"], "pos": POS.get(p["defaultPositionId"], "?"),
                          "pro": PRO.get(p.get("proTeamId", 0), "FA"),
                          # sitting in the team's fantasy IR slot (lineupSlotId 21)
                          "ir": e.get("lineupSlotId") == 21}
    return P


def events_by_player(espn):
    """Executed contract-relevant moves per player, oldest first."""
    ev = {}
    picks = {p["playerId"]: p for p in espn["draft"]["draftDetail"]["picks"]}
    for t in espn["tx"]:
        if t.get("status") != "EXECUTED" or t["type"] not in ("DRAFT", "WAIVER", "FREEAGENT", "TRADE_ACCEPT"):
            continue
        when = t.get("processDate") or t.get("proposedDate")
        for it in t.get("items") or []:
            kind = it["type"]
            if kind not in ("DRAFT", "ADD", "DROP", "TRADE"):
                continue
            src = {"DRAFT": "D", "WAIVER": "W", "FREEAGENT": "F", "TRADE_ACCEPT": "T"}[t["type"]]
            if kind == "DROP":
                src = "X"
            ev.setdefault(it["playerId"], []).append({
                "when": when, "kind": kind, "src": src, "bid": t.get("bidAmount", 0),
                "from": it.get("fromTeamId"), "to": it.get("toTeamId"), "tx": t["id"],
                "keeper": bool(picks.get(it["playerId"], {}).get("keeper")) if kind == "DRAFT" else False})
    for v in ev.values():
        v.sort(key=lambda e: (e["when"], {"DROP": 0, "DRAFT": 1, "ADD": 1, "TRADE": 2}[e["kind"]]))
    return ev


def espn_trades(espn, P):
    """Rebuild trades. ESPN's public view hides most trade details, but every
    player on a roster by trade carries an acquisitionDate equal to the trade's
    process time, and trade-accept records give the time and accepting team."""
    ev = {}
    def at(when):
        return ev.setdefault(when, {"when": when, "accepter": None, "recv": {}, "id": None})
    for t in espn["tx"]:
        if t["type"] != "TRADE_ACCEPT" or t.get("status") != "EXECUTED":
            continue
        e = at(t.get("processDate") or t["proposedDate"])
        e["accepter"], e["id"] = t.get("teamId"), t["id"]
        for it in t.get("items") or []:
            if it["type"] == "TRADE":
                nm = P.get(it["playerId"], {}).get("name") or espn.get("names", {}).get(str(it["playerId"])) or str(it["playerId"])
                e["recv"].setdefault(it["toTeamId"], set()).add(nm)
    for tm in espn["league"]["teams"]:
        for x in tm["roster"]["entries"]:
            if x["acquisitionType"] == "TRADE":
                e = at(x["acquisitionDate"])
                e["recv"].setdefault(tm["id"], set()).add(P[x["playerId"]]["name"])
                e["id"] = e["id"] or f"roster-{x['acquisitionDate']}"
    return sorted(ev.values(), key=lambda e: e["when"])


# ---------------------------------------------------------------- contracts
def build_roster(espn, P, base, ov, warn):
    ev = events_by_player(espn)
    keepers = {int(k): v for k, v in base["keepers"].items()}
    fix = {norm(k): v for k, v in ov.get("players", {}).items()}
    rows = []
    for t in espn["league"]["teams"]:
        tid = t["id"]
        for e in t["roster"]["entries"]:
            pid = e["playerId"]
            pl = P[pid]
            con = None
            traded26 = False
            for x in ev.get(pid, []):
                if x["kind"] == "DROP":
                    con, traded26 = None, False
                elif x["kind"] == "DRAFT":
                    con = {"how": "K" if x["keeper"] else "D", "bid": x["bid"], "team": x["to"], "date": x["when"]}
                    traded26 = False
                elif x["kind"] == "ADD":
                    con = {"how": x["src"], "bid": x["bid"], "team": x["to"], "date": x["when"]}
                    traded26 = False
                elif x["kind"] == "TRADE":
                    if con is None:
                        warn.append(f"**{pl['name']}** was traded to {TEAM_KEY[x['to']]} but no draft or pickup was found first; check his history.")
                    traded26 = True
            if con is None:
                warn.append(f"**{pl['name']}** ({TEAM_KEY[tid]}) is on a roster with no draft or pickup on record; left off until resolved (add an entry under \"players\" in overrides).")
                if norm(pl["name"]) not in fix:
                    continue
                con = {"how": "F", "bid": 0, "team": tid, "date": e.get("acquisitionDate", 0)}
            how = con["how"]
            bid = con["bid"] or 0
            if how == "K":
                k = keepers.get(pid)
                if not k:
                    warn.append(f"**{pl['name']}** was kept in the 2026 draft but isn't in baseline.json; using ESPN's keeper price ${bid}, which is deliberately off. Add his real base, start year and traded flag.")
                    k = {"base": bid, "start": SEASON, "traded": 0}
                b, start = k["base"], k["start"]
                sal = k.get("sal", b)
                traded = 1 if (k.get("traded") or traded26) else 0
                bid_out = 0
            else:
                if how == "D":
                    b = bid
                elif how == "W":
                    b = max(bid, WAIVER_MIN)
                else:
                    b = FA_PRICE
                start, sal, traded = SEASON, b, 1 if traded26 else 0
                bid_out = bid if how == "W" else 0
            by_trade = e["acquisitionType"] == "TRADE"
            if con["team"] != tid or by_trade:      # moved by trade since the contract began
                traded = 1
            f = fix.get(norm(pl["name"]))
            if f:                                   # a judgment call recorded in overrides.json
                b = f.get("base", b); sal = f.get("sal", sal); start = f.get("start", start)
                traded = f.get("traded", traded)
            acq_date = e["acquisitionDate"] if by_trade else con["date"]
            tag = how + ("T" if by_trade else "")
            rows.append([TEAM_KEY[tid], pl["name"], pl["pos"], sal, b, start, traded, tag, bid_out,
                         TEAM_KEY.get(con["team"], "?"), day(con["date"]), day(acq_date)])
    rows.sort(key=lambda r: (list(TEAM_KEY.values()).index(r[0]), -r[3], r[1]))
    return rows


# ---------------------------------------------------------------- trade log
def read_trade_log(path):
    if not path or not Path(path).exists():
        return None
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def team_id(name, espn, ov, warn, ctx):
    aliases = {norm(k): v for k, v in ov.get("team_aliases", {}).items()}
    n = norm(name)
    if n in aliases:
        v = aliases[n]
        return int(v["team"] if isinstance(v, dict) else v)
    best, score = None, 0
    for t in espn["league"]["teams"]:
        s = sim(name, t["name"])
        if s > score:
            best, score = t["id"], s
    if score < 0.85:
        warn.append(f"Trade Log {ctx}: team \"{name}\" doesn't clearly match an ESPN team (best guess {TEAM_KEY.get(best)} at {score:.0%}). Add it under \"team_aliases\" if that's right.")
        return None
    return best


def split_players(s):
    return [p.strip() for p in re.split(r"[,\n;]+", s or "") if p.strip()]


def find(name, names, cut=0.85):
    best = max(names, key=lambda q: sim(name, q), default=None)
    return best if best is not None and sim(name, best) >= cut else None


def match_trades(log, trades, espn, ov, warn, notes, prev_dtx):
    """Tie each Applied Trade Log row to an ESPN trade by the players that moved."""
    forced = ov.get("trade_matches", {})           # log timestamp -> ESPN trade time (ms) or id
    ignore = set(ov.get("ignore_log_rows", {}))
    used, matched = set(), []
    for i, r in enumerate(log):
        ts = (r.get("Timestamp") or "").strip()
        if (r.get("Status") or "").strip().lower() != "applied" or ts in ignore:
            continue
        ctx = f"row {i + 2} ({ts})"
        a = team_id(r.get("Team A", ""), espn, ov, warn, ctx)
        b = team_id(r.get("Team B", ""), espn, ov, warn, ctx)
        if a is None or b is None:
            continue
        a_sends, b_sends = split_players(r.get("A sends")), split_players(r.get("B sends"))
        a_cash, b_cash = money(r.get("A draft $")), money(r.get("B draft $"))
        if a_cash is None or b_cash is None:
            warn.append(f"Trade Log {ctx}: draft $ isn't a number ({r.get('A draft $')!r} / {r.get('B draft $')!r}).")
            continue
        other = (r.get("Picks / other") or "").strip()
        if other:
            notes.append(f"Trade Log {ctx} ({TEAM_KEY[a]} / {TEAM_KEY[b]}) lists picks/other: \"{other}\". Rookie picks aren't tracked on the site yet.")
        desc = f"{TEAM_KEY[a]} sends {', '.join(a_sends) or 'no players'}{f' + ${a_cash:g}' if a_cash else ''}; {TEAM_KEY[b]} sends {', '.join(b_sends) or 'no players'}{f' + ${b_cash:g}' if b_cash else ''}"
        best, best_hits, spelled = None, 0, []
        for t in trades:
            if t["id"] in used:
                continue
            if ts in forced and str(forced[ts]) not in (str(t["when"]), str(t["id"])):
                continue
            if t["accepter"] not in (None, a, b) or not set(t["recv"]) <= {a, b}:
                continue
            hits, bad, sp = 0, False, []
            for plist, to in ((a_sends, b), (b_sends, a)):
                for pn in plist:
                    got = find(pn, t["recv"].get(to, set()))
                    wrong = find(pn, t["recv"].get(a if to == b else b, set()))
                    if got:
                        hits += 1
                        if norm(got) != norm(pn):
                            sp.append(f"\"{pn}\" = {got}")
                    elif wrong:
                        bad = True
            if bad:
                continue
            if ts in forced or hits > best_hits:
                best, best_hits, spelled = t, hits, sp
                if ts in forced:
                    break
        if best is None or (best_hits == 0 and ts not in forced):
            # Nobody from this trade is still where it sent them, so ESPN can't
            # pin the date. Keep the date the site already had, if any.
            prev = [x for x in (prev_dtx or {}).get(TEAM_KEY[a], {}).get("tx", [])
                    if x[2] == TEAM_KEY[b] and abs(x[1] - (b_cash - a_cash)) < 0.01]
            when = prev[0][0] if prev else ts.split(" ")[0].rsplit("/", 1)[0].lstrip("0").replace("/0", "/")
            if a_cash or b_cash:
                notes.append(f"Trade Log {ctx} ({desc}): the players have all moved on since, so ESPN can't confirm it; trusted the Applied row, dated {when}{' (from the site)' if prev else ' (form date)'}.")
            matched.append({"ts": ts, "when": None, "label": when, "a": a, "b": b, "a_cash": a_cash, "b_cash": b_cash, "ga": b_sends, "gb": a_sends})
            continue
        used.add(best["id"])
        if spelled:
            notes.append(f"Trade Log {ctx}: read {', '.join(spelled)}.")
        extra = []
        for to, plist in ((b, a_sends), (a, b_sends)):
            for q in best["recv"].get(to, set()):
                if not find(q, plist):
                    extra.append(f"{q} to {TEAM_KEY[to]}")
        if extra and ts in ov.get("acknowledged", {}):
            notes.append(f"Trade Log {ctx}: ESPN also shows {', '.join(sorted(extra))} (acknowledged: {ov['acknowledged'][ts]['why'] if isinstance(ov['acknowledged'][ts], dict) else ov['acknowledged'][ts]}).")
        elif extra:
            warn.append(f"Trade Log {ctx} ({desc}): ESPN shows {', '.join(sorted(extra))} also moving in this trade ({day(best['when'])}), but the form doesn't list them. Contracts follow ESPN; check whether draft $ were left off too.")
        matched.append({"ts": ts, "when": best["when"], "label": day(best["when"], year=False), "a": a, "b": b,
                        "a_cash": a_cash, "b_cash": b_cash, "ga": b_sends, "gb": a_sends, "espn": best})
    for t in trades:
        if t["id"] not in used and t["recv"] and str(t["when"]) not in ov.get("acknowledged", {}):
            names = "; ".join(f"{TEAM_KEY[k]} got {', '.join(sorted(v))}" for k, v in t["recv"].items())
            warn.append(f"ESPN trade on {day(t['when'])} ({names}) has no Applied row in the Trade Log. If it included draft $, they're missing from Draft Budget.")
    return matched


def build_dtx(matched, base, prev_dtx, log_available, P_names):
    if not log_available:
        return prev_dtx                      # keep what's on the site rather than wiping it
    D = {k: {"carry": float(v), "tx": []} for k, v in base["carry"].items()}
    def canon(names, pool):
        return [find(n, pool, 0.8) or n for n in names]
    order = lambda m: m["when"] or 0
    for m in sorted(matched, key=order):
        net = m["b_cash"] - m["a_cash"]      # what team A gains
        if not net:
            continue
        a, b = TEAM_KEY[m["a"]], TEAM_KEY[m["b"]]
        pool = set(P_names)
        if m.get("espn"):
            for v in m["espn"]["recv"].values():
                pool |= v
        ga, gb = canon(m["ga"], pool), canon(m["gb"], pool)
        if m.get("espn"):                    # ESPN knows everyone who moved; the form can miss some
            ra, rb = m["espn"]["recv"].get(m["a"], set()), m["espn"]["recv"].get(m["b"], set())
            ga += sorted(n for n in ra if not find(n, ga))
            gb += sorted(n for n in rb if not find(n, gb))
        D[a]["tx"].append([m["label"], net, b, ga, gb])
        D[b]["tx"].append([m["label"], -net, a, gb, ga])
    # Keep what the site already knew about each trade (ESPN's public view and the
    # form can both miss players who have since moved on).
    for k, v in D.items():
        prev = (prev_dtx or {}).get(k, {}).get("tx", [])
        for i, x in enumerate(v["tx"]):
            old = next((y for y in prev if y[0] == x[0] and y[2] == x[2] and abs(y[1] - x[1]) < 0.01), None)
            if old:
                v["tx"][i] = [x[0], x[1], x[2], old[3] + [n for n in x[3] if not find(n, old[3])],
                              old[4] + [n for n in x[4] if not find(n, old[4])]]
    for v in D.values():
        v["tx"].sort(key=lambda x: tuple(int(n) for n in x[0].split("/")))
    return D


# ---------------------------------------------------------------- standings, playoffs, ticker
ROUNDS = ["Quarterfinals", "Semifinals", "Rumble Bowl"]
TICK_ROUND = ["QUARTERFINAL", "SEMIFINAL", "RUMBLE BOWL"]


def build_league(espn, now):
    """Standings (LG), regular-season results (GAMES), score ticker (TICK) and
    playoff bracket (PO) from ESPN. Returns (lg, games, tick, po, fails)."""
    s = espn["sched"]
    nreg = s["settings"]["scheduleSettings"]["matchupPeriodCount"]
    cur = s["status"]["currentMatchupPeriod"]
    fails = []

    def side(m, k):
        x = m.get(k)
        if not x:
            return None, 0.0
        final = m["winner"] != "UNDECIDED"
        pts = x.get("totalPoints", 0) if final else (x.get("totalPointsLive") or x.get("totalPoints") or 0)
        return TEAM_KEY[x["teamId"]], round(pts, 2)

    def game(m):
        """[a, a_pts, b, b_pts, state, winner]; a is the leader (or higher seed before kickoff)."""
        (a, x), (b, y) = side(m, "home"), side(m, "away")
        final = m["winner"] != "UNDECIDED"
        state = "final" if final else ("live" if x or y else "pre")
        w = (a if m["winner"] == "HOME" else b) if m["winner"] in ("HOME", "AWAY") else ""
        if (state == "pre" and seed.get(b, 99) < seed.get(a, 99)) or (state != "pre" and (y > x or w == b)):
            a, x, b, y = b, y, a, x
        return [a, x, b, y, state, w]

    # standings
    seed = {}
    lg_t = {}
    reg = [m for m in s["schedule"] if m["matchupPeriodId"] <= nreg]
    done_wks = sorted({m["matchupPeriodId"] for m in reg}
                      - {m["matchupPeriodId"] for m in reg if m["winner"] == "UNDECIDED"})
    reg_done = len(done_wks) == nreg
    for t in s["teams"]:
        k = TEAM_KEY[t["id"]]
        r = t["record"]["overall"]
        sd = t.get("playoffSeed") or t.get("currentProjectedRank") or 0
        seed[k] = sd
        rec = f"{r['wins']}-{r['losses']}" + (f"-{r['ties']}" if r["ties"] else "")
        if reg_done:
            st = "Clinched 1 seed" if sd == 1 else "Clinched bye" if sd == 2 else "Clinched playoffs" if sd <= 6 else "Eliminated"
        else:
            st = "Playoff spot" if sd <= 6 else "—"
        lg_t[k] = {"r": rec, "pf": round(r["pointsFor"], 2), "s": sd, "st": st}
    lg = {"t": lg_t, "wk": done_wks[-1] if done_wks else 0, "done": reg_done}

    # regular-season results, completed weeks only
    games = []
    for wk in done_wks:
        games.append([wk, [game(m)[:4] for m in reg if m["matchupPeriodId"] == wk]])

    # playoffs: winners bracket by round, consolation by week
    po = {"r": [], "c": []}
    for i in range(len(ROUNDS)):
        mp = nreg + 1 + i
        ms = [m for m in s["schedule"] if m["matchupPeriodId"] == mp]
        po["r"].append([game(m) for m in ms if m.get("playoffTierType") == "WINNERS_BRACKET" and m.get("away")])
        cg = [game(m) for m in ms if m.get("playoffTierType") not in ("WINNERS_BRACKET", "NONE") and m.get("away")]
        if cg:
            po["c"].append([mp, cg])

    # ticker: Tuesday and Wednesday show last week's finals; from Thursday morning's run
    # through Monday, this week's games, even before kickoff (Kody, Dec 23 2026).
    # A game that kicks off before Thursday brings the new week up early.
    def tick_for(mp):
        out = []
        for m in s["schedule"]:
            if m["matchupPeriodId"] != mp or not m.get("away"):
                continue
            g = game(m)
            if mp <= nreg:
                lab = f"WEEK {mp}"
            elif m.get("playoffTierType") == "WINNERS_BRACKET":
                lab = TICK_ROUND[min(mp - nreg - 1, 2)]
            else:
                continue  # playoffs: the ticker shows the winners bracket only, no consolation games
            out.append((g, lab))
        return out
    t = tick_for(cur)
    game_days = now.weekday() not in (1, 2)          # Central time; Tue = 1, Wed = 2
    if not (t and game_days) and not any(g[4] != "pre" for g, _ in t) and cur > 1:
        t = tick_for(cur - 1)
    tick = [[("FINAL · " if g[4] == "final" else "LIVE · " if g[4] == "live" else "UPCOMING · ") + lab,
             g[0], g[1], g[2], g[3]] for g, lab in t]

    # sanity
    if sorted(lg_t) != sorted(TEAM_KEY.values()):
        fails.append(f"ESPN standings list {len(lg_t)} teams, not the league's 12")
    tw = sum(t["record"]["overall"]["wins"] for t in s["teams"])
    tl = sum(t["record"]["overall"]["losses"] for t in s["teams"])
    if tw != tl or tw != 6 * len(done_wks):
        fails.append(f"standings don't add up: {tw} wins, {tl} losses over {len(done_wks)} finished weeks")
    if sorted(seed.values()) != list(range(1, 13)):
        fails.append(f"seeds aren't 1-12: {sorted(seed.values())}")
    if any(len(gs) != 6 for _, gs in games):
        fails.append("a finished regular-season week doesn't have 6 games")
    if not tick:
        fails.append("no games found for the score ticker")
    return lg, games, tick, po, fails


def diff_league(html, lg, games, tick, po):
    """Plain-language list of what changed in standings, results, ticker and bracket."""
    out = []
    old_lg = read_const(html, "LG")
    old_t = (old_lg or {}).get("t", {})
    for k, v in lg["t"].items():
        o = old_t.get(k)
        if o != v:
            out.append(f"~ {k}: " + (", ".join(f"{f} {o.get(f)}→{v[f]}" for f in v if o.get(f) != v[f]) if o else "new"))
    old_g = read_const(html, "GAMES") or []
    if len(games) != len(old_g):
        out.append(f"regular-season results: {len(old_g)} → {len(games)} weeks")
    elif games != old_g:
        out.append("regular-season scores changed for a finished week (check ESPN stat corrections)")
    if read_const(html, "TICK") != tick:
        out.append(f"score ticker: {tick[0][0] if tick else 'empty'}")
    if read_const(html, "PO") != po:
        out.append("playoff bracket updated")
    return out


# ---------------------------------------------------------------- team logos
def check_logos(espn, today):
    """Compare each team's ESPN logo address with the one the site's logo came
    from (sync/logos.json). Only reports: the images themselves need an ESPN
    sign-in, so Kody has them updated through the Claude app.
    Returns (new changes, changes already reported, notes, updated logos.json)."""
    state = load_json(SYNC / "logos.json", {})
    new, waiting, notes = [], [], []
    for t in espn["league"]["teams"]:
        k, url, name = TEAM_KEY[t["id"]], (t.get("logo") or "").strip(), t["name"].strip()
        s = state.get(k)
        if not url or s is None:
            notes.append(f"{name} ({k}): couldn't check the logo ({'none listed on ESPN' if not url else 'no entry in sync/logos.json'}).")
            continue
        if url == s["url"]:
            s.pop("pending", None); s.pop("since", None)     # never changed, or changed back
        elif s.get("keep"):                                  # site logo doesn't follow ESPN: say so once
            new.append(f"**{name}** ({k}) changed its ESPN logo: {url} . No action needed: the site keeps the logo Kody provided.")
            s["url"] = url
        elif url == s.get("pending"):
            waiting.append(f"**{name}** ({k}), changed {s['since']}: {url}")
        else:
            new.append(f"**{name}** ({k}) changed its ESPN logo: {url} . The site still shows the old one.")
            s["pending"], s["since"] = url, today
    return new, waiting, notes, state


# ---------------------------------------------------------------- index.html
def js_line(name, value):
    return f"const {name}={json.dumps(value, ensure_ascii=False, separators=(',', ':'))};"


def read_const(html, name):
    m = re.search(rf"^const {name}=(.*);$", html, re.M)
    return json.loads(m.group(1)) if m else None


def replace_const(html, name, value):
    new, n = re.subn(rf"^const {name}=.*;$", lambda _: js_line(name, value), html, count=1, flags=re.M)
    if n != 1:
        raise SystemExit(f"could not find `const {name}=` line in index.html")
    return new


def diff_rosters(old, new):
    key = lambda r: (r[0], norm(r[1]))
    o, n = {key(r): r for r in old or []}, {key(r): r for r in new}
    lines = []
    for k in sorted(set(n) - set(o)):
        r = n[k]; lines.append(f"+ {r[1]} ({r[2]}) to {r[0]}, ${r[3]} thru {r[5] + 2 + r[6]} [{r[7]}]")
    for k in sorted(set(o) - set(n)):
        r = o[k]; lines.append(f"- {r[1]} off {r[0]}")
    for k in sorted(set(o) & set(n)):
        a, b = o[k], n[k]
        if a != b:
            ch = [f"{lbl} {x}→{y}" for lbl, x, y in zip(["team", "name", "pos", "sal", "base", "start", "traded", "how", "bid", "src", "srcDate", "acqDate"], a, b) if x != y]
            lines.append(f"~ {b[1]} ({b[0]}): {', '.join(ch)}")
    return lines


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trade-log", help="CSV export of the Trade Log tab")
    ap.add_argument("--write", action="store_true", help="update index.html")
    ap.add_argument("--force", action="store_true", help="write even if sanity checks fail (after review)")
    ap.add_argument("--espn-cache", help="read/write raw ESPN data here (for testing)")
    args = ap.parse_args()

    base = load_json(SYNC / "baseline.json", None)
    if base is None:
        raise SystemExit("sync/baseline.json is missing")
    ov = load_json(SYNC / "overrides.json", {})
    if args.espn_cache and Path(args.espn_cache).exists():
        espn = json.loads(Path(args.espn_cache).read_text())
    else:
        espn = fetch_espn()
        if args.espn_cache:
            Path(args.espn_cache).write_text(json.dumps(espn))

    warn, notes = [], []
    P = build_players(espn)
    ros = build_roster(espn, P, base, ov, warn)
    ir = sorted({p["name"] for p in P.values() if p["ir"]})
    nfl = {r[1]: P_pro for r in ros for P_pro in [next((p["pro"] for p in P.values() if p["name"] == r[1]), "FA")]}

    html = (ROOT / "index.html").read_text()
    old_ros, old_dtx = read_const(html, "ROS"), read_const(html, "DTX")

    log = read_trade_log(args.trade_log)
    trades = espn_trades(espn, P)
    if log is None:
        warn.append("No Trade Log export was given, so draft-dollar trades were NOT checked; Draft Budget left as it was.")
        matched = []
    else:
        matched = match_trades(log, trades, espn, ov, warn, notes, old_dtx)
    dtx = build_dtx(matched, base, old_dtx, log is not None, [p["name"] for p in P.values()] + list(espn.get("names", {}).values()) + espn.get("universe", []))

    changes = diff_rosters(old_ros, ros)
    dtx_changed = json.dumps(dtx, sort_keys=True) != json.dumps(old_dtx, sort_keys=True)
    now = datetime.now(CT)
    sync_at = f"{now.strftime('%b')} {now.day}, {now.year} · {now.strftime('%I:%M %p').lstrip('0')} CT"
    lg, games, tick, po, lfails = build_league(espn, now)
    lchanges = diff_league(html, lg, games, tick, po)

    lnew, lwait, lnotes, lstate = check_logos(espn, f"{now.month}/{now.day}/{now.strftime('%y')}")

    rep = [f"# Roster sync report — {now.strftime('%Y-%m-%d %H:%M')} CT", "",
           f"ESPN: {len(ros)} rostered players ({len(ir)} in IR slots), {len(trades)} trades. "
           f"Trade Log: {'not provided' if log is None else f'{len(matched)} Applied rows matched'}.", "",
           f"## Needs review ({len(warn)})", ""] + ([f"- {w}" for w in warn] or ["- Nothing. All clear."]) + \
          ["", f"## Notes ({len(notes)})", ""] + ([f"- {n}" for n in notes] or ["- None."]) + \
          ["", f"## Roster changes vs. the site ({len(changes)})", ""] + ([f"    {c}" for c in changes] or ["- None."]) + \
          ["", f"## Draft Budget changed: {'yes' if dtx_changed else 'no'}", ""] + \
          [f"## Standings, playoffs and scores ({len(lchanges)})", "",
           f"Regular season: {lg['wk']} of {espn['sched']['settings']['scheduleSettings']['matchupPeriodCount']} weeks final. Ticker: {tick[0][0] if tick else 'empty'}.", ""] + \
          ([f"- {c}" for c in lchanges] or ["- No change."]) + \
          ["", f"## Team logos: {len(lnew)} new change(s), {len(lwait)} waiting to be updated", ""] + \
          ([f"- NEW: {c}" for c in lnew] + [f"- Still waiting: {c}" for c in lwait] + [f"- {c}" for c in lnotes]
           or ["- No change."]) + [""]
    (SYNC / "report.md").write_text("\n".join(rep) + "\n")

    # Hard sanity checks: refuse to write if the data looks broken.
    fails = list(lfails)
    counts = {}
    for r in ros:
        counts[r[0]] = counts.get(r[0], 0) + 1
    if not 180 <= len(ros) <= 240:
        fails.append(f"{len(ros)} rostered players (expected 180-240)")
    fails += [f"{k} has {v} players" for k, v in counts.items() if not 14 <= v <= 20]
    real = [c for c in changes if not re.fullmatch(r"~ .*: (srcDate|acqDate)[^,]*(, acqDate [^,]*)?", c)]
    if len(real) > 25:
        fails.append(f"{len(real)} roster changes in one run (more than 25)")
    if fails:
        rep.append("## Sanity checks FAILED (index.html not written)")
        rep += [f"- {f}" for f in fails]
        (SYNC / "report.md").write_text("\n".join(rep) + "\n")
    if args.write and fails and not args.force:
        print("\n".join(rep))
        raise SystemExit("sanity checks failed; not writing. Review, then rerun with --force if it's right.")
    if args.write:
        # always written: the "Updated" line on the site shows when the sync last ran
        html = replace_const(html, "ROS", ros)
        html = replace_const(html, "NFL", nfl)
        html = replace_const(html, "IR", ir)
        html = replace_const(html, "DTX", dtx)
        html = replace_const(html, "LG", lg)
        html = replace_const(html, "GAMES", games)
        html = replace_const(html, "TICK", tick)
        html = replace_const(html, "PO", po)
        html, n = re.subn(r"SYNC_AT='[^']*'", f"SYNC_AT='{sync_at}'", html, count=1)
        if n != 1:
            raise SystemExit("could not find SYNC_AT in index.html")
        (ROOT / "index.html").write_text(html)
        (SYNC / "logos.json").write_text(json.dumps(lstate, indent=1) + "\n")
    print("\n".join(rep))
    print(f"\nRESULT changes={len(changes)} dtx_changed={dtx_changed} league_changes={len(lchanges)} logo_changes={len(lnew)} logos_waiting={len(lwait)} warnings={len(warn)} wrote={bool(args.write)}")


if __name__ == "__main__":
    main()
