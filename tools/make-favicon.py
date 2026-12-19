"""Build the Rumble Pit HQ favicon set (RP monogram, layout 1, chosen by Kody Dec 18 2026).

The R and P are traced from the locked master logo brand/league-logo-master.png
(not edited). Colors: League Blue #014B92 letters, League Gold #FCBA02 outline,
site navy #00335F background. The 16 px icon uses solid gold letters so it reads
at tab size.

Run from the repo root:  python3 tools/make-favicon.py
"""
import numpy as np, cv2
from PIL import Image, ImageDraw

a = np.array(Image.open('brand/league-logo-master.png').convert('RGBA'))
r, g, b, al = [a[..., i].astype(int) for i in range(4)]
blue = ((b > 100) & (r < 80) & (g < 110) & (al > 128)).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(blue, 8)

def letter(x0):
    i = [i for i in range(1, n) if abs(st[i][0] - x0) < 4][0]
    m = (lab == i).astype(np.uint8) * 255
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

R, P = letter(30), letter(1332)          # the R of "Rumble" and the P of "Pit"
NAVY, BLUE, GOLD = (0, 51, 95), (1, 75, 146), (252, 186, 2)
S = 1024

def put(im, m, x, y, outline, fill, olc):
    pad = outline + 4
    m = cv2.copyMakeBorder(m, pad, pad, pad, pad, cv2.BORDER_CONSTANT, 0)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * outline + 1,) * 2)
    o = cv2.GaussianBlur(cv2.dilate(m, k), (3, 3), 0)
    m2 = cv2.GaussianBlur(m, (3, 3), 0)
    for msk, col in ((o, olc), (m2, fill)):
        im.paste(Image.new('RGBA', (m.shape[1], m.shape[0]), col + (255,)),
                 (int(x - pad), int(y - pad)), Image.fromarray(msk))

def render(small=False, rounded=True):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if rounded:
        d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.2), fill=NAVY)
    else:
        d.rectangle((0, 0, S - 1, S - 1), fill=NAVY)
    ol, fill, olc = (46, GOLD, NAVY) if small else (30, BLUE, GOLD)
    for m, cx, cy, hf in ((R, 0.30, 0.51, 0.50), (P, 0.72, 0.48, 0.42)):
        sc = S * hf / m.shape[0]
        mm = cv2.resize(m, (int(m.shape[1] * sc), int(S * hf)), interpolation=cv2.INTER_AREA)
        put(im, mm, S * cx - mm.shape[1] / 2, S * cy - mm.shape[0] / 2, ol, fill, olc)
    return im

full, small, square = render(), render(small=True), render(rounded=False)
full.save('brand/favicon-rp-master.png')
sz = lambda im, px: im.resize((px, px), Image.LANCZOS)
# favicon.ico: 16 (simplified), 32 and 48
sz(full, 48).save('favicon.ico', format='ICO', sizes=[(16, 16), (32, 32), (48, 48)],
                  append_images=[sz(small, 16), sz(full, 32)])
sz(full, 32).save('img/icons/favicon-32.png')
sz(small, 16).save('img/icons/favicon-16.png')
# iPhone / Android: full square (the phone rounds the corners itself)
sz(square, 180).convert('RGB').save('img/icons/apple-touch-icon.png')
sz(square, 192).save('img/icons/icon-192.png')
sz(square, 512).save('img/icons/icon-512.png')
print('done')
