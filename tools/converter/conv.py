"""Convert a Rumble Report PDF (Chromium, 393px-wide single page) into a native HTML fragment.
Reads text segments with styles, card boxes, chips and logo images; rebuilds them as flowing HTML.
art.py uses this module's layout tree (TREE_ONLY) for the site's redesign."""
import sys, os, json, html, hashlib, subprocess, logging, re
import pdfplumber
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from seg import segs, cname
logging.disable(logging.WARNING)

OUT = os.environ.get('RR_OUT', 'rr')
PDF = os.environ.get('RR_PDF', 'pdf')
TREE_ONLY = False
SCALE = 4  # render scale for logo crops (288 dpi)
TOK = {'gold':'var(--g)','blue':'var(--b)','dblue':'var(--db)','ink':'var(--ink)','body':'var(--bd)','mut':'var(--mu)','mut2':'var(--mu)','mut3':'var(--mu)',
       'white':'#fff','green':'var(--win)','red':'var(--loss)'}
def col(c):
    if c in TOK: return TOK[c]
    m = re.match(r'rgb\((\d+),(\d+),(\d+)\)', c or '')
    return f'rgb({m[1]},{m[2]},{m[3]})' if m else None
E = lambda s: html.escape(s, quote=True)

def boxes(pg):
    out = []
    for kind, o in [('R', r) for r in pg.rects] + [('C', c) for c in pg.curves]:
        w, h = o['width'], o['height']
        if w < 8 or h < 8: continue
        f = cname(o.get('non_stroking_color')) if o.get('fill') else None
        s = cname(o.get('stroking_color')) if o.get('stroke') else None
        if f in ('cmyk',) : f = None
        out.append(dict(x0=o['x0'], x1=o['x1'], y0=o['top'], y1=o['bottom'], w=w, h=h, f=f, s=s, k=kind))
    # merge fill+stroke pairs with same geometry
    merged = []
    for b in out:
        for m in merged:
            if all(abs(m[k]-b[k]) < 1.2 for k in ('x0','x1','y0','y1')):
                m['f'] = m['f'] or b['f']; m['s'] = m['s'] or b['s']; break
        else: merged.append(dict(b))
    return merged

def inside(a, b, tol=1.5):  # a inside b
    return a['x0'] >= b['x0']-tol and a['x1'] <= b['x1']+tol and a['y0'] >= b['y0']-tol and a['y1'] <= b['y1']+tol

class Logos:
    def __init__(self):
        self.idx = {}
        p = os.path.join(OUT, 'logos', 'index.json')
        if os.path.exists(p): self.idx = json.load(open(p))
    def sig(self, im):
        g = im.convert('L').resize((12, 12))
        return list(g.getdata())
    def get(self, im):
        s = self.sig(im)
        for k, v in self.idx.items():
            if sum((a-b)**2 for a, b in zip(s, v)) / 144 < 180: return k
        k = hashlib.md5(bytes(s)).hexdigest()[:10]
        self.idx[k] = s
        os.makedirs(os.path.join(OUT, 'logos'), exist_ok=True)
        im = im.convert('RGB'); im.thumbnail((128, 128), Image.LANCZOS)
        im.save(os.path.join(OUT, 'logos', k + '.jpg'), quality=86)
        return k
    def save(self):
        os.makedirs(os.path.join(OUT, 'logos'), exist_ok=True)
        json.dump(self.idx, open(os.path.join(OUT, 'logos', 'index.json'), 'w'))

def convert(path, week, logos):
    pg = pdfplumber.open(path).pages[0]
    W = pg.width
    S, _, _, _ = segs(path)
    allb = boxes(pg)
    bg = '#fff'
    for b in allb:
        if b['w'] > W-4 and b['h'] > pg.height*0.6 and b['f'] and b['f'] != 'white': bg = col(b['f']) or bg
    B = [b for b in allb if not (b['w'] > W-4 and b['h'] > 200)]
    # render for crops
    base = f'/tmp/conv_w{week}'
    subprocess.run(['pdftoppm', '-r', str(72*SCALE), '-png', '-singlefile', path, base], check=True)
    Image.MAX_IMAGE_PIXELS = None
    page = Image.open(base + '.png')
    items = []
    for s in S:
        f, sz, c = s['sty']
        items.append(dict(t='seg', x0=s['x0'], x1=s['x1'], y0=s['y'], y1=s['b'], f=f, sz=sz, c=c, text=s['t'], mixed=s['mixed'], runs=s['runs']))
    mast = None
    for im in pg.images:
        d = dict(x0=im['x0'], x1=im['x1'], y0=im['top'], y1=im['bottom'])
        if im['width'] > 150:
            mast = d; continue
        crop = page.crop(tuple(int(v*SCALE) for v in (im['x0'], im['top'], im['x1'], im['bottom'])))
        items.append(dict(t='img', key=logos.get(crop), **d))
    # helmets: small blue filled circles with no image on them
    imgs = [i for i in items if i['t'] == 'img']
    chips, cont = [], []
    for b in B:
        if b['h'] <= 46 and b['k'] == 'C' and abs(b['w']-b['h']) < 3 and b['f'] == 'blue' and b['w'] >= 14:
            if not any(abs(i['x0']-b['x0']) < 3 and abs(i['y0']-b['y0']) < 3 for i in imgs):
                items.append(dict(t='img', key='helmet', x0=b['x0'], x1=b['x1'], y0=b['y0'], y1=b['y1']))
            continue
        if b['w'] < 60 and abs(b['w']-b['h']) < 3 and b['h'] > 24: continue  # logo frames / helmet bits
        if b['w'] < 60 and abs(b['w']-b['h']) < 3 and b['f'] in (None, 'blue', 'white'): continue
        if b['f'] is None and b['s'] is None: continue
        if b['h'] <= 24 and b['w'] < W-30:
            chips.append(b); continue
        if b['h'] <= 36 and not b['s'] and b['f'] not in ('blue', 'dblue', 'gold') and not (b['f'] or '').startswith('rgb(0'): continue  # table zebra / row tints
        if b['y0'] < 30 and b['h'] < 35: continue      # top bar
        if b['y1'] > pg.height-40 and b['h'] < 40: continue  # footer
        if b['f'] == 'white' and not b['s']: continue
        if any(it['t'] == 'seg' and it['x0'] < b['x0']-2 and it['x1'] > b['x0']+5 and min(it['y1'], b['y1'])-max(it['y0'], b['y0']) > 0.5*(it['y1']-it['y0']) for it in items):
            continue  # highlight behind part of a line, not a card
        cont.append(b)
    # tie chips to the text they hold
    for b in chips:
        for it in items:
            if it['t'] == 'seg':
                cx, cy = (it['x0']+it['x1'])/2, (it['y0']+it['y1'])/2
                if b['x0']-1 <= cx <= b['x1']+1 and b['y0']-1 <= cy <= b['y1']+1:
                    it['chip'] = b
    # drop top bar / footer text and masthead subtitle handled separately
    head_sub = None
    keep = []
    for it in items:
        if it['t'] == 'seg' and (it['y1'] < 30 or it['y0'] > pg.height-40): continue
        if mast and it['t'] == 'seg' and mast['y1'] < it['y0'] < mast['y1']+60 and it['c'].startswith('mut'):
            head_sub = it['text']; continue
        keep.append(it)
    items = keep
    # container tree
    cont.sort(key=lambda b: -b['w']*b['h'])
    root = dict(x0=0, x1=W, y0=0, y1=pg.height, kids=[], items=[], root=True)
    for b in cont: b['kids'], b['items'] = [], []
    def place(node, b):
        for k in node['kids']:
            if inside(b, k): return place(k, b)
        node['kids'].append(b)
    for b in cont: place(root, b)
    def home(node, it):
        c = dict(x0=(it['x0']+it['x1'])/2-.1, x1=(it['x0']+it['x1'])/2+.1, y0=(it['y0']+it['y1'])/2-.1, y1=(it['y0']+it['y1'])/2+.1)
        for k in node['kids']:
            if inside(c, k, 0): return home(k, it)
        node['items'].append(it)
    for it in items: home(root, it)
    xs=[i['x0'] for i in root['items'] if i['t']=='seg']
    root['cl']=min(xs) if xs else 12; root['cr']=W-root['cl']
    root['cy0']=None
    if TREE_ONLY: return dict(root=root, W=W, mast=mast, sub=head_sub, bg=bg)
    body = render(root, W)
    sub = E(head_sub) if head_sub else ''
    head = f'<header class="rm"><img src="img/rumblereport.png?v=2" alt="The Rumble Report" width="1440" height="419">{f"<p>{sub}</p>" if sub else ""}</header>' if mast else ''
    return f'<article class="art" style="background:{bg}">{head}{body}</article>'

def role(it):
    f, sz, c = it['f'], it['sz'], it['c']
    if f == 'cn':
        if sz >= 30 and c not in ('gold','blue','ink','white'): return 'decor'
        if sz >= 23: return 'h1'
        if sz >= 15: return 'h2' if c in ('ink','mut') else 'num'
        if sz >= 11.5: return 'h3' if c in ('ink','mut') else 'num'
        return 'lab'
    if f == 'sym': return 'sym'
    if sz >= 16: return 'big'
    if sz <= 8: return 'small'
    if c.startswith('mut') or (sz < 9.5): return 'meta'
    return 'p'

def seg_html(it, W, extra=None):
    r = role(it)
    t = E(it['text'])
    st = [extra] if extra else []
    c = col(it['c'])
    if c: st.append(f'color:{c}')
    st.append(f'font-size:calc({it["sz"]:.1f}*var(--k))')
    if it.get('chip'):
        b = it['chip']
        if b['f']: st.append(f'background:{col(b["f"]) or "#fff"}')
        if b['s']: st.append(f'border:1px solid {col(b["s"])}')
        return f'<span class="chip {r}" style="{";".join(st)}">{t}</span>'
    if it.get('mixed') and len(it.get('runs') or []) > 1:
        parts = []
        for (f, sz, c2), txt in it['runs']:
            rs = [f'color:{col(c2)}' if col(c2) else '', f'font-size:calc({sz:.1f}*var(--k))']
            rcls = {'cn': 'cnr', 'b': 'bb', 'it': 'ii'}.get(f, 'rr')
            if f == 'cn' and sz < 11.5: rcls += ' lab'
            parts.append(f'<span class="{rcls}" style="{";".join(x for x in rs if x)}">{E(txt)}</span>')
        t = ' '.join(parts)
    elif it['f'] == 'b': t = f'<b>{t}</b>'
    elif it['f'] == 'it': t = f'<i>{t}</i>'
    return f'<span class="{r}" style="{";".join(st)}">{t}</span>'

def vov(a, b):
    o = min(a['y1'], b['y1']) - max(a['y0'], b['y0'])
    return o / max(1, min(a['y1']-a['y0'], b['y1']-b['y0']))

def rows_of(items):
    items = sorted(items, key=lambda i: (i['y0'], i['x0']))
    rows = []
    for it in items:
        for r in rows[-3:]:
            if any(vov(it, o) > .45 for o in r):
                r.append(it); break
        else: rows.append([it])
    for r in rows: r.sort(key=lambda i: i['x0'])
    rows.sort(key=lambda r: min(i['y0'] for i in r))
    return rows

def img_html(it):
    s = it['x1']-it['x0']
    src = 'img/helmet.jpg' if it['key'] == 'helmet' else f'rr/logos/{it["key"]}.jpg'
    return f'<img class="lg" src="{src}" alt="" style="width:calc({s:.1f}*var(--k));height:calc({s:.1f}*var(--k))">'

def media_bands(items, L, R):
    imgs = sorted([i for i in items if i['t'] == 'img'], key=lambda i: (i['y0'], i['x0']))
    used, bands = set(), []
    for im in imgs:
        if id(im) in used: continue
        h = im['y1'] - im['y0']
        lo, hi = im['y0'] - 0.45*h, im['y1'] + 0.45*h
        nxt = min([o['x0'] for o in imgs if o is not im and o['x0'] > im['x1'] and vov(o, im) > 0] + [R + 50])
        grp = [o for o in items if o is not im and id(o) not in used and o['x0'] >= im['x1'] - 2 and o['x1'] <= nxt + 2
               and lo <= (o['y0']+o['y1'])/2 <= hi and o['t'] == 'seg']
        if len(grp) < 2 or nxt < R:  # only when image sits beside stacked text, alone in its row
            continue
        texts = [o for o in grp]
        if max(o['y1'] for o in texts) - min(o['y0'] for o in texts) < 1.4*max(o['y1']-o['y0'] for o in texts): continue
        lead = [o for o in items if o['t'] == 'seg' and id(o) not in used and o not in grp and o['x1'] <= im['x0'] + 2 and im['y0'] - 2 <= (o['y0']+o['y1'])/2 <= im['y1'] + 2]
        used.add(id(im)); used.update(id(o) for o in grp); used.update(id(o) for o in lead)
        bands.append(dict(t='band', img=im, items=grp, lead=lead, x0=im['x0'], x1=max(o['x1'] for o in grp), y0=min([im['y0']]+[o['y0'] for o in grp]), y1=max([im['y1']]+[o['y1'] for o in grp])))
    rest = [i for i in items if id(i) not in used]
    return bands, rest

def band_html(b, L, R, W):
    width = R - L
    im = b['img']
    tx = min(o['x0'] for o in b['items'])
    right = [o for o in b['items'] if o['x0'] > L + 0.62*width and role(o) in ('num','h2','h3','h1','lab','big') or (o.get('chip') and o['x0'] > L + 0.62*width)]
    mid = [o for o in b['items'] if o not in right]
    ml = (im['x0']-L)/width*100
    mnode = dict(x0=tx, x1=max(tx+1, max(o['x1'] for o in mid) if mid else tx+1, (min(o['x0'] for o in right) if right else R)), items=mid, kids=[], cy0=min(o['y0'] for o in mid) if mid else None)
    rnode = dict(x0=min(o['x0'] for o in right) if right else R, x1=R, items=right, kids=[], cy0=None)
    gap = tx - im['x1']
    lead = ''.join(seg_html(o, W) for o in b.get('lead', []))
    if lead: ml = (min(o['x0'] for o in b['lead'])-L)/width*100; lead = f'<span class="ld" style="width:calc({im["x0"]-min(o["x0"] for o in b["lead"]):.1f}*var(--k))">{lead}</span>'
    out = f'<div class="md" style="margin-left:{max(0,ml):.1f}%">{lead}<span class="ri">{img_html(im)}</span><div class="mm" style="margin-left:calc({max(gap,4):.1f}*var(--k))">{render(mnode, W)}</div>'
    if right: out += f'<div class="mr">{render(rnode, W)}</div>'
    return out + '</div>'

def render(node, W):
    L, R = node.get('cl', node['x0']), node.get('cr', node['x1'])
    width = max(R - L, 1)
    bands, rest = media_bands(node['items'], L, R)
    entries = [('row', r) for r in rows_of(rest)] + [('band', b) for b in bands]
    kids = sorted(node['kids'], key=lambda k: (k['y0'], k['x0']))
    # group kids side by side
    groups = []
    for k in kids:
        if groups and abs(groups[-1][0]['y0']-k['y0']) < 4 and k['x0'] >= groups[-1][-1]['x1']-2:
            groups[-1].append(k)
        else: groups.append([k])
    entries += [('kids', g) for g in groups]
    entries.sort(key=lambda e: e[1]['y0'] if e[0] == 'band' else min(i['y0'] for i in e[1]))
    out, para = [], None
    i = 0
    def flush():
        nonlocal para
        if para: out.append((para['lines'][0]['y0'], para['lines'][-1]['y1'], para_html(para)))
        para = None
    def para_html(p):
        txt = ''
        for ln in p['lines']:
            s = ln['text']
            if not txt: txt = s
            elif txt.endswith('-') and not txt.endswith(' -'): txt += s
            else: txt += ' ' + s
        it = dict(p['lines'][0]); it['text'] = txt; it['mixed'] = []
        ls = p['lines']
        if any(len(l.get('runs') or []) > 1 for l in ls):
            runs = []
            for l in ls:
                for st, tx in (l.get('runs') or [((l['f'], l['sz'], l['c']), l['text'])]):
                    if runs and runs[-1][0] == st:
                        runs[-1][1] += ('' if runs[-1][1].endswith('-') else ' ') + tx
                    else: runs.append([st, tx])
            it['runs'] = [tuple(r) for r in runs]; it['mixed'] = [1]
        cx = [(l['x0']+l['x1'])/2 for l in ls]
        centered = (len(ls) > 1 and max(cx)-min(cx) < 4 and max(l['x0'] for l in ls)-min(l['x0'] for l in ls) >= 3) or (len(ls) == 1 and abs(cx[0]-(L+R)/2) < 3 and ls[0]['x0'] > L + 12)
        if centered: return f'<p class="pp" style="text-align:center">{seg_html(it, W)}</p>'
        pad = (it['x0'] - L) / width * 100
        return f'<p class="pp" style="margin-left:{max(0,pad):.1f}%">{seg_html(it, W)}</p>'
    while i < len(entries):
        kind, e = entries[i]
        if kind == 'band':
            flush(); out.append((e['y0'], e['y1'], band_html(e, L, R, W))); i += 1; continue
        if kind == 'kids':
            flush()
            gy0, gy1 = min(k['y0'] for k in e), max(k['y1'] for k in e)
            if len(e) > 1:
                out.append((gy0, gy1, f'<div class="kg" style="grid-template-columns:repeat({len(e)},minmax(0,1fr))">' + ''.join(box_html(k, W) for k in e) + '</div>'))
            else: out.append((gy0, gy1, box_html(e[0], W)))
            i += 1; continue
        r = e
        # text paragraph continuation
        if len(r) == 1 and r[0]['t'] == 'seg' and role(r[0]) in ('p', 'meta', 'small', 'h1', 'h2', 'h3') and not r[0].get('chip'):
            it = r[0]
            pl = para['lines'][-1] if para else None
            ctr = pl is not None and abs((pl['x0']+pl['x1'])/2-(it['x0']+it['x1'])/2) < 4 and abs(pl['x0']-it['x0']) >= 3
            wrapped = pl is not None and (ctr or pl['x1'] >= L + 0.62*width or pl['text'].endswith('-') or (it['text'][:1].islower()))
            if para and wrapped and para['sty'] == (it['f'], it['sz'], it['c']) and (abs(pl['x0']-it['x0']) < 3 or abs((pl['x0']+pl['x1'])/2-(it['x0']+it['x1'])/2) < 4) and it['y0']-pl['y1'] < it['sz']*(0.75 if role(it) in ('p','meta','small') else 0.5):
                para['lines'].append(it); i += 1; continue
            flush(); para = dict(sty=(it['f'], it['sz'], it['c']), lines=[it]); i += 1; continue
        flush()
        # column block: row of k>=2 items followed by aligned rows (stat rows / labels)
        segs_only = all(x['t'] == 'seg' for x in r)
        if len(r) >= 2 and segs_only and all(role(x) in ('num','lab','h3','h2','h1') or x['c'] in ('gold','green','red') for x in r):
            cols = [[x] for x in r]
            j = i + 1
            while j < len(entries) and entries[j][0] == 'row':
                nr = entries[j][1]
                if not all(x['t'] == 'seg' and x['sz'] <= 10 for x in nr): break
                ok = True; tgt = []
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
                center = all(abs(((c[0]['x0']+c[0]['x1'])/2) - ((c[-1]['x0']+c[-1]['x1'])/2)) < 12 for c in cols)
                cells = []
                for c in cols:
                    lab = None
                    rest = c[1:]
                    if rest:
                        lab = dict(rest[0]); lab['text'] = ' '.join(x['text'] for x in rest); lab['mixed'] = []
                    cells.append(f'<div class="cc">{seg_html(c[0], W)}{seg_html(lab, W) if lab else ""}</div>')
                out.append((min(x['y0'] for c in cols for x in c), max(x['y1'] for c in cols for x in c), f'<div class="cols{" ctr" if center else ""}" style="grid-template-columns:repeat({len(cols)},minmax(0,1fr))">' + ''.join(cells) + '</div>'))
                i = j; continue
        out.append((min(x['y0'] for x in r), max(x['y1'] for x in r), row_html(r, L, width, W)))
        i += 1
    flush()
    res, prev = [], node.get('cy0')
    for y0, y1, h in out:
        if prev is not None:
            g = y0 - prev
            if g > 1.5: res.append(f'<i class="g" style="height:calc({min(g,48):.1f}*var(--k))"></i>')
        res.append(h); prev = max(prev or 0, y1)
    return ''.join(res)

def row_html(r, L, width, W):
    parts = []
    prev = None
    for x in r:
        h = img_html(x) if x['t'] == 'img' else seg_html(x, W)
        if prev is None:
            ml = (x['x0']-L)/width*100
            sty = f'margin-left:{max(0,ml):.1f}%'
        else:
            gap = x['x0'] - prev['x1']
            sty = 'margin-left:auto' if gap > 22 else f'margin-left:calc({max(gap,3):.1f}*var(--k))'
        if x['t'] == 'img' or x.get('chip'): parts.append(f'<span class="ri" style="{sty}">{h}</span>')
        else: parts.append(seg_html(x, W, sty))
        prev = x
    return '<div class="rw">' + ''.join(parts) + '</div>'

def box_html(b, W):
    st = []
    if b['f'] and b['f'] != 'white': st.append(f'background:{col(b["f"])}')
    elif b['f'] == 'white': st.append('background:#fff')
    if b['s']: st.append(f'border:1.5px solid {col(b["s"])}')
    xs=[i['x0'] for i in b['items']]+[k['x0'] for k in b['kids']]
    pad = max(3, min(14, (min(xs)-b['x0']) if xs else 8))
    b['cl'], b['cr'] = b['x0']+pad, b['x1']-pad
    ys=[i['y0'] for i in b['items']]+[k['y0'] for k in b['kids']]
    ye=[i['y1'] for i in b['items']]+[k['y1'] for k in b['kids']]
    pt = max(0, min(ys)-b['y0']) if ys else pad
    pb = max(0, b['y1']-max(ye)) if ye else pad
    b['cy0'] = min(ys) if ys else b['y0']
    st.append(f'padding:calc({pt:.1f}*var(--k)) calc({pad:.1f}*var(--k)) calc({pb:.1f}*var(--k))')
    cls = 'bx'
    if b['f'] == 'blue' or b['f'] == 'dblue': cls += ' dk'
    return f'<div class="{cls}" style="{";".join(st)}">{render(b, W)}</div>'

if __name__ == '__main__':
    lg = Logos()
    names = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    for n in names:
        h = convert(os.path.join(PDF, f'{n}.pdf'), n, lg)
        open(os.path.join(OUT, f'{n}.html'), 'w').write(h)
        print(n, len(h))
    lg.save()
