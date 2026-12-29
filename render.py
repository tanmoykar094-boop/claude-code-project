import math, sys, subprocess
import numpy as np, regex
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

S = 1.5                      # design units are 720x1280, output is 1080x1920
W, H = 1080, 1920
REF = sys.argv[1]
INK, PAPER = (17, 18, 22), (230, 229, 225)
BLUE, NAVY, TEAL = (40, 136, 240), (16, 79, 144), (35, 208, 172)
MINT, WHITE = (58, 255, 200), (255, 255, 255)

def F(name, size, wght=None):
    f = ImageFont.truetype(f"fonts/{name}.ttf", max(1, int(round(size * S))), layout_engine=ImageFont.Layout.RAQM)
    if wght is not None:
        f.set_variation_by_axes([32, wght])
    return f

BL, BR, BB = "HindSiliguri-Light", "HindSiliguri-Regular", "HindSiliguri-Bold"
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda f, a, b: clamp((f - a) / (b - a))
ease = lambda t: 1 - (1 - t) ** 3
eio = lambda t: t * t * (3 - 2 * t)
lerp = lambda a, b, t: a + (b - a) * t

# ---------------------------------------------------------------- primitives
def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def text_sprite(parts):
    """parts: [(text, font, color)] on one baseline; returns (sprite, ink width)."""
    adv = [p[1].getlength(p[0]) for p in parts]
    asc = max(p[1].getmetrics()[0] for p in parts)
    desc = max(p[1].getmetrics()[1] for p in parts)
    pad = 24
    im = Image.new("RGBA", (int(sum(adv)) + pad * 2, asc + desc + pad * 2), parts[0][2] + (0,))
    d = ImageDraw.Draw(im)
    x = pad
    for (t, f, c), a in zip(parts, adv):
        d.text((x, pad + asc), t, font=f, fill=c + (255,), anchor="ls")
        x += a
    bb = im.getchannel("A").getbbox() or (0, 0, 1, 1)
    return im.crop(bb), bb[2] - bb[0]

def paste(base, sp, cx, cy, alpha=1.0, scale=1.0, blur=0.0, angle=0.0):
    """centre sprite at design coords."""
    if alpha <= 0.003 or scale <= 0.01:
        return
    if scale != 1.0:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.LANCZOS)
    if blur > 0.2:
        p = int(blur * S * 3) + 2
        c = Image.new("RGBA", (sp.width + 2 * p, sp.height + 2 * p), (0, 0, 0, 0))
        c.paste(sp, (p, p))
        sp = c.filter(ImageFilter.GaussianBlur(blur * S))
    if angle:
        sp = sp.rotate(angle, Image.BICUBIC, expand=True)
    if alpha < 1:
        sp = sp.copy()
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(sp, (int(round(cx * S - sp.width / 2)), int(round(cy * S - sp.height / 2))))  if (
        cx * S - sp.width / 2 >= 0 and cy * S - sp.height / 2 >= 0) else _paste_neg(base, sp, cx, cy)

def _paste_neg(base, sp, cx, cy):
    x, y = int(round(cx * S - sp.width / 2)), int(round(cy * S - sp.height / 2))
    sx, sy = max(0, -x), max(0, -y)
    if sx < sp.width and sy < sp.height:
        base.alpha_composite(sp.crop((sx, sy, sp.width, sp.height)), (max(0, x), max(0, y)))

def text(base, s, font, color, cx, cy, maxw=660, **kw):
    sp, w = text_sprite([(s, font, color)])
    if w > maxw * S:
        kw["scale"] = kw.get("scale", 1.0) * maxw * S / w
    paste(base, sp, cx, cy, **kw)
    return min(w / S, maxw)

def tracked(base, s, size, color, cx, cy, alpha=1.0, track=4):
    """spaced label, grapheme by grapheme."""
    lat = F("SpaceMono-Regular", size)
    bn = F(BR, size * 1.25)
    if regex.search(r"\p{Bengali}", s):
        text(base, s, bn, color, cx, cy, alpha=alpha)
        return
    ws = [lat.getlength(c) + track * S for c in s]
    im = Image.new("RGBA", (int(sum(ws)) + 8, int(size * S * 1.8)), color + (0,))
    d = ImageDraw.Draw(im)
    x = 4
    for c, w in zip(s, ws):
        d.text((x, size * S * 1.3), c, font=lat, fill=color + (255,), anchor="ls")
        x += w
    paste(base, im, cx, cy, alpha=alpha)

def aa_shape(base, box, fn, ss=3):
    """draw supersampled inside box (design units); fn(draw, k) uses k = units->pixels."""
    x0, y0, x1, y1 = [v * S for v in box]
    x0, y0 = math.floor(x0), math.floor(y0)
    w, h = max(1, math.ceil(x1 - x0)), max(1, math.ceil(y1 - y0))
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = S * ss
    P = lambda x, y: ((x * S - x0) * ss, (y * S - y0) * ss)
    fn(d, P, k)
    im = im.resize((w, h), Image.LANCZOS)
    paste(base, im, (x0 + w / 2) / S, (y0 + h / 2) / S)

def sphere(color, r):
    n = int(r * S * 8) + 4
    y, x = np.mgrid[0:n, 0:n]
    c = (n - 1) / 2
    R = n / 2 - 1
    d = np.hypot(x - c, y - c) / R
    hl = np.clip(1 - np.hypot(x - c * 0.7, y - c * 0.65) / (R * 1.5), 0, 1)
    col = np.array(color, float)
    rgb = col * (0.68 + 0.4 * hl[..., None]) + 255 * (hl[..., None] ** 4) * 0.35
    a = np.clip((1 - d) * R, 0, 1) * 255
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    return im.resize((int(r * S * 2), int(r * S * 2)), Image.LANCZOS)

def path(f, keys):
    """keys: [(frame, x, y)] piecewise; vertical motion eases for a bounce feel."""
    if f <= keys[0][0]:
        return keys[0][1], keys[0][2]
    for (a, x0, y0), (b, x1, y1) in zip(keys, keys[1:]):
        if a <= f <= b:
            t = (f - a) / (b - a)
            ey = 1 - (1 - t) ** 2 if y1 < y0 else t ** 2
            return lerp(x0, x1, t), lerp(y0, y1, ey)
    return keys[-1][1], keys[-1][2]

def ball(base, f, keys, color, r=14, alpha=1.0, ring=None):
    x, y = path(f, keys)
    px, py = path(f - 1, keys)
    vx, vy = x - px, y - py
    v = math.hypot(vx, vy)
    st = 1 + min(v / 34, 0.8)
    sp = sphere(color, r)
    sp = sp.resize((max(2, int(sp.width * st)), max(2, int(sp.height / math.sqrt(st)))), Image.LANCZOS)
    ang = -math.degrees(math.atan2(vy, vx)) if v > 0.5 else 0
    paste(base, sp, x, y, alpha=alpha, angle=ang)
    if ring is not None and 0 <= ring <= 1:
        rx = 14 + 24 * ease(ring)
        aa_shape(base, (x - rx - 3, y + r - 12, x + rx + 3, y + r + 12), lambda d, P, k: d.ellipse(
            [*P(x - rx, y + r - 7), *P(x + rx, y + r + 7)], outline=(130, 130, 130, int(190 * (1 - ring))), width=int(2 * k)))

def selbox(base, box, color, alpha=1.0):
    x0, y0, x1, y1 = box
    a = int(255 * alpha)
    def fn(d, P, k):
        d.rectangle([*P(x0, y0), *P(x1, y1)], outline=color + (a,), width=int(2 * k))
        for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            d.rectangle([*P(x - 5, y - 5), *P(x + 5, y + 5)], fill=color + (a,))
    aa_shape(base, (x0 - 8, y0 - 8, x1 + 8, y1 + 8), fn)

def grid(base, f, ys=(233, 507), grow=1.0):
    def seg(d, a, b, t):
        if t > 0:
            d.line([a, (lerp(a[0], b[0], t), lerp(a[1], b[1], t))], fill=(90, 92, 98, 255), width=2)
    d = ImageDraw.Draw(base)
    xs = (40, 679)
    t1, t2 = ease(clamp(grow * 1.6)), ease(clamp(grow * 1.6 - .5))
    seg(d, (0, ys[0] * S), (W, ys[0] * S), t1)
    seg(d, (W, ys[1] * S), (0, ys[1] * S), t1)
    seg(d, (xs[0] * S, 0), (xs[0] * S, H), t2)
    seg(d, (xs[1] * S, H), (xs[1] * S, 0), t2)
    if t2 > .2:
        for x in xs:
            for y in ys:
                d.rectangle([x * S - 7, y * S - 7, x * S + 7, y * S + 7], fill=INK, outline=(170, 170, 175), width=2)

# ---------------------------------------------------------------- assets
def make_person(width=720):
    p = Image.open("assets/person.png").convert("RGBA")
    k = width * S / p.width
    return p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS)

PERSON = make_person()

def silhouette(color):
    a = PERSON.getchannel("A")
    s = Image.new("RGBA", PERSON.size, color + (0,))
    s.putalpha(a)
    return s

SIL = {c: silhouette(c) for c in (INK, PAPER)}
LOGO = Image.open("assets/logo.png").convert("RGBA")

def person(base, sprite, rise=1.0, alpha=1.0, blur=0.0):
    ph = PERSON.height / S
    cy = 1280 - ph / 2 + (1 - rise) * ph * 0.75
    paste(base, sprite, 360, cy, alpha=alpha, blur=blur)

def cursor(base, x, cy, h, f):
    if (f // 3) % 3 != 2:
        ImageDraw.Draw(base).rectangle([x * S, (cy - h / 2) * S, x * S + 4, (cy + h / 2) * S], fill=BLUE + (255,))

def typed(base, parts, n, cx, cy, f, cur=True, ch=80):
    """typewriter: parts=[(text,font,color)], show first n graphemes, left edge fixed."""
    full, fw = text_sprite(parts)
    shown, left = [], n
    for t, fnt, c in parts:
        g = regex.findall(r"\X", t)
        if left > 0:
            shown.append(("".join(g[:left]), fnt, c))
        left -= len(g)
    x0 = cx - fw / S / 2
    adv = sum(p[1].getlength(p[0]) for p in shown) / S
    if shown:
        d = ImageDraw.Draw(base)
        asc = max(p[1].getmetrics()[0] for p in parts)
        fullasc = asc
        # common baseline derived from the full string's ink box
        top = min(fnt.getbbox(t, anchor="ls")[1] for t, fnt, c in parts)
        bot = max(fnt.getbbox(t, anchor="ls")[3] for t, fnt, c in parts)
        by = cy * S - (top + bot) / 2
        x = x0 * S
        for t, fnt, c in shown:
            d.text((x, by), t, font=fnt, fill=c + (255,), anchor="ls")
            x += fnt.getlength(t)
    if cur:
        cursor(base, x0 + adv + 6, cy, ch, f)
    return fw / S

glen = lambda *t: sum(len(regex.findall(r"\X", s)) for s in t)

# ---------------------------------------------------------------- scenes
NAME = lambda c: [("তন্ময় ", F(BL, 92), c), ("কর", F(BB, 92), c)]
NAMEN = glen("তন্ময় ", "কর")
ROLE = "মেন্টর  •  জ্ঞাননির্মাণ"

def intro(f):
    if f < 32:
        im = Image.new("RGBA", (W, H), INK + (255,))
        grid(im, f, grow=prog(f, 1, 24))
        if f >= 24:
            ball(im, f, [(24, 360, -20), (31, 360, 420)], BLUE)
        return im
    im = Image.new("RGBA", (W, H), PAPER + (255,))
    hello = "নমস্কার"
    fnt = F(BB, 108)
    if f < 60:
        n = int(prog(f, 32, 46) * glen(hello) + .999)
        w = typed(im, [(hello, fnt, INK)], n, 360, 615, f, cur=f < 47, ch=100)
        end = min(360 + w / 2 + 32, 690)
        ball(im, f, [(32, 360, 640), (33, 430, 612), (43, 580, 470), (49, 640, 500), (56, end, 650), (59, end, 646)],
             BLUE, ring=prog(f, 56, 66) if f >= 56 else None)
    else:
        t = prog(f, 60, 68)
        w = text_sprite([(hello, fnt, INK)])[1] / S
        if t < 1:
            text(im, hello, fnt, INK, 360, 615 - 30 * t, alpha=1 - t, blur=14 * t)
            ball(im, f, [(60, min(360 + w / 2 + 32, 690), 650), (67, 630, 540)], BLUE, alpha=1 - t)
        u = eio(prog(f, 64, 78))
        text(im, "আমি", F(BL, 80), INK, 360, lerp(700, 318, u), scale=lerp(1.6, 1, u),
             alpha=prog(f, 63, 68), blur=8 * (1 - prog(f, 63, 70)))
    return im

def name_scene(f):
    im = Image.new("RGBA", (W, H), PAPER + (255,))
    text(im, "আমি", F(BL, 80), INK, 360, 318)
    n = int(prog(f, 84, 108) * NAMEN + .999)
    w = typed(im, NAME(INK), n, 355, 432, f, cur=f < 110)
    if f >= 104:
        bx = 355 + w / 2 + 30
        ball(im, f, [(104, 700, 250), (113, bx, 462), (118, bx, 440), (124, bx, 462), (130, bx + 4, 458)], BLUE,
             ring=prog(f, 113, 126) if f >= 113 else None)
    a = prog(f, 114, 124)
    if a > 0:
        text(im, ROLE, F(BR, 30), INK, 360, 520 + 8 * (1 - a), alpha=a)
    r = ease(prog(f, 111, 121))
    if r > 0:
        person(im, SIL[INK], rise=r, alpha=prog(f, 111, 115), blur=6 * (1 - r))
    return im

SERVICES = [("AI ও অটোমেশন", PAPER, INK, INK, BLUE),
            ("Affiliate Marketing", INK, PAPER, PAPER, BLUE),
            ("Freelancing", BLUE, PAPER, PAPER, WHITE),
            ("Social Media", TEAL, INK, INK, INK)]
SCUT = [153, 176, 192, 208, 232]

def services(f):
    if f < 153:                                   # erase name, type "we teach"
        im = Image.new("RGBA", (W, H), PAPER + (255,))
        if f < 141:
            text(im, "আমি", F(BL, 80), INK, 360, 318, alpha=1 - prog(f, 133, 140))
            text(im, ROLE, F(BR, 30), INK, 360, 520, alpha=1 - prog(f, 133, 140))
            typed(im, NAME(INK), int((1 - prog(f, 133, 141)) * NAMEN), 355, 432, f)
        else:
            s = "আমরা শেখাই"
            typed(im, [(s, F(BL, 82), INK)], int(prog(f, 141, 151) * glen(s) + .999), 360, 322, f)
        ball(im, f, [(133, 640, 462), (142, 660, 380), (153, 540, 540)], BLUE)
        person(im, SIL[INK])
        return im
    i = max(k for k in range(4) if f >= SCUT[k])
    name, bg, fg, sil, bc = SERVICES[i]
    a = SCUT[i]
    im = Image.new("RGBA", (W, H), bg + (255,))
    tracked(im, f"COURSE {i+1:02d}/04", 18, fg, 360, 171, alpha=.85)
    text(im, "আমরা শেখাই", F(BL, 76), fg, 360, 322)
    t = prog(f, a, a + 5)
    sz = 76
    text(im, name, F(BB, sz), fg, 360 + 40 * (1 - ease(t)), 440, maxw=640, alpha=.3 + .7 * t, blur=7 * (1 - t))
    ball(im, f, [(a, 420, 500), (a + 7, 360, 545), (a + 13, 335, 520), (a + 24, 385, 545)], bc, r=12)
    if f < 224:
        person(im, SIL[sil])
    else:
        u = prog(f, 224, 232)
        person(im, SIL[sil], rise=1 - eio(u), blur=8 * u)
    return im

def name_wipe(f):
    im = Image.new("RGBA", (W, H), PAPER + (255,))
    t = prog(f, 244, 255)
    text_sp, w = text_sprite(NAME(INK))
    paste(im, text_sp, 360, 610, scale=1 - .55 * eio(t), alpha=1 - prog(f, 251, 256), blur=8 * t)
    ball(im, f, [(232, 360, 480), (240, 370, 505), (246, 360, 475), (256, 360, 615)], BLUE)
    if f >= 253:
        u = prog(f, 253, 260)
        r = 20 + 1500 * u ** 2.2
        aa_shape(im, (max(0, 360 - r), max(0, 615 - r), min(720, 360 + r), min(1280, 615 + r)),
                 lambda d, P, k: d.ellipse([*P(360 - r, 615 - r), *P(360 + r, 615 + r)], fill=NAVY + (255,)), ss=1)
        if u < .5:
            paste(im, sphere(TEAL, 14), 360, 615)
    return im

def puzzle_words(f):
    im = Image.new("RGBA", (W, H), NAVY + (255,))
    fnt = F(BB, 92)
    words = [("স্কিল", 262, 360, 505), ("হলো", 270, None, 505), ("ঠিক", 277, None, 610),
             ("একটা", 285, None, 610), ("পাজল", 293, 360, 718)]
    pos = {}
    def line(ws, y):
        sp = [text_sprite([(w, fnt, PAPER)]) for w in ws]
        gap = 24
        tot = sum(s[1] for s in sp) / S + gap * (len(ws) - 1)
        x = 360 - tot / 2
        for w, (s, wd) in zip(ws, sp):
            pos[w] = (x + wd / S / 2, y, wd / S, s)
            x += wd / S + gap
    line(["স্কিল", "হলো"], 505); line(["ঠিক", "একটা"], 610); line(["পাজল,"], 718)
    pos["পাজল"] = pos["পাজল,"]
    fade = 1 - .65 * prog(f, 303, 309) - .35 * prog(f, 309, 313)
    boxed = None
    for w, a, _, _ in words:
        if f < a:
            continue
        x, y, wd, sp = pos[w]
        t = prog(f, a, a + 5)
        paste(im, sp, x + 30 * (1 - ease(t)), y, alpha=t * fade, blur=8 * (1 - t))
        boxed = (x, y, wd)
    if boxed and f < 304:
        x, y, wd = boxed
        selbox(im, (x - wd / 2 - 14, y - 50, x + wd / 2 + 14, y + 52), MINT)
    ball(im, f, [(262, 360, 615), (268, 390, 640), (276, 300, 840), (285, 420, 800), (293, 470, 850),
                 (303, 360, 830), (312, 330, 770)], TEAL, r=13)
    return im

ICONS = ["flip", "puzzle", "pen", "move", "cursor", "text", "erase", "pin", "swap"]

def icon(kind, col=(235, 242, 252)):
    n = 256
    im = Image.new("RGBA", (n, n), col + (0,))
    d = ImageDraw.Draw(im)
    c = col + (255,)
    L = lambda pts, w=16: d.line(pts, fill=c, width=w, joint="curve")
    if kind == "flip":
        d.polygon([(30, 210), (105, 45), (105, 210)], fill=c); L([(150, 55), (226, 208), (150, 208), (150, 55)], 12)
        for y in range(25, 240, 34): L([(128, y), (128, y + 18)], 10)
    elif kind == "puzzle":
        d.rounded_rectangle([45, 80, 195, 220], 14, fill=c); d.ellipse([92, 40, 148, 96], fill=c)
        d.ellipse([170, 122, 228, 180], fill=c); d.ellipse([20, 124, 72, 176], fill=(0, 0, 0, 0))
    elif kind == "pen":
        L([(128, 20), (190, 130), (162, 185), (94, 185), (66, 130), (128, 20)]); L([(128, 30), (128, 115)], 12)
        d.ellipse([108, 108, 148, 148], fill=c); d.rectangle([90, 205, 166, 232], fill=c)
    elif kind == "move":
        L([(128, 25), (128, 231)]); L([(25, 128), (231, 128)])
        for pts in ([(96, 58), (128, 24), (160, 58)], [(96, 198), (128, 232), (160, 198)],
                    [(58, 96), (24, 128), (58, 160)], [(198, 96), (232, 128), (198, 160)]): L(pts)
    elif kind == "cursor":
        d.polygon([(70, 30), (70, 205), (115, 165), (142, 228), (178, 212), (150, 152), (208, 148)], fill=c)
    elif kind == "text":
        d.text((128, 128), "T", font=ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSerif.ttf", 250), fill=c, anchor="mm")
    elif kind == "erase":
        L([(40, 150), (145, 45), (215, 115), (115, 215), (80, 215), (40, 175), (40, 150)])
        d.polygon([(45, 160), (90, 115), (160, 185), (115, 212), (82, 212)], fill=c); L([(110, 228), (226, 228)], 12)
    elif kind == "pin":
        d.ellipse([60, 25, 196, 161], fill=c); d.polygon([(70, 125), (186, 125), (128, 232)], fill=c)
        d.ellipse([103, 68, 153, 118], fill=(0, 0, 0, 0))
    elif kind == "swap":
        L([(35, 90), (215, 90)]); L([(175, 52), (215, 90), (175, 128)])
        L([(221, 170), (41, 170)]); L([(81, 132), (41, 170), (81, 208)])
    return im.resize((int(54 * S), int(54 * S)), Image.LANCZOS)

ICO = [icon(k) for k in ICONS]
RING = [(285, 383), (435, 383), (525, 537), (525, 708), (435, 842), (285, 842), (190, 708), (182, 537)]

def puzzle_big(f):
    im = Image.new("RGBA", (W, H), NAVY + (255,))
    fnt = F(BB, 190)
    g = eio(prog(f, 313, 324))
    out = prog(f, 392, 401)
    text(im, "পাজল", fnt, PAPER, 360, 615, maxw=300,
         scale=lerp(.55, 1.0, g) * (1 + .012 * math.sin(f / 5)), alpha=1 - out, blur=10 * out)
    if f >= 320:
        step_f = [330, 345, 360, 375]
        rot, mb = 0.0, 0.0
        for s in step_f:
            t = prog(f, s, s + 6)
            rot += eio(t)
            if 0 < t < 1:
                mb = 3.5
        for i in range(8):
            a = prog(f, 320 + i, 326 + i)
            j = rot + i
            (x0, y0), (x1, y1) = RING[int(j) % 8], RING[(int(j) + 1) % 8]
            t = j - int(j)
            x, y = lerp(x0, x1, t), lerp(y0, y1, t)
            k = 1 + 1.6 * ease(out)
            paste(im, ICO[(i + (rot > 2) ) % 9], 360 + (x - 360) * k, 612 + (y - 612) * k,
                  alpha=a * (1 - out), scale=.4 + .6 * ease(a), blur=mb + 8 * out, angle=20 * out)
    ball(im, f, [(312, 330, 770), (318, 140, 600), (323, 190, 470), (330, 330, 500), (340, 330, 470), (348, 330, 500),
                 (358, 335, 470), (366, 330, 500), (376, 335, 470), (384, 330, 500), (392, 335, 470), (400, 420, 430)],
         TEAL, r=22)
    return im

def wave_line(base, parts, cy, f, start, per=1.3):
    """reveal grapheme clusters one after another with a small drop."""
    total = sum(p[1].getlength(p[0]) for p in parts)
    x = W / 2 - total / 2
    top = min(fnt.getbbox(t, anchor="ls")[1] for t, fnt, c in parts)
    bot = max(fnt.getbbox(t, anchor="ls")[3] for t, fnt, c in parts)
    by = cy * S - (top + bot) / 2
    i = 0
    for t, fnt, c in parts:
        done = ""
        for g in regex.findall(r"\X", t):
            a = prog(f, start + i * per, start + i * per + 5)
            if a > 0:
                L = layer() if a < 1 else base
                ImageDraw.Draw(L).text((x + fnt.getlength(done), by + 28 * (1 - ease(a))), g, font=fnt,
                                       fill=c + (int(255 * a),), anchor="ls")
                if L is not base:
                    base.alpha_composite(L)
            done += g
            i += 1
        x += fnt.getlength(t)

def solve(f):
    im = Image.new("RGBA", (W, H), NAVY + (255,))
    wave_line(im, [("আর হ্যাঁ,", F(BL, 82), PAPER)], 522, f, 401)
    wave_line(im, [("আমরা এটার", F(BB, 82), PAPER)], 620, f, 410)
    wave_line(im, [("সমাধান শেখাই", F(BB, 82), PAPER)], 718, f, 419)
    ball(im, f, [(400, 420, 430), (408, 580, 500), (416, 610, 600), (424, 600, 660), (431, 655, 730), (434, 650, 725)], TEAL, r=13)
    return im

SKILLS = ["Graphic Design", "Video Editing", "Copywriting", "Affiliate Marketing", "Social Media",
          "Freelancing", "AI ও অটোমেশন"]
SW = [461, 486, 512, 537, 567, 599]

def skills(f):
    im = Image.new("RGBA", (W, H), NAVY + (255,))
    t = eio(prog(f, 434, 446))
    fnt = F(BB, 84)
    w = text(im, "সমাধান", fnt, PAPER, 345, lerp(620, 402, t), alpha=prog(f, 434, 439), blur=6 * (1 - prog(f, 434, 440)))
    bx = 345 + w / 2 + 34
    keys = [(434, 650, 725), (444, bx, 420)]
    for k in [455] + SW + [620]:
        keys += [(k, bx, 420), (k + 5, bx + 4, 378), (k + 10, bx, 420)]
    keys.sort()
    ball(im, f, keys, TEAL, r=13)
    a = prog(f, 446, 452)
    if a > 0:
        tracked(im, "SKILLS", 18, PAPER, 360, 171, alpha=a * .85, track=6)
    pos = sum(eio(prog(f, s, s + 8)) for s in SW)
    fade_all = 1 - prog(f, 636, 640)
    for i, s in enumerate(SKILLS):
        rel = i - pos
        intro_a = prog(f, 446 + i * 3, 454 + i * 3)
        dist = abs(rel)
        alpha = max(0, 1 - .48 * min(dist, 1) - .28 * max(0, dist - 1)) * (1 if dist <= 2.4 else 0)
        if rel < -2 or rel > 2.4:
            alpha = 0
        if alpha <= 0:
            continue
        act = clamp(1 - dist)
        col = MINT if i == 6 else PAPER
        if i == 6 and act > .9:
            alpha = 1
        y = 785 + rel * 68 + (6 if rel > .5 else -6 if rel < -.5 else 12 * rel) + 40 * (1 - ease(intro_a))
        text(im, s, F(BB, 58), col, 360, y, alpha=alpha * intro_a * (1 if i == 6 else fade_all),
             scale=lerp(.82, 1.0, act))
    return im

def idea(f):
    im = Image.new("RGBA", (W, H), PAPER + (255,))
    pop = 1 + .06 * (1 - prog(f, 640, 647))
    text(im, "স্বপ্ন আছে", F(BL, 82), INK, 360, 450, scale=pop)
    text(im, "কিছু করার?", F(BB, 112), INK, 345, 582, scale=pop)
    ball(im, f, [(640, 640, 610), (647, 660, 540), (655, 690, 660)], BLUE, r=12, ring=prog(f, 640, 650))
    g = ease(prog(f, 641, 646))
    r = 50 * g
    cx, cy = 360, 790
    ray = ease(prog(f, 644, 650))
    def fn(d, P, k):
        if r > 4:
            d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], outline=INK + (255,), width=int(5 * k))
        if f >= 643:
            d.line([P(cx - 18, cy + 62), P(cx + 18, cy + 62)], fill=INK + (255,), width=int(6 * k))
            d.line([P(cx - 12, cy + 76), P(cx + 12, cy + 76)], fill=INK + (255,), width=int(6 * k))
            d.line([P(cx - 10, cy + 46), P(cx - 7, cy + 8), P(cx, cy + 20), P(cx + 7, cy + 8), P(cx + 10, cy + 46)],
                   fill=BLUE + (255,), width=int(3 * k), joint="curve")
        if ray > 0:
            for ang in (180, 215, 245, 270, 295, 325, 360):
                a = math.radians(ang)
                d.line([P(cx + 68 * math.cos(a), cy + 68 * math.sin(a)),
                        P(cx + (68 + 26 * ray) * math.cos(a), cy + (68 + 26 * ray) * math.sin(a))],
                       fill=BLUE + (255,), width=int(5 * k))
    aa_shape(im, (240, 680, 480, 885), fn)
    return im

def lets(f, start, word, bg, fg, bc, size=130):
    im = Image.new("RGBA", (W, H), bg + (255,))
    if bg == TEAL:                                # moving light streak
        x = np.arange(0, W, 4)[None, :]
        y = np.arange(0, H, 4)[:, None]
        v = x * .87 + y * .42 - (260 + (f - start) * 26)
        g = np.exp(-(v / 110.0) ** 2) * .8 + np.exp(-((v - 620) / 200.0) ** 2) * .35
        ov = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        im.paste(Image.new("RGBA", (W, H), (135, 255, 250, 255)), (0, 0), ov)
    text(im, "চলুন", F(BL, 80), fg, 360, 462)
    t = prog(f, start, start + 4)
    gone = prog(f, start + 14, start + 16) if bg != TEAL else 0
    w = text(im, word, F(BB, size), fg, 360, 595, maxw=600, alpha=(.4 + .6 * t) * (1 - gone), blur=8 * (1 - t) + 6 * gone)
    ex = min(360 + w / 2 + 40, 680)
    ball(im, f, [(start, ex, 620), (start + 6, ex + 12, 540), (start + 15, ex + 30, 480)], bc, r=12,
         ring=prog(f, start, start + 8))
    return im, w

def cta_design(f):
    im, w = lets(f, 656, "বানাই", INK, PAPER, BLUE)
    if f < 668:
        selbox(im, (360 - w / 2 - 14, 525, 360 + w / 2 + 14, 668), BLUE)
    g = prog(f, 657, 666)
    def fn(d, P, k):
        def bez(t):
            p = [(204, 835), (300, 740), (420, 910), (516, 805)]
            return tuple((1-t)**3*p[0][i] + 3*(1-t)**2*t*p[1][i] + 3*(1-t)*t*t*p[2][i] + t**3*p[3][i] for i in (0, 1))
        if g > 0:
            d.line([P(*bez(i / 80 * g)) for i in range(81)], fill=MINT + (255,), width=int(5 * k), joint="curve")
        def node(x, y):
            d.rectangle([*P(x - 7, y - 7), *P(x + 7, y + 7)], fill=INK + (255,), outline=WHITE + (255,), width=int(2 * k))
        for (ax, ay), (hx, hy), show in (((204, 835), (274, 760), g > .1), ((516, 805), (446, 882), g > .85)):
            if show:
                d.line([P(ax, ay), P(hx, hy)], fill=(200, 200, 205, 255), width=int(2 * k))
                d.ellipse([*P(hx - 5, hy - 5), *P(hx + 5, hy + 5)], fill=WHITE + (255,))
                node(ax, ay)
    aa_shape(im, (185, 735, 535, 915), fn)
    return im

def cta_build(f):
    im, w = lets(f, 672, "শিখি", BLUE, PAPER, WHITE)
    g = ease(prog(f, 673, 676))
    def fn(d, P, k):
        cx = 360
        hw, hh = 222 * g, 147 * g
        cy = 907
        if g <= 0:
            return
        d.rounded_rectangle([*P(cx - hw, cy - hh), *P(cx + hw, cy + hh)], int(20 * k * g), outline=PAPER + (255,), width=int(5 * k))
        if g > .9:
            d.line([P(cx - hw, 815), P(cx + hw, 815)], fill=PAPER + (255,), width=int(4 * k))
            for i in range(3):
                x = cx - hw + 34 + i * 26
                d.ellipse([*P(x - 8, 780), *P(x + 8, 796)], fill=PAPER + (255,))
        a = prog(f, 674, 677)
        if a > 0:
            d.rounded_rectangle([*P(167, 835), *P(167 + 386 * ease(a), 922)], int(10 * k), fill=PAPER + (255,))
        for i in range(3):
            a = ease(prog(f, 676 + i * 2, 680 + i * 2))
            if a > 0:
                x = 167 + i * 133
                y = 940 + 24 * (1 - a)
                d.rounded_rectangle([*P(x, y), *P(x + 120, y + 84)], int(10 * k), fill=(190, 212, 232, int(255 * a)))
    aa_shape(im, (130, 750, 590, 1070), fn)
    return im

def cta_animate(f):
    im, w = lets(f, 688, "এগোই", INK, PAPER, BLUE)
    px = lerp(190, 540, eio(prog(f, 690, 700)))
    def fn(d, P, k):
        for y in (805, 857, 909):
            d.line([P(175, y), P(545, y)], fill=(90, 92, 100, 255), width=int(2 * k))
        keys = [(215, 805, 689), (375, 805, 692), (285, 857, 691), (440, 857, 695), (240, 909, 693), (490, 909, 696), (520, 805, 697)]
        for x, y, a in keys[:6]:
            s = 12 * ease(prog(f, a, a + 4))
            if s > 0:
                d.polygon([P(x, y - s), P(x + s, y), P(x, y + s), P(x - s, y)], fill=MINT + (255,))
        d.line([P(px, 780), P(px, 935)], fill=BLUE + (255,), width=int(3 * k))
        d.ellipse([*P(px - 9, 771), *P(px + 9, 789)], fill=BLUE + (255,))
    aa_shape(im, (160, 760, 560, 945), fn)
    return im

def cta_talk(f):
    im, w = lets(f, 704, "কথা বলি", TEAL, INK, INK, size=122)
    a1 = ease(prog(f, 705, 709)); a2 = ease(prog(f, 708, 712))
    def fn(d, P, k):
        if a1 > 0:
            x0, x1 = 185, 185 + 225 * a1
            d.rounded_rectangle([*P(x0, 775), *P(x1, 858)], int(28 * k), fill=INK + (255,))
            d.polygon([P(x0 + 22, 850), P(x0 + 14, 876), P(x0 + 52, 854)], fill=INK + (255,))
            for i, ln in enumerate((140, 110)):
                l = ln * ease(prog(f, 707 + i * 3, 712 + i * 3))
                if l > 5:
                    d.line([P(x0 + 36, 803 + i * 27), P(x0 + 36 + l, 803 + i * 27)], fill=PAPER + (255,), width=int(9 * k))
        if a2 > 0:
            x1 = 545
            x0 = x1 - 150 * a2
            d.rounded_rectangle([*P(x0, 878), *P(x1, 950)], int(30 * k), fill=PAPER + (255,))
            d.polygon([P(x1 - 20, 942), P(x1 - 12, 966), P(x1 - 48, 946)], fill=PAPER + (255,))
            for i in range(3):
                if f >= 711 + i * 2:
                    x = 438 + i * 33
                    d.ellipse([*P(x - 9, 905), *P(x + 9, 923)], fill=INK + (255,))
    aa_shape(im, (170, 760, 570, 975), fn)
    return im

def reveal(f):
    im = Image.new("RGBA", (W, H), PAPER + (255,))
    t = prog(f, 720, 723)
    w = text_sprite(NAME(INK))[1] / S
    sp = text_sprite(NAME(INK))[0]
    paste(im, sp, 350, 500, alpha=.5 + .5 * t, blur=6 * (1 - t))
    bx = 350 + w / 2 + 34
    ball(im, f, [(720, bx, 525), (726, bx, 525), (734, bx + 8, 450), (742, bx, 525), (752, bx + 6, 455)], BLUE)
    r = ease(prog(f, 720, 729))
    mix = eio(prog(f, 735, 740))
    blur = 10 * (1 - r) + 7 * math.sin(math.pi * mix)
    if mix < 1:
        person(im, SIL[INK], rise=r, blur=blur)
    if mix > 0:
        person(im, PERSON, alpha=mix, blur=blur)
    return im

def end(f):
    im = Image.new("RGBA", (W, H), INK + (255,))
    lines = prog(f, 772, 790)
    if f >= 772:
        grid(im, f, ys=(466, 813), grow=lines)
    if f < 764:                                   # expanding rings
        u = prog(f, 752, 764)
        for k, (d0, a0) in enumerate(((0, 1), (60, .6))):
            r = 150 + 620 * ease(u) - d0
            if r > 30:
                ImageDraw.Draw(im).ellipse([360 * S - r * S, 615 * S - r * S, 360 * S + r * S, 615 * S + r * S],
                                           outline=(int(17 + 90 * (1 - u) * a0),) * 3, width=int(2 + 10 * u))
    out = prog(f, 876, 884)
    u = eio(prog(f, 764, 772))
    ny = lerp(615, 595, u)
    pulse = 1 + .05 * math.sin(math.pi * prog(f, 755, 763))
    sp, w = text_sprite([("তন্ময় ", F(BL, 86), PAPER), ("কর", F(BB, 86), PAPER)])
    w /= S
    paste(im, sp, 345, ny, scale=pulse, alpha=1 - out)
    lg = prog(f, 764, 771)
    if lg > 0:
        s = ease(lg) * (1 + .12 * math.sin(math.pi * lg))
        n = int(150 * S)
        card = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle([0, 0, n - 1, n - 1], int(22 * S), fill=WHITE + (255,))
        k = min(n * .74 / LOGO.width, n * .82 / LOGO.height)
        g = LOGO.resize((int(LOGO.width * k), int(LOGO.height * k)), Image.LANCZOS)
        card.alpha_composite(g, ((n - g.width) // 2, (n - g.height) // 2))
        paste(im, card, 360, 362, scale=max(.05, s), alpha=1 - out)
    a = prog(f, 772, 778) * (1 - out)
    if a > 0:
        selbox(im, (345 - w / 2 - 24, ny - 56, 345 + w / 2 + 24, ny + 56), BLUE, alpha=a)
        text(im, ROLE, F(BR, 30), PAPER, 360, 690, alpha=a)
    b = prog(f, 786, 794) * (1 - out)
    if b > 0:
        text(im, "WhatsApp-এ “START” লিখুন", F(BR, 40), MINT, 360, 743 + 8 * (1 - b), alpha=b)
        text(im, "@gyanirman", F(BR, 30), PAPER, 360, 860, alpha=b * .8)
    bx = min(345 + w / 2 + 48, 700)
    keys = [(752, bx + 10, 540), (758, bx, 615), (765, bx + 6, 540), (774, bx, ny + 18)]
    for k in (800, 830, 858):
        keys += [(k, bx, 613), (k + 7, bx + 3, 572), (k + 14, bx, 613)]
    keys += [(878, bx, 613), (890, 660, 790), (897, 640, 1400)]
    ball(im, f, keys, BLUE, r=14)
    return im

def frame(f):
    if f < 81: return intro(f)
    if f < 133: return name_scene(f)
    if f < 232: return services(f)
    if f < 260: return name_wipe(f)
    if f < 312: return puzzle_words(f)
    if f < 401: return puzzle_big(f)
    if f < 434: return solve(f)
    if f < 640: return skills(f)
    if f < 656: return idea(f)
    if f < 672: return cta_design(f)
    if f < 688: return cta_build(f)
    if f < 704: return cta_animate(f)
    if f < 720: return cta_talk(f)
    if f < 752: return reveal(f)
    return end(f)

if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[2] == "stills":
        fs = [int(x) for x in sys.argv[3].split(",")]
        cols = 6
        sheet = Image.new("RGB", (cols * 270, ((len(fs) + cols - 1) // cols) * 480), (255, 0, 0))
        for i, f in enumerate(fs):
            sheet.paste(frame(f).convert("RGB").resize((270, 480)), ((i % cols) * 270 + 0, (i // cols) * 480))
        sheet.save("stills.png")
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", "30", "-i", "-", "-i", REF, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                          "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy",
                          "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
    for f in range(897):
        p.stdin.write(frame(f).convert("RGB").tobytes())
    p.stdin.close()
    sys.exit(p.wait())
