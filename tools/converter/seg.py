import pdfplumber, logging, sys, json
logging.disable(logging.WARNING)
COL={'gold':(0.988,0.729,0.008),'blue':(0.004,0.29,0.533),'dblue':(0,0.2,0.373),'ink':(0.086,0.094,0.114),'body':(0.169,0.184,0.212),
     'mut':(0.416,0.443,0.486),'mut2':(0.541,0.565,0.6),'mut3':(0.604,0.631,0.671),'white':(1,1,1),'green':(0.106,0.498,0.231),'red':(0.702,0.149,0.118)}
def cname(c):
    if c is None or isinstance(c,str): return '?'
    if isinstance(c,(int,float)): c=(c,c,c)
    if len(c)==1: c=(c[0],)*3
    if len(c)==4: return 'cmyk'
    if not all(isinstance(x,(int,float)) for x in c): return '?'
    best=min(COL,key=lambda k:sum((a-b)**2 for a,b in zip(COL[k],c)))
    d=sum((a-b)**2 for a,b in zip(COL[best],c))
    if best=='white' and d>0.0005: return 'rgb(%d,%d,%d)'%tuple(int(x*255) for x in c)
    return best if d<0.02 else 'rgb(%d,%d,%d)'%tuple(int(x*255) for x in c)
def fcls(fn):
    fn=fn.split('+')[-1]
    if 'Condensed' in fn or 'Cn' in fn: return 'cn'
    if 'Italic' in fn: return 'it'
    if 'Bold' in fn: return 'b'
    if 'DejaVu' in fn: return 'sym'
    return 'r'
FIX={'\ue088':'-','\ue092':':','\u2011':'-','\u02bc':"'",'\xa0':' ','\u2212':'-'}
def segs(path):
    pg=pdfplumber.open(path).pages[0]
    for ch in pg.chars: ch['text']=FIX.get(ch['text'],ch['text'])
    chars=sorted(pg.chars,key=lambda c:(round(c['top']),c['x0']))
    # group by line: same baseline within 2pt
    lines=[]
    for c in sorted(pg.chars,key=lambda c:(c['bottom'],c['x0'])):
        if lines and abs(lines[-1][0]['bottom']-c['bottom'])<1.5 : lines[-1].append(c)
        else: lines.append([c])
    out=[]
    for L in lines:
        L.sort(key=lambda c:c['x0'])
        cur=None; prev=None
        for c in L:
            sty=(fcls(c['fontname']),round(c['size'],1),cname(c.get('non_stroking_color')))
            g=(c['x0']-(prev['x0']+min(prev['x1']-prev['x0'], prev['size']*0.75))) if cur and prev else 0
            last=cur['runs'][-1][0] if cur and cur['runs'] else None
            big_change = last is not None and (abs(last[1]-sty[1])/max(last[1],sty[1])>0.15 or (last[0]=='cn')!=(sty[0]=='cn'))
            if cur and (g>max(0.55*c['size'],5) or (big_change and g>0.35*c['size'])):
                out.append(cur); cur=None
            if cur is None:
                cur=dict(y=round(c['top'],1),b=round(c['bottom'],1),x0=round(c['x0'],1),x1=c['x1'],t='',sty=sty,stys={},runs=[])
            else:
                gap=c['x0']-cur['x1']
                if gap>0.22*c['size'] and not cur['t'].endswith(' '):
                    cur['t']+=' '; cur['runs'][-1][1]+=' '
            if c['text']!=' ' or not cur['t'].endswith(' '):
                cur['t']+=c['text']
                if c['text'].strip() and (not cur['runs'] or cur['runs'][-1][0]!=sty): cur['runs'].append([sty,''])
                if cur['runs']: cur['runs'][-1][1]+=c['text']
            cur['x1']=c['x1'] if c['text'].strip() else cur['x1']; cur['stys'][sty]=cur['stys'].get(sty,0)+1
            if c['text'].strip(): prev=c
        if cur: out.append(cur)
    for s in out:
        s['sty']=max(s['stys'],key=s['stys'].get); s['x1']=round(s['x1'],1); s['t']=' '.join(s['t'].split())
        s['mixed']=[k for k in s['stys'] if k!=s['sty']]
        s['runs']=[(k,' '.join(v.split())) for k,v in s['runs'] if v.strip()]
        del s['stys']
    imgs=[dict(y=round(i['top'],1),x0=round(i['x0'],1),w=round(i['width'],1),h=round(i['height'],1)) for i in pg.images]
    rects=[dict(y=round(r['top'],1),x0=round(r['x0'],1),w=round(r['width'],1),h=round(r['height'],1),f=cname(r.get('non_stroking_color')) if r.get('fill') else None,s=cname(r.get('stroking_color')) if r.get('stroke') else None) for r in pg.rects if r['width']>20 and r['height']>8]
    return out,imgs,rects,pg.width
if __name__=='__main__':
    o,im,r,W=segs(sys.argv[1])
    for s in o: print(f"{s['y']:7.1f} {s['x0']:6.1f}-{s['x1']:6.1f} {s['sty'][0]:3}{s['sty'][1]:5} {s['sty'][2]:6} | {s['t']}" + (f"  ~{s['mixed']}" if s['mixed'] else ''))
