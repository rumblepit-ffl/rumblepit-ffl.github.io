# LEGACY: Rumble Report PDF build template (Week 7, 2026 edition design).
# Since Dec 18 2026 editions are written as web pages from edition-template.html instead.
# Kept for reference and in case a PDF is ever wanted again.
#
# Each week: copy this file, replace the copy blocks (BIG, TRADE, TOP5, AWARDS, RUNNER,
# BENCH, GAMES, STAND, OUTLOOK, ONDECK) and the week number in the HTML strings.
# Weeks 13-14 swap Standings & Outlook for a Playoff Race section (see instructions.md).
#
# Needs ./logos/<key>.jpg (168px square center-crops of the team logos, JPEG on white;
# the site's img/*.jpg work) and ./logos/masthead.png (img/rumblereport.png resized to 720px wide).
# Logo keys match img/: roosters tigersharks munson purpledrank striblingwarriors moneymakers
# concepcion gingersnaps gronkypunch yakkum packers. Chase Me If You Cam uses the inline helmet SVG.
# If TRADE is empty (no trade that week), skip the Breaking section.
# Fonts: TeX Gyre Heros / TeX Gyre Heros Cn (apt: fonts-texgyre). Render: pip install playwright.

import base64, json
from playwright.sync_api import sync_playwright

def b64(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, 'rb').read()).decode()

HELMET = '''<svg viewBox="0 0 64 64" width="36" height="36" aria-hidden="true"><g stroke="#00335F" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M5 40 C3 22 15 8 33 8 C47 8 56 17 56 28 L55 33 C51 32 47 33 44 35 L39 40 L36 47 C35 49 33 50 31 50 L15 50 L10 52 L7 48 Z" fill="#FCBA02"/><path d="M17 15 C25 11 35 10 45 14" fill="none" stroke="#fff" stroke-width="2.4"/><circle cx="31" cy="41" r="3.2" fill="#00335F"/></g><g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M46 32 L61 32 L61 52 C61 54 60 55 58 55 L47 55 C43 55 40 51 39 46 M37 42 L61 42 M48 32 L45 55" stroke="#00335F" stroke-width="5"/><path d="M46 32 L61 32 L61 52 C61 54 60 55 58 55 L47 55 C43 55 40 51 39 46 M37 42 L61 42 M48 32 L45 55" stroke="#fff" stroke-width="2.6"/><rect x="44" y="29" width="5" height="6" rx="1" fill="#fff" stroke="#00335F" stroke-width="1.5"/></g></svg>'''

T = {  # key: (team name, owner, logo key)
 'pico': ('Chase Me If You Cam', 'Pico', None),
 'kody': ('Roosters', 'Kody', 'roosters'),
 'marcus': ('Sandy Tiger Sharks', 'Marcus', 'tigersharks'),
 'dave': ('Munson', 'Dave', 'munson'),
 'kevin': ('Purple Drank', 'Kevin', 'purpledrank'),
 'craig': ('Stribling Warriors', 'Craig', 'striblingwarriors'),
 'watson': ('MoneyMakers', 'Watson', 'moneymakers'),
 'jeff': ('Emmaculate Concepcion', 'Jeff', 'concepcion'),
 'brian': ('Ginger Snaps', 'Brian', 'gingersnaps'),
 'josh': ('gronky punch', 'Josh', 'gronkypunch'),
 'darren': ('Yakkum', 'Darren', 'yakkum'),
 'joe': ('1-2-3 Packers', 'Joe', 'packers'),   # was Tittsburgh Feelers / 'feelers' in Week 7
}
LOGO = {k: b64(f'logos/{v[2]}.jpg', 'image/jpeg') for k, v in T.items() if v[2]}

def badge(k, size, dim=False):
    op = 'opacity:.6;' if dim else ''
    if LOGO.get(k):
        return f'<img class="badge" src="{LOGO[k]}" style="width:{size}px;height:{size}px;{op}">'
    s = int(size * .86)
    return (f'<span class="badge helmet" style="width:{size}px;height:{size}px;{op}">'
            + HELMET.replace('width="36" height="36"', f'width="{s}" height="{s}"') + '</span>')

# ---------------------------------------------------------------- copy (Week 7 example)
BIG = dict(
 tag='Monday Night',
 head='You Can Call It a Comeback',
 body=[
  "Sunday night, Brian had every reason to feel good. Joe Burrow had just thrown four second-half touchdowns in Baltimore and dropped 39.8 on the Feelers, the biggest game anyone had all week. Brian's lineup was perfect. He was up 21.89, and Joe had one card left to play: Dak Prescott, in Philadelphia, under the Monday night lights.",
  "Dak covered it and then some. He threw three touchdowns, two of them to CeeDee Lamb, and turned a road game against the Eagles into a 38-21 runaway. By the final whistle he had 31.4, the Feelers had 150.31, the best score in the league, and Brian had spent an entire evening watching a game he didn't have a single player in decide his week. He scored 140.80 and lost. That one's going to sting for a while.",
 ],
 stats=[('21.89', "Joe's deficit heading into Monday"), ('31.4', "Dak's Monday night"),
        ('39.8', "Burrow's points, in a loss"), ('150.31', "Joe's final, the week's best")],
)

TRADE = dict(
 when='TUE OCT 20 · 3:46 PM',
 head='Darren Works the Phones',
 sides=[('darren', 'Yakkum gets', ["Ja'Marr Chase", 'Rhamondre Stevenson', 'Jordan Love', 'Luther Burden III', '$5 from Pico']),
        ('pico', 'Chase Me If You Cam gets', ['Mike Evans', 'Christian Watson', 'Jacoby Brissett']),
        ('dave', 'Munson gets', ['David Montgomery', '$20 from Yakkum'])],
 side2=('WED OCT 21 · 4:29 PM', [('kevin', 'Purple Drank gets', ['Malik Willis']), ('darren', 'Yakkum gets', ['$12'])]),
 body=[
  "Darren spent Tuesday doing what most of us only threaten to do in the group chat. He pried Ja'Marr Chase and Rhamondre Stevenson loose from Pico, took Jordan Love and Luther Burden from Dave, and paid a net $15 for all of it. Burden went for 130 yards and a touchdown two days later. Pico, sitting at 1-6, paid $5 for the privilege of receiving Mike Evans, who has a sore Achilles and a bye coming, so he can't help until Week 9. Dave got David Montgomery, who didn't play this week, and $20. Then Darren flipped Malik Willis to Kevin for $12, and Willis scored 32.1 that same Sunday. Darren will live.",
 ],
)

TOP5 = [('Joe Burrow', 'QB · CIN', 'brian', 39.80, ''), ('Tony Pollard', 'RB · TEN', 'kody', 35.35, 'bench'),
        ('Jaxon Smith-Njigba', 'WR · SEA', 'joe', 34.00, ''), ('Drake Maye', 'QB · NE', 'darren', 32.65, ''),
        ('Malik Willis', 'QB · MIA', 'kevin', 32.10, '')]

AWARDS = [
 dict(n=1, label='Player of the Week', name='Jaxon Smith-Njigba', meta='WR · SEA · Tittsburgh Feelers · Joe',
  body=["Kansas City scored three points in Seattle. Smith-Njigba had 150 receiving yards and a touchdown by himself, which tells you who won that afternoon. Darnold threw for 257, and more than half of it went to one guy, so there's no mystery about where the ball goes in this offense. He's a WR1 every week. Put him in the lineup and leave him alone."],
  stats=[('34.0', 'PTS'), ('9', 'REC'), ('150', 'YDS'), ('W', 'RESULT')]),
 dict(n=2, label='Bust of the Week', name='Bryce Young', meta='QB · CAR · gronky punch · Josh',
  body=["Josh had to pick between Bryce Young and Cam Ward for his OP spot. He picked Young, and it didn't matter, because the two of them scored 10.6 points combined. Young threw two interceptions, Carolina gave the ball away four times, and Tampa Bay won 43-13. He was projected for 22.58 and scored 5.05, the worst miss of any starter in the league.",
        "Brock Purdy threw two picks of his own in Atlanta, so Josh got 17.95 points out of his two quarterbacks and lost by 8.33. Young is a matchup start until Carolina stops handing the ball to the other team, and those matchups are hard to find."],
  stats=[('5.05', 'PTS'), ('22.58', 'PROJ'), ('2', 'INT'), ('L', 'RESULT')]),
 dict(n=3, label='The Mis-Manager of the Week', name='Kody', meta='Roosters · Kody',
  body=["Tony Pollard ran for 129 yards and three touchdowns on Sunday, and all 35.35 points sat on Kody's bench. Starting at OP instead was Kendre Miller, who scored 4.16. Pollard over Miller nets +31.19, the biggest single mistake anybody made all week.",
        "Kody won by 6.94 anyway, thanks to Amon-Ra's 153 yards and an opponent whose quarterback was on bye (see: runner-up). The Roosters are 6-1 and lead the league in points, and this week their best player never left the bench. Kody won despite himself, and he'll take it."],
  stats=[('123.47', 'ACTUAL'), ('154.66', 'OPTIMAL'), ('31.19', 'LEFT'), ('W', 'RESULT')]),
 dict(n=4, label='The Big Brain Strategy Award', name='Kevin', meta='Purple Drank · Kevin · started QB Malik Willis (MIA)',
  body=["With Allen and Herbert both on bye, Kevin paid Darren $12 on Wednesday for a quarterback projected to score 14.69. Willis threw for 208 yards and two touchdowns, ran for 37 yards and another score, and Miami beat the Jets 28-25 for its first win of the season.",
        "Kevin won by 27.48, and without Willis his QB slot is empty and he loses. That one move is the difference between 6-1 and 5-2, and it came from a player who'd been on the roster for four days. He's a bye-week and OP play for Kevin behind Allen and Herbert, but he runs enough to keep a floor, and that's a nice thing to have stashed."],
  stats=[('32.1', 'PTS'), ('3', 'TOTAL TD'), ('+32.1', 'VS. BYE QBS'), ('W', 'RESULT')]),
]

RUNNER = ("<b>Runner-up: Dave.</b> Washington had the week off, and Dave started Jayden Daniels at quarterback anyway. Daniels scored zero. Blake Corum scored 16.19 on Dave's bench, so moving Stroud to QB and putting Corum in gains 16.19 in a game Dave lost by 6.94. "
          "He finishes second only because Kody's mistake was nearly twice as big, and both of them happened in the same game.")

BENCH = [('Tony Pollard', 'kody', 35.35, "Sat behind Kendre Miller (see: Mis-Manager)."),
         ('Tee Higgins', 'darren', 31.81, 'Sat behind A.J. Brown, who scored 8.01.'),
         ('Geno Smith', 'marcus', 30.35, "Marcus started Tyler Huntley's 18.1 instead."),
         ('Luther Burden III', 'darren', 29.84, 'On the roster for two days before his 130-yard Thursday.'),
         ('Omar Cooper Jr.', 'joe', 26.47, 'A Thursday pickup who outscored Drake London.'),
         ('Buccaneers D/ST', 'jeff', 25.00, 'Jeff started the Panthers D/ST against them. It scored -2.')]

GAMES = [
 dict(w='joe', ws=150.31, l='brian', ls=140.80, tag='MONDAY COMEBACK',
  text="Joe trailed by 21.89 going into Monday with only Dak left, and Dak covered it with room to spare (see: Big Story). Brian's perfect lineup and Burrow's 39.8 deserved better than a loss to the week's high score.",
  potg='Dak Prescott, 31.40'),
 dict(w='kody', ws=123.47, l='dave', ls=116.53,
  text="Amon-Ra St. Brown caught nine balls for 153 yards, and Kody survived his own bench (see: Mis-Manager). Dave's QB slot did nothing (see: Mis-Manager runner-up).",
  potg='Amon-Ra St. Brown, 26.60'),
 dict(w='darren', ws=116.09, l='josh', ls=107.76, tag='GAME CHANGER',
  text="Darren started Stevenson two days after trading for him, and the 24.22 he scored was the difference. The next back on the bench, Seth McGowan, had 10.2. Josh's quarterbacks didn't hold up their end (see: Bust).",
  potg='Drake Maye, 32.65'),
 dict(w='kevin', ws=115.81, l='craig', ls=88.33,
  text="Willis carried the QB spot (see: Big Brain), and Jameson Williams caught both of Goff's touchdowns for 28.02. Penix threw three TDs for Craig and Gordon ran for 103, but Xavier Worthy's 1.78 and a 2-point Rams defense dragged Stribling to the week's lowest score.",
  potg='Jameson Williams, 28.02'),
 dict(w='marcus', ws=140.96, l='pico', ls=107.71,
  text="Zay Flowers had 8 catches for 137 yards and a TD with Tyler Huntley at quarterback, and Caleb Williams added 29.2. Marcus posted the week's second-best score with Geno's 30.35 on his bench. Pico started Mike Evans after the 49ers had already ruled him out, which didn't help.",
  potg='Zay Flowers, 30.03'),
 dict(w='jeff', ws=126.67, l='watson', ls=88.73,
  text="Bo Nix ran 62 yards for one touchdown and threw for another. Jeff started the Panthers defense in the game the Buccaneers scored 43, with the Buccaneers defense on his bench, and still won by 38. Mahomes scored 5.65 for Watson in a game where Kansas City never reached the red zone, a first in his career.",
  potg='Bo Nix, 30.40'),
]

STAND = [(1,'kody','6-1',984.50),(2,'kevin','6-1',887.76),(3,'darren','5-2',941.41),
         (4,'joe','4-3',971.77),(5,'brian','4-3',890.20),(6,'josh','4-3',887.60),
         (7,'watson','4-3',795.64),(8,'marcus','3-4',908.15),(9,'jeff','3-4',789.14),
         (10,'pico','1-6',816.44),(11,'dave','1-6',812.84),(12,'craig','1-6',672.68)]
OUTLOOK = ("Kody and Kevin are tied at 6-1. The Roosters lead the league in points. Purple Drank is sixth, but only one team has had fewer points scored against it, so Kevin keeps catching opponents on their bad weeks. "
           "Darren's 5-2 team got a lot scarier on Tuesday. Joe is stuck at 4-3 despite the second-most points in the league, because nobody has had more points dropped on them. "
           "At the bottom, Pico, Dave and Craig are all 1-6, and Craig is 116 points behind the next-closest team.")

ONDECK = [('joe','4-3','darren','5-2', "This week's top scorer gets the first crack at Darren's rebuilt roster."),
          ('kody','6-1','pico','1-6',None),('brian','4-3','kevin','6-1',None),('marcus','3-4','jeff','3-4',None),
          ('craig','1-6','josh','4-3',None),('dave','1-6','watson','4-3',None)]

# ---------------------------------------------------------------- html
def stat_row(stats):
    cells = ''
    for v, l in stats:
        cls = 'win' if v == 'W' else 'loss' if v == 'L' else ''
        cells += f'<div class="sc"><div class="sv {cls}">{v}</div><div class="sl">{l}</div></div>'
    return f'<div class="srow">{cells}</div>'

def team_line(k, score, won, size=42):
    name, owner, _ = T[k]
    chip = '<span class="chip w">W</span>' if won else '<span class="chip l">L</span>'
    return (f'<div class="tl {"" if won else "lost"}">{badge(k, size, not won)}<div class="tn"><div class="tname">{name}</div>'
            f'<div class="own">{owner}</div></div><div class="ts">{score:.2f}</div>{chip}</div>')

h = []
h.append(f'''<div class="topbar"><span>THE RUMBLEPIT · FANTASY FOOTBALL</span><span class="wk">WEEK 7</span></div>
<header><img class="mast" src="{b64('logos/masthead.png','image/png')}"><div class="sub">Week 7 Recap • Week 8 On Deck</div></header>''')

# Big story
h.append(f'''<section><div class="kicker">1 · The Big Story</div><div class="tag">{BIG["tag"]}</div><h1>{BIG["head"]}</h1>
{''.join(f"<p>{p}</p>" for p in BIG["body"])}
<div class="grid">{''.join(f'<div class="gc"><div class="gv">{v}</div><div class="gl">{l}</div></div>' for v,l in BIG["stats"])}</div></section>''')

# Breaking
def swap(sides):
    out = '<div class="swap">'
    for i, (k, lab, items) in enumerate(sides):
        if i: out += '<div class="arrow">⇄</div>'
        out += f'<div class="sp"><div class="sph">{badge(k,18)}<span>{lab}</span></div><ul>{"".join(f"<li>{x}</li>" for x in items)}</ul></div>'
    return out + '</div>'
if TRADE:
    h.append(f'''<section class="breaking"><div class="bhead"><span class="bchip">BREAKING</span><span>TRADE WIRE · {TRADE["when"]}</span></div>
<div class="bbody"><h2>{TRADE["head"]}</h2>{swap(TRADE["sides"])}
<div class="sublabel">{TRADE["side2"][0]}</div>{swap(TRADE["side2"][1])}
{''.join(f"<p>{p}</p>" for p in TRADE["body"])}</div></section>''')

# Top 5
rows = ''.join(f'<tr><td class="rk">{i}</td><td><b>{n}</b> <span class="mut">{pos}</span><div class="mut sm">{T[k][0]} · {T[k][1]}{" · bench" if b else ""}</div></td><td class="num">{p:.2f}</td></tr>' for i,(n,pos,k,p,b) in enumerate(TOP5,1))
h.append(f'<section><div class="kicker">Leaderboard</div><h3 class="sh">Week 7&#8217;s Top Five Scorers</h3><table class="t5">{rows}</table></section>')

# Awards
aw = '<section><div class="kicker">2 · Weekly Highlights &amp; Awards</div>'
for a in AWARDS:
    cls = 'award bb' if a['n'] == 4 else 'award'
    aw += f'''<div class="{cls}"><div class="anum">{a["n"]}</div><div class="alab">{a["label"]}</div><h2>{a["name"]}</h2><div class="meta">{a["meta"]}</div>
{''.join(f"<p>{p}</p>" for p in a["body"])}{stat_row(a["stats"])}</div>'''
    if a['n'] == 3:
        aw += f'<div class="runner">{RUNNER}</div>'
        aw += '<div class="bench"><div class="bt">Bench Mob</div><div class="bsub">The week\'s best scores that didn\'t count</div>'
        aw += ''.join(f'<div class="brow">{badge(k,24)}<div class="bx"><b>{n}</b> <span class="mut">· {T[k][1]}</span><div class="sm">{note}</div></div><div class="num">{p:.2f}</div></div>' for n,k,p,note in BENCH)
        aw += '</div>'
h.append(aw + '</section>')

# Games
gs = '<section><div class="kicker">3 · Game Summaries</div>'
for g in GAMES:
    tag = f'<div class="gtag">{g["tag"]}</div>' if g.get('tag') else ''
    cls = 'game mon' if g.get('tag') == 'MONDAY COMEBACK' else 'game'
    gs += f'''<div class="{cls}">{tag}{team_line(g["w"],g["ws"],True)}{team_line(g["l"],g["ls"],False)}
<p>{g["text"]}</p><div class="potg"><span>PLAYER OF THE GAME</span> {g["potg"]}</div></div>'''
h.append(gs + '</section>')

# Standings
tr = ''.join(f'<tr class="{"top" if i<=2 else ""}"><td class="rk">{i}</td><td><div class="stn">{badge(k,24)}<div><b>{T[k][0]}</b><div class="mut sm">{T[k][1]}</div></div></div></td><td class="num">{rec}</td><td class="num">{pf:.2f}</td></tr>' for i,k,rec,pf in STAND)
h.append(f'''<section><div class="kicker">4 · Standings &amp; Outlook</div><p>{OUTLOOK}</p>
<table class="st"><thead><tr><th>#</th><th>Team</th><th>W-L</th><th>PF</th></tr></thead><tbody>{tr}</tbody></table></section>''')

# On deck
od = '<section><div class="kicker">5 · Next Week: On Deck</div>'
for a, ar, b, br, why in ONDECK:
    cls = 'od gotw' if why else 'od'
    lab = f'<div class="gotwl">★ Game of the Week</div>' if why else ''
    od += f'''<div class="{cls}">{lab}<div class="odr"><div class="ods">{badge(a,38)}<div class="odn">{T[a][0]}</div><div class="mut sm">{ar}</div></div>
<div class="vs">vs</div><div class="ods">{badge(b,38)}<div class="odn">{T[b][0]}</div><div class="mut sm">{br}</div></div></div>{f'<p class="why">{why}</p>' if why else ''}</div>'''
h.append(od + '</section>')
h.append('<footer><span>THE RUMBLE REPORT</span><span>WEEK 7 · 2026</span></footer>')

CSS = '''
:root{--blue:#014A88;--dblue:#00335F;--gold:#FCBA02;--pgold:#FFF6D9;--ink:#16181D;--body:#2B2F36;--mut:#6A717C;--rule:#E3E6EA;--panel:#F5F7FA;--win:#1B7F3B;--loss:#B3261E}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:393px;background:#fff}
body{font-family:"TeX Gyre Heros",Helvetica,Arial,sans-serif;color:var(--body);font-size:14px;line-height:1.5}
.cn,h1,h2,h3,.kicker,.tag,.topbar,footer,.sv,.gv,.alab,.chip,.ts,.num,.anum,.gtag,.potg span,.bt,th,.gotwl,.vs,.sublabel,.bhead{font-family:"TeX Gyre Heros Cn","Arial Narrow",sans-serif}
.topbar{background:var(--dblue);color:#fff;font-size:11px;letter-spacing:.12em;font-weight:700;padding:8px 16px;display:flex;justify-content:space-between;align-items:center}
.wk{background:var(--gold);color:var(--dblue);padding:2px 8px;border-radius:3px}
header{text-align:center;padding:20px 16px 14px;border-bottom:1px solid var(--rule)}
.mast{width:340px;max-width:100%}
.sub{font-size:13px;color:var(--mut);margin-top:6px;letter-spacing:.02em}
section{padding:20px 16px;border-bottom:1px solid var(--rule)}
.kicker{color:var(--blue);font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;margin-bottom:8px}
.tag{display:inline-block;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:var(--dblue);border-bottom:2px solid var(--gold);margin-bottom:6px}
h1{font-size:34px;line-height:1.02;color:var(--ink);font-weight:700;margin-bottom:10px}
h2{font-size:24px;line-height:1.1;color:var(--ink);font-weight:700}
.sh{font-size:22px;color:var(--ink);margin-bottom:8px}
p{margin:8px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;background:var(--blue);border-radius:6px;margin-top:12px;overflow:hidden}
.gc{padding:12px;border:1px solid rgba(255,255,255,.12)}
.gv{color:var(--gold);font-size:28px;font-weight:700;line-height:1}
.gl{color:#fff;font-size:11.5px;margin-top:4px;line-height:1.3}
.breaking{border:1.5px solid var(--blue);margin:16px;padding:0;border-radius:6px;overflow:hidden}
.bhead{background:var(--blue);color:#fff;font-size:11.5px;letter-spacing:.1em;font-weight:700;padding:7px 12px;display:flex;gap:10px;align-items:center}
.bchip{background:var(--gold);color:var(--dblue);padding:1px 7px;border-radius:3px}
.bbody{padding:12px}
.bbody h2{text-transform:uppercase;font-size:23px;margin-bottom:10px}
.swap{display:flex;flex-direction:column;gap:4px}
.sp{background:var(--panel);border-radius:5px;padding:8px 10px}
.sph{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:700;color:var(--dblue);text-transform:uppercase;letter-spacing:.04em}
.sp ul{list-style:none;margin-top:4px;font-size:13.5px;color:var(--ink)}
.sp li{padding-left:24px}
.arrow{text-align:center;color:var(--blue);font-size:15px;line-height:1}
.sublabel{font-size:11.5px;font-weight:700;letter-spacing:.1em;color:var(--blue);margin:12px 0 6px}
.badge{border-radius:50%;object-fit:cover;flex:none;display:inline-block;border:1px solid var(--rule)}
.helmet{background:var(--blue);display:inline-flex;align-items:center;justify-content:center}
.t5{width:100%;border-collapse:collapse}
.t5 td{padding:7px 4px;border-bottom:1px solid var(--rule);vertical-align:middle}
.rk{color:var(--blue);font-weight:700;width:22px;font-family:"TeX Gyre Heros Cn",sans-serif;font-size:16px}
.num{text-align:right;font-weight:700;color:var(--ink);font-size:16px;white-space:nowrap}
.mut{color:var(--mut)}.sm{font-size:12px;line-height:1.35}
.award{position:relative;padding:14px 0 16px;border-bottom:1px solid var(--rule)}
.award:last-child{border-bottom:0}
.anum{position:absolute;right:0;top:6px;font-size:44px;font-weight:700;color:var(--rule);line-height:1}
.alab{font-size:12px;font-weight:700;color:var(--blue);letter-spacing:.1em;text-transform:uppercase;border-bottom:2px solid var(--gold);display:inline-block;margin-bottom:4px}
.meta{font-size:12px;color:var(--mut);margin:2px 0 4px}
.bb{background:var(--pgold);padding:14px 12px 16px;border-radius:6px;border-bottom:0;margin-top:14px}
.bb .anum{right:12px;color:#F1E2B0}
.srow{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);margin-top:10px}
.sc{text-align:center;padding:7px 2px;border-right:1px solid var(--rule)}.sc:last-child{border-right:0}
.sv{font-size:21px;font-weight:700;color:var(--blue);line-height:1.1}
.sv.win{color:var(--win)}.sv.loss{color:var(--loss)}
.sl{font-size:10px;color:var(--mut);letter-spacing:.06em;text-transform:uppercase}
.runner{border-left:4px solid var(--gold);background:var(--panel);padding:10px 12px;margin:12px 0;font-size:13.5px}
.bench{border:1px solid var(--rule);border-radius:6px;padding:10px 12px;margin:12px 0 4px}
.bt{font-size:18px;font-weight:700;color:var(--ink);text-transform:uppercase}
.bsub{font-size:12px;color:var(--mut);margin-bottom:4px}
.brow{display:flex;align-items:center;gap:8px;padding:7px 0;border-top:1px solid var(--rule)}
.bx{flex:1;font-size:13.5px;line-height:1.3}
.game{border:1px solid var(--rule);border-radius:6px;padding:10px 12px 12px;margin-bottom:12px;position:relative}
.game.mon{border:2px solid var(--blue)}
.gtag{display:inline-block;background:var(--gold);color:var(--dblue);font-size:11px;font-weight:700;letter-spacing:.1em;padding:2px 7px;border-radius:3px;margin-bottom:6px}
.tl{display:flex;align-items:center;gap:10px;padding:5px 0}
.tn{flex:1;min-width:0}
.tname{font-weight:700;color:var(--ink);font-size:15px;line-height:1.2}
.own{font-size:12px;color:var(--mut)}
.ts{font-size:22px;font-weight:700;color:var(--ink)}
.lost .ts,.lost .tname{color:var(--mut)}
.chip{font-size:11px;font-weight:700;width:22px;height:22px;border-radius:3px;display:inline-flex;align-items:center;justify-content:center}
.chip.w{background:var(--gold);color:var(--dblue)}.chip.l{background:var(--panel);color:var(--mut)}
.game p{font-size:13.5px;border-top:1px solid var(--rule);padding-top:8px}
.potg{font-size:13px;color:var(--ink);font-weight:700}
.potg span{color:var(--blue);font-size:11px;letter-spacing:.1em;margin-right:4px}
.st{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}
.st th{background:var(--blue);color:#fff;font-size:11.5px;letter-spacing:.06em;padding:7px 4px;text-align:right}
.st th:nth-child(2),.st th:first-child{text-align:left}
.st td{padding:6px 4px;border-bottom:1px solid var(--rule)}
.st .num{font-size:14px}
.st tbody tr:nth-child(even){background:var(--panel)}
.stn{display:flex;align-items:center;gap:7px;line-height:1.2}
.cap{font-size:11.5px;color:var(--mut);margin-top:6px}
.od{border:1px solid var(--rule);border-radius:6px;padding:10px;margin-bottom:10px}
.gotw{border:2.5px solid var(--gold);background:var(--pgold)}
.gotwl{font-size:13px;font-weight:700;color:var(--dblue);letter-spacing:.06em;text-transform:uppercase;margin-bottom:6px}
.odr{display:flex;align-items:flex-start;justify-content:space-between}
.ods{flex:1;text-align:center;display:flex;flex-direction:column;align-items:center;gap:3px}
.odn{font-weight:700;color:var(--ink);font-size:13.5px;line-height:1.2}
.vs{color:var(--mut);font-size:15px;font-weight:700;padding-top:10px}
.why{font-size:13px;text-align:center;margin:8px 0 0}
footer{background:var(--dblue);color:#fff;font-size:11.5px;letter-spacing:.12em;font-weight:700;padding:12px 16px;display:flex;justify-content:space-between}
'''

import os
html = f'<!doctype html><html><head><meta charset="utf-8"><title>The Rumble Report · Week 7</title><style>{CSS}</style></head><body>{"".join(h)}</body></html>'
open('rumblepit_wk7_recap.html', 'w').write(html)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 393, 'height': 800})
    pg.goto('file://' + os.path.abspath('rumblepit_wk7_recap.html'))
    pg.wait_for_timeout(400)
    H = pg.evaluate('Math.ceil(document.documentElement.scrollHeight)')
    W = pg.evaluate('document.documentElement.scrollWidth')
    print('height', H, 'scrollWidth', W)
    pg.pdf(path='RumbleReport_wk07.pdf', width='393px', height=f'{H+2}px', print_background=True,
           margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'})
    pg.set_viewport_size({'width': 393, 'height': H})
    pg.screenshot(path='preview.png', full_page=True)
    b.close()
