# Rumble Report lineup math: verifies starter totals, optimal lineups, single-swap flips,
# top scorers, bench and projection misses.
#
# Input wk.json: {teamId: {"t": total, "r": [[slot, name, pos, points, proj], ...]}}
# with slots QB RB WR TE OP K DST BE IR (see docs/espn-api.md to build it from ESPN).
# Each week: update WEEK, the games list (winner, loser) and the json filename.
# The league does not use all-play records; never report them.

import json, sys

WEEK = int(sys.argv[1]) if len(sys.argv) > 1 else 7
d = json.load(open(f'wk{WEEK}.json'))
names = {1: 'Pico (Chase Me)', 2: 'Kody (Roosters)', 3: 'Marcus (Sharks)', 4: 'Dave (Munson)', 5: 'Kevin (Purple Drank)',
         6: 'Craig (Stribling)', 7: 'Watson (MoneyMakers)', 8: 'Jeff (Concepcion)', 9: 'Brian (Ginger Snaps)',
         10: 'Josh (gronky)', 11: 'Darren (Yakkum)', 12: 'Joe (1-2-3 Packers)'}
games = [(5, 6), (2, 4), (11, 10), (3, 1), (12, 9), (8, 7)]  # (winner, loser) by ESPN team id; update weekly
START = ['QB', 'RB', 'WR', 'TE', 'OP', 'K', 'DST']
SLOTS = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'OP', 'K', 'DST']
elig = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'OP': {'QB', 'RB', 'WR', 'TE'}, 'K': {'K'}, 'DST': {'DST'}}


def optimal(roster):
    pool = [p for p in roster if p[0] != 'IR']
    best = (-1, None)

    def rec(i, used, total, picks):
        nonlocal best
        if i == len(SLOTS):
            if total > best[0]:
                best = (total, list(picks))
            return
        s = SLOTS[i]
        cands = [j for j, p in enumerate(pool) if j not in used and p[2] in elig[s]]
        if not cands:
            rec(i + 1, used, total, picks + [(s, None)])
            return
        for j in cands:
            rec(i + 1, used | {j}, total + pool[j][3], picks + [(s, pool[j])])
    rec(0, frozenset(), 0, [])
    return best


out = {}
for t, v in d.items():
    t = int(t)
    starters = [p for p in v['r'] if p[0] in START]
    s = round(sum(p[3] for p in starters), 2)
    opt, picks = optimal(v['r'])
    out[t] = dict(actual=v['t'], startsum=s, opt=round(opt, 2), gap=round(opt - v['t'], 2), picks=picks)
    print(f"{names[t]:24s} total {v['t']:7.2f} starters {s:7.2f} {'OK' if abs(s - v['t']) < .01 else 'MISMATCH'}  optimal {opt:7.2f} gap {opt - v['t']:6.2f}")
    print('   optimal:', ', '.join(f"{sl}:{p[1]} {p[3]}" for sl, p in picks if p))

print('\nGames:')
for w, l in games:
    m = d[str(w)]['t'] - d[str(l)]['t']
    print(f"{names[w]} {d[str(w)]['t']} def {names[l]} {d[str(l)]['t']} margin {m:.2f}; loser optimal {out[l]['opt']} "
          f"(would {'WIN' if out[l]['opt'] > d[str(w)]['t'] else 'still lose'}) ; winner optimal {out[w]['opt']}")

print('\nSingle-swap flips for losers:')
for w, l in games:
    need = d[str(w)]['t'] - d[str(l)]['t']
    r = d[str(l)]['r']
    st = [p for p in r if p[0] in START]
    be = [p for p in r if p[0] == 'BE']
    for b in be:
        for s in st:
            slot = s[0]
            if b[2] in elig[slot]:
                net = b[3] - s[3]
                if net > 0:
                    print(f"  {names[l]}: {b[1]} over {s[1]} ({slot}) nets +{net:.2f} {'FLIPS' if net > need else ''} (need {need:.2f})")

print('\nTop scorers (starters+bench):')
allp = [(p[3], p[1], p[2], names[int(t)], p[0], p[4]) for t, v in d.items() for p in v['r']]
for x in sorted(allp, reverse=True)[:10]:
    print('  ', x)
print('\nTop bench:')
for x in sorted([a for a in allp if a[4] == 'BE'], reverse=True)[:8]:
    print('  ', x)
print('\nStarters vs projection (worst):')
st = [(p[3] - p[4], p[1], p[2], names[int(t)], p[3], p[4]) for t, v in d.items() for p in v['r'] if p[0] in START]
for x in sorted(st)[:12]:
    print('  ', x)
print('\nStarters vs projection (best):')
for x in sorted(st, reverse=True)[:12]:
    print('  ', x)
