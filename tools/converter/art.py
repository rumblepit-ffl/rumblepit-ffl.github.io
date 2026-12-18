"""Semantic redesign renderer: reads the layout tree from conv.py and emits site-styled HTML
(no PDF fonts, sizes or positions; only content, structure and meaning).
Run from the repo root:  RR_PDF=<folder with w15.pdf> python3 tools/converter/art.py w15"""
import sys, os, re, html
sys.path.insert(0, os.path.dirname(__file__))
import conv
from conv import role, rows_of, media_bands, vov, Logos
conv.TREE_ONLY = True

LIG = {'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl'}
def clean(t):
    for a, b in LIG.items(): t = t.replace(a, b)
    return t
E = lambda s: html.escape(clean(s), quote=False)

SECTION = re.compile(r'(BIG STORY|HIGHLIGHTS|AWARDS|GAME SUMMAR|STANDINGS|PLAYOFF RACE|ON DECK|LEADERBOARD|TOP (FIVE )?SCORERS|STILL IN PLAY|BASICALLY OVER|ALREADY DECIDED|PLAYOFF SEEDS|PLAYOFF STAKES|TRADE WIRE|ALSO ON THE WIRE|OUTLOOK)', re.I)
AWARD = re.compile(r'^(PLAYER OF THE WEEK|BUST OF THE WEEK|(THE )?MIS-MANAGER OF THE WEEK|(THE )?BIG BRAIN)', re.I)
PALE = ('rgb(255,245,217)', 'rgb(255,246,217)', 'rgb(255,247,220)')

def is_lab(it):
    if it['t'] != 'seg': return False
    t = it['text']
    up = t.upper() == t and any(ch.isalpha() for ch in t)
    return up and it['sz'] <= 10.5 and (it['f'] in ('cn', 'b')) and it['c'] not in ('body', 'ink')

def tone(it):
    c = it['c']
    if c == 'green': return ' win'
    if c == 'red': return ' loss'
    if c in ('mut', 'mut2', 'mut3') and role(it) in ('h1', 'h2', 'h3', 'num', 'big'): return ' dim'
    return ''

def inner(it):
    runs = it.get('runs') or []
    if it.get('mixed') and len(runs) > 1:
        out = []
        for (f, sz, c), tx in runs:
            if f == 'cn' and sz < 11.5 and tx.upper() == tx: out.append(f'<span class="k">{E(tx)}</span>')
            elif c in ('mut', 'mut2', 'mut3'): out.append(f'<span class="m">{E(tx)}</span>')
            elif f in ('b', 'cn'): out.append(f'<b>{E(tx)}</b>')
            elif f == 'it': out.append(f'<i>{E(tx)}</i>')
            else: out.append(E(tx))
        return ' '.join(out)
    t = E(it['text'])
    if it['f'] == 'b' and role(it) in ('p', 'meta'): t = f'<b>{t}</b>'
    if it['f'] == 'it': t = f'<i>{t}</i>'
    return t

def numeric(t): return bool(re.fullmatch(r'[\s+\-−–#$TW L.,0-9%/:]+', t)) and any(ch.isdigit() for ch in t)

def chip(it):
    t = it['text'].strip()
    b = it['chip']
    if t in ('W', 'L'): return f'<span class="wl {"w" if t == "W" else "l"}">{t}</span>'
    v = 'tag'
    if b['f'] in ('blue', 'dblue'): v += ' dk'
    elif b['f'] in PALE or (b['f'] or '').startswith('rgb(2'): v += ' soft'
    elif not b['f'] or b['f'] == 'white': v += ' ghost'
    return f'<span class="{v}">{E(t)}</span>'

import numpy as np
from PIL import Image
IMG = os.environ.get('RR_IMG', 'img')
_canon = {}
def _vec(im):
    w, h = im.size; im = im.crop((int(w*.2), int(h*.2), int(w*.8), int(h*.8))).convert('L').resize((20, 20))
    a = np.asarray(im, float).ravel(); return (a-a.mean())/(a.std()+1e-6)
def canon(key):
    """map a logo crop from the PDF to the clean square team logo in img/"""
    if key == 'helmet': return 'img/helmet.jpg'
    if not _canon:
        for f in os.listdir(IMG):
            if f.endswith('.jpg') and f not in ('helmet.jpg', 'mns.jpg'): _canon[f] = _vec(Image.open(os.path.join(IMG, f)))
    a = _vec(Image.open(os.path.join(conv.OUT, 'logos', key + '.jpg')))
    sc = {f: float((a*b).mean()) for f, b in _canon.items()}
    f = max(sc, key=sc.get)
    return f'img/{f}' if sc[f] >= 0.5 else 'img/feelers.jpg'

def el(it):
    """inline element for one segment"""
    if it['t'] == 'img':
        src = canon(it['key'])
        big = it['x1'] - it['x0'] > 22
        return f'<img class="lg{" big" if big else ""}" src="{src}" alt="">'
    if it.get('chip'): return chip(it)
    r = role(it)
    if r == 'decor': return f'<span class="rk">{E(it["text"])}</span>'
    if is_lab(it): return f'<span class="k">{inner(it)}</span>'
    if r in ('num',) or (r in ('big', 'h1', 'h2', 'h3') and numeric(it['text'])):
        return f'<span class="n{tone(it)}">{inner(it)}</span>'
    if r in ('h1', 'big'): return f'<span class="t1{tone(it)}">{inner(it)}</span>'
    if r == 'h2': return f'<span class="t2{tone(it)}">{inner(it)}</span>'
    if r == 'h3': return f'<span class="t3{tone(it)}">{inner(it)}</span>'
    if r in ('meta',): return f'<span class="m">{inner(it)}</span>'
    if r == 'small': return f'<span class="s">{inner(it)}</span>'
    return f'<span>{inner(it)}</span>'

def para_block(lines):
    it = dict(lines[0])
    txt = ''
    for ln in lines:
        s = ln['text']
        txt = s if not txt else (txt + s if txt.endswith('-') and not txt.endswith(' -') else txt + ' ' + s)
    it['text'] = txt
    if any(len(l.get('runs') or []) > 1 for l in lines):
        runs = []
        for l in lines:
            for st, tx in (l.get('runs') or [((l['f'], l['sz'], l['c']), l['text'])]):
                if runs and runs[-1][0] == st: runs[-1][1] += ('' if runs[-1][1].endswith('-') else ' ') + tx
                else: runs.append([st, tx])
        it['runs'] = [tuple(r) for r in runs]; it['mixed'] = [1]
    else: it['mixed'] = []
    r = role(it)
    up = it['text'].upper() == it['text'] and len(it['text']) < 60
    if up and SECTION.search(it['text']) and r in ('h1', 'h2', 'h3', 'big', 'p', 'meta'): return dict(k='lab', text=it['text'], html='')
    if is_lab(it): return dict(k='lab', text=it['text'], html=f'<div class="k">{inner(it)}</div>', it=it)
    if r in ('h1', 'big') and not numeric(it['text']): return dict(k='h', html=f'<h2 class="t1{tone(it)}">{inner(it)}</h2>')
    if r == 'h2' and not numeric(it['text']): return dict(k='h', html=f'<h3 class="t2{tone(it)}">{inner(it)}</h3>')
    if r == 'h3' and not numeric(it['text']): return dict(k='h', html=f'<h4 class="t3{tone(it)}">{inner(it)}</h4>')
    if r == 'decor': return dict(k='rk', html=f'<span class="rk">{E(it["text"])}</span>')
    if r == 'meta': return dict(k='p', html=f'<p class="m">{inner(it)}</p>')
    if r == 'small': return dict(k='p', html=f'<p class="s">{inner(it)}</p>')
    if r in ('num', 'h1', 'h2', 'h3', 'big'): return dict(k='p', html=f'<p class="n{tone(it)}">{inner(it)}</p>')
    return dict(k='p', html=f'<p>{inner(it)}</p>')

def row_block(r, L, R, sub=None):
    # split into left / right at the first wide gap past the middle
    split = len(r)
    for i in range(1, len(r)):
        if r[i]['x0'] - r[i-1]['x1'] > 22 and r[i]['x0'] > L + 0.45*(R-L):
            split = i; break
    left, right = r[:split], r[split:]
    if len(left) == 1 and is_lab(left[0]) and not right:
        return dict(k='lab', text=left[0]['text'], html=f'<div class="k">{inner(left[0])}</div>', it=left[0])
    lh = ' '.join(el(x) for x in left)
    if sub:
        lead = ' '.join(el(x) for x in left[:-1])
        lh = (f'<span class="lead">{lead}</span>' if lead else '') + f'<span class="stk">{el(left[-1])}<span class="m sl">{inner(sub)}</span></span>'
    rh = ' '.join(el(x) for x in right)
    return dict(k='row', html=f'<div class="row"><div class="l">{lh}</div>{f"<div class=r>{rh}</div>" if rh else ""}</div>')

def cols_block(cols):
    cells = []
    for c in cols:
        lab = ' '.join(x['text'] for x in c[1:])
        v = c[0]
        cells.append(f'<div><b class="{"n" + tone(v) if not v.get("chip") else ""}">{chip(v) if v.get("chip") else inner(v)}</b>{f"<span>{E(lab)}</span>" if lab else ""}</div>')
    return dict(k='stats', html='<div class="stats" style="--n:%d">%s</div>' % (len(cols), ''.join(cells)))

def band_block(b, L, R):
    im = b['img']
    width = R - L
    right = [o for o in b['items'] if (o['x0'] > L + 0.6*width and (role(o) in ('num', 'h2', 'h3', 'h1', 'lab', 'big') or o.get('chip')))]
    mid = [o for o in b['items'] if o not in right]
    node = dict(x0=min(o['x0'] for o in mid) if mid else im['x1'], x1=(min(o['x0'] for o in right) if right else R), items=mid, kids=[])
    mh = ''.join(x['html'] for x in blocks(node))
    rh = ' '.join(el(o) for o in sorted(right, key=lambda o: (round(o['y0']/6), o['x0'])))
    lead = ' '.join(el(o) for o in b.get('lead', []))
    return dict(k='tm', html=f'<div class="tm">{f"<span class=lead>{lead}</span>" if lead else ""}{el(im)}<div class="tx">{mh}</div>{f"<div class=sc>{rh}</div>" if rh else ""}</div>')

def matchup(node):
    imgs = sorted([i for i in node['items'] if i['t'] == 'img'], key=lambda i: i['x0'])[:2]
    a, b = imgs
    others = [i for i in node['items'] if i not in imgs]
    col = {0: [], 1: []}; mid = []; rest = []
    ybot = max(a['y1'], b['y1'])
    for o in others:
        cx = (o['x0']+o['x1'])/2
        if o['y0'] < a['y0'] - 4: rest.append(o); continue
        if o['text'].strip().lower() == 'vs': mid.append(o); continue
        da, db = abs(cx-(a['x0']+a['x1'])/2), abs(cx-(b['x0']+b['x1'])/2)
        if min(da, db) < 60 and o['y0'] < ybot + 40 and len(o['text']) < 40: col[0 if da < db else 1].append(o)
        else: rest.append(o)
    def side(im, items):
        items = sorted(items, key=lambda o: o['y0'])
        return f'<div class="sd">{el(im)}' + ''.join(f'<div class="{"nm" if i == 0 else "m"}">{inner(o)}</div>' for i, o in enumerate(items)) + '</div>'
    top = [o for o in rest if o['y0'] < a['y0']]
    bot = [o for o in rest if o not in top]
    th = ''.join(x['html'] for x in blocks(dict(node, items=top, kids=[]))) if top else ''
    bh = ''.join(x['html'] for x in blocks(dict(node, items=bot, kids=[]))) if bot else ''
    return th + f'<div class="mu">{side(a, col[0])}<div class="vs">vs</div>{side(b, col[1])}</div>' + bh

def box_block(b):
    f, s = b['f'], b['s']
    if f in ('blue', 'dblue') or (f or '').startswith('rgb(0'): v = 'panel'
    elif f in PALE: v = 'hi'
    elif s == 'gold': v = 'gold'
    elif f and f != 'white': v = 'soft'
    else: v = 'card'
    txt = ' '.join(i.get('text', '') for i in b['items'])
    if 'MONDAY NIGHT' in txt.upper() and 'SWEAT' in txt.upper():
        b = dict(b, items=[i for i in b['items'] if i.get('text', '').replace(' ', '').upper() not in ('THE', 'MONDAYNIGHT', 'SWEAT', 'MONDAY', 'NIGHT')])
        v = 'panel mnsh'
    imgs = [i for i in b['items'] if i['t'] == 'img']
    if len(imgs) == 2 and vov(imgs[0], imgs[1]) > .5 and not b['kids'] and abs(imgs[0]['x0']-imgs[1]['x0']) > 80:
        inner_html = matchup(b)
    else:
        inner_html = ''.join(x['html'] for x in blocks(b))
    return dict(k='box', v=v, html=f'<div class="bx {v}">{inner_html}</div>')

def blocks(node):
    L, R = node['x0'], node['x1']
    items = node['items']
    bands, rest = media_bands(items, L, R)
    entries = [('row', r) for r in rows_of(rest)] + [('band', x) for x in bands]
    kids = sorted(node.get('kids', []), key=lambda k: (k['y0'], k['x0']))
    groups = []
    for k in kids:
        if groups and abs(groups[-1][0]['y0']-k['y0']) < 4 and k['x0'] >= groups[-1][-1]['x1']-2: groups[-1].append(k)
        else: groups.append([k])
    entries += [('kids', g) for g in groups]
    entries.sort(key=lambda e: e[1]['y0'] if e[0] == 'band' else min(i['y0'] for i in e[1]))
    out, para = [], None
    width = max(R-L, 1)
    def flush():
        nonlocal para
        if para: out.append(para_block(para))
        para = None
    i = 0
    while i < len(entries):
        kind, e = entries[i]
        if kind == 'band': flush(); out.append(band_block(e, L, R)); i += 1; continue
        if kind == 'kids':
            flush()
            if len(e) > 1:
                out.append(dict(k='grid', html=f'<div class="grid" style="--n:{len(e)}">' + ''.join(box_block(x)['html'] for x in e) + '</div>'))
            else: out.append(box_block(e[0]))
            i += 1; continue
        r = e
        if len(r) == 1 and r[0]['t'] == 'seg' and not r[0].get('chip') and role(r[0]) in ('p', 'meta', 'small', 'h1', 'h2', 'h3', 'big'):
            it = r[0]; pl = para[-1] if para else None
            if pl is not None:
                same = (pl['f'], pl['sz'], pl['c']) == (it['f'], it['sz'], it['c'])
                aligned = abs(pl['x0']-it['x0']) < 3 or abs((pl['x0']+pl['x1'])/2-(it['x0']+it['x1'])/2) < 4
                close = it['y0']-pl['y1'] < it['sz']*(0.75 if role(it) in ('p', 'meta', 'small') else 0.5)
                wrapped = pl['x1'] >= L + 0.6*width or pl['text'].endswith('-') or it['text'][:1].islower() or abs((pl['x0']+pl['x1'])/2-(it['x0']+it['x1'])/2) < 4
                if same and aligned and close and wrapped and not is_lab(it):
                    para.append(it); i += 1; continue
            flush(); para = [it]; i += 1; continue
        flush()
        segs_only = all(x['t'] == 'seg' for x in r)
        if len(r) >= 2 and segs_only and all(role(x) in ('num', 'lab', 'h3', 'h2', 'h1', 'big') or x['c'] in ('gold', 'green', 'red') or x.get('chip') for x in r) and not any(is_lab(x) and not numeric(x['text']) for x in r[:1]):
            cols = [[x] for x in r]; j = i + 1
            while j < len(entries) and entries[j][0] == 'row':
                nr = entries[j][1]
                if not all(x['t'] == 'seg' and x['sz'] <= 10 for x in nr): break
                ok, tgt = True, []
                for x in nr:
                    cx = (x['x0']+x['x1'])/2
                    best = min(range(len(cols)), key=lambda c: min(abs((cols[c][0]['x0']+cols[c][0]['x1'])/2-cx), abs(cols[c][0]['x0']-x['x0'])))
                    c0 = cols[best][0]
                    if not (abs((c0['x0']+c0['x1'])/2-cx) < 25 or abs(c0['x0']-x['x0']) < 4): ok = False
                    if x['y0'] - cols[best][-1]['y1'] > 1.6*x['sz']: ok = False
                    tgt.append(best)
                if not ok or len(set(tgt)) != len(tgt): break
                for x, c in zip(nr, tgt): cols[c].append(x)
                j += 1
            if j > i + 1:
                out.append(cols_block(cols)); i = j; continue
        # row followed by a sub-line under its second item (leaderboards, bench mob)
        sub = None
        if len(r) >= 2 and i + 1 < len(entries) and entries[i+1][0] == 'row':
            nr = entries[i+1][1]
            if len(nr) == 1 and nr[0]['t'] == 'seg' and role(nr[0]) in ('meta', 'small', 'p') and abs(nr[0]['x0'] - r[1]['x0']) < 4 and r[1]['x0'] > r[0]['x1']:
                sub = nr[0]
                left_end = next((k for k in range(1, len(r)) if r[k]['x0'] - r[k-1]['x1'] > 22 and r[k]['x0'] > L + 0.45*width), len(r))
                if left_end != 2: sub = None
        out.append(row_block(r, L, R, sub))
        i += 2 if sub else 1
    flush()
    return out

def assemble(bl, kind):
    """group root blocks into sections and award cards"""
    html_out, sec_open, card_open = [], False, False
    started = kind == 'mns'
    for b in bl:
        if not started and not (b['k'] == 'lab' and SECTION.search(b['text'])): continue
        started = True
        if b['k'] == 'lab' and SECTION.search(b['text']) and kind == 'rr' or (kind == 'mns' and b['k'] == 'lab'):
            if card_open: html_out.append('</div>'); card_open = False
            if sec_open: html_out.append('</section>')
            t = re.sub(r'^\s*\d+\s*·\s*', '', b['text']).strip().strip('"“”').title().replace('&Amp;', '&').replace("'S", "'s")
            html_out.append(f'<section class="rs"><h2 class="rh">{E(t)}</h2>'); sec_open = True
            continue
        if b['k'] == 'lab' and AWARD.search(b['text']):
            if card_open: html_out.append('</div>')
            html_out.append(f'<div class="aw"><div class="k">{E(b["text"])}</div>'); card_open = True
            continue
        if b['k'] in ('box', 'grid') and card_open and not b.get('v', '').startswith('panel'):
            html_out.append('</div>'); card_open = False
        if b['k'] == 'p' and re.fullmatch(r'<p class="[^"]*">\d</p>', b['html']):  # stray section numbers
            continue
        html_out.append(b['html'])
    if card_open: html_out.append('</div>')
    if sec_open: html_out.append('</section>')
    return ''.join(html_out)

SUBH = r"[A-Z0-9][A-Z0-9 .,'&!?:$#%/\u2019-]*"
def subheads(body):
    """small all-caps headings inside a section (THE BYE FLIP, BENCH MOB) -> <h4 class="sub-h">"""
    body = re.sub(r'<div class="row"><div class="l"><span>(' + SUBH + r')</span></div></div>', r'<h4 class="sub-h">\1</h4>', body)
    body = re.sub(r'<h4 class="t3">(' + SUBH + r')</h4>', r'<h4 class="sub-h">\1</h4>', body)
    return body

def build(name, logos):
    t = conv.convert(os.path.join(conv.PDF, f'{name}.pdf'), name, logos)
    root = t['root']
    root['x0'], root['x1'] = root['cl'], root['cr']
    bl = blocks(root)
    kind = 'mns' if name.startswith('m') else 'rr'
    # drop lone digit blocks (section numbers in circles)
    bl = [b for b in bl if not re.fullmatch(r'<p class="[^"]*">\d</p>|<div class="row"><div class="l"><span class="[^"]*">\d</span></div></div>', b['html'])]
    body = assemble(bl, kind)
    sub = clean(t['sub']) if t.get('sub') else ''
    if kind == 'rr':
        head = f'<header class="mast"><img src="img/rumblereport.png?v=2" alt="The Rumble Report" width="1440" height="419">{f"<p>{E(sub)}</p>" if sub else ""}</header>'
    else:
        head = '<header class="mast mns"><img src="img/mns.jpg" alt="The Monday Night Sweat" width="1040" height="328"></header>'
    body = subheads(body)
    out = f'<article class="rr {kind}">{head}{body}</article>'
    return out.encode('ascii', 'xmlcharrefreplace').decode()

if __name__ == '__main__':
    lg = Logos()
    names = sys.argv[1:]
    if not names:
        raise SystemExit('usage: RR_PDF=<pdf folder> python3 tools/converter/art.py w15 [m15 ...]')
    for n in names:
        h = build(n, lg)
        open(os.path.join(conv.OUT, f'{n}.html'), 'w').write(h)
        print(n, len(h))
    lg.save()
