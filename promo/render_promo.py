"""26 s vertical course promo: voice-over, outlined Bangla captions, footage and motion graphics.

Run from the repository root:  python promo/render_promo.py OUT.mp4
                               python promo/render_promo.py stills 1,5,9   (times in seconds)
"""
import math, os, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H, FPS, DUR = 1080, 1920, 30, 26.0
NAVY, TEAL, DEEP, GOLD = (24, 18, 108), (35, 208, 172), (6, 58, 52), (232, 184, 66)
ORANGE, GREEN, INK, WHITE = (245, 134, 32), (66, 172, 74), (20, 22, 28), (255, 255, 255)
PR = "promo"

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, b: clamp((t - a) / (b - a))
ease = lambda u: 1 - (1 - u) ** 3
back = lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2

def F(size, w=700):
    f = ImageFont.truetype("fonts/BalooDa2.ttf", size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([w])
    return f

# ------------------------------------------------------------------ voice timing
LEAD = 0.25                              # silence before the narration starts
# (start, end) of each script line inside promo/voice/narration.wav, in seconds
LINES = [(0.00, 1.55), (1.92, 3.90), (4.25, 6.75), (6.95, 8.76), (9.07, 12.36),
         (12.95, 15.05), (15.12, 17.75), (18.40, 20.25), (20.56, 22.20)]
START = [LEAD + a for a, _ in LINES]
LEN = [b - a for a, b in LINES]
CUT = [0] + [s - 0.12 for s in START[1:]] + [DUR]     # scene i runs CUT[i]..CUT[i+1]
at = lambda sec: LEAD + sec                           # narration time -> video time

# ------------------------------------------------------------------ helpers
def put(base, sp, cx, cy, alpha=1.0, scale=1.0, angle=0.0):
    if alpha <= .004 or scale <= .01:
        return
    if scale != 1:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.LANCZOS)
    if angle:
        sp = sp.rotate(angle, Image.BICUBIC, expand=True)
    if alpha < 1:
        sp = sp.copy()
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(cx - sp.width / 2), int(cy - sp.height / 2)
    sx, sy = max(0, -x), max(0, -y)
    if sx < sp.width and sy < sp.height and x < W and y < H:
        base.alpha_composite(sp, (max(0, x), max(0, y)), (sx, sy))

def label(text, size, fill=WHITE, stroke=NAVY, sw=0, weight=800, shadow=False):
    f = F(size, weight)
    bb = f.getbbox(text, stroke_width=sw)
    pad = 20
    im = Image.new("RGBA", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    o = (pad - bb[0], pad - bb[1])
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((o[0], o[1] + 6), text, font=f, fill=(0, 0, 0, 150), stroke_width=sw, stroke_fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text(o, text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    return im

def chip(text, size, bg, fg=WHITE, padx=46, pady=20, radius=24):
    t = label(text, size, fg)
    im = Image.new("RGBA", (t.width + 2 * padx - 40, t.height + 2 * pady - 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius, fill=bg + (255,))
    im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2))
    return im

def extract(name, start, dur):
    d = f"{PR}/footage/frames/{name}_{int(start * 10)}"
    if not os.path.isdir(d):
        os.makedirs(d)
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f"{PR}/footage/{name}.mp4",
                        "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos", "-q:v", "2", f"{d}/%04d.jpg"], check=True)
    return sorted(os.path.join(d, x) for x in os.listdir(d))

def clip(frames, local):
    return Image.open(frames[min(int(local * FPS), len(frames) - 1)]).convert("RGBA")

def zoom(im, z, cx=.5, cy=.45):
    if z <= 1.001:
        return im
    w, h = im.width / z, im.height / z
    x, y = (im.width - w) * cx, (im.height - h) * cy
    return im.resize(im.size, Image.BICUBIC, box=(x, y, x + w, y + h))

def gray(im, k):
    return Image.blend(im, im.convert("L").convert("RGBA"), k) if k > 0 else im

def vgrad(c0, c1, h=H):
    a = np.linspace(0, 1, h)[:, None, None]
    g = np.array(c0) * (1 - a) + np.array(c1) * a
    return Image.fromarray(np.repeat(g.astype(np.uint8), W, axis=1)).convert("RGBA")

def shade(im, top, a):
    """darken from y=top downwards so captions stay readable."""
    g = np.zeros((H, 1), np.uint8)
    g[top:, 0] = (np.clip(np.linspace(0, 1.6, H - top), 0, 1) * a).astype(np.uint8)
    ov = Image.new("RGBA", (W, H), (4, 6, 20, 0))
    ov.putalpha(Image.fromarray(g).resize((W, H)))
    im.alpha_composite(ov)
    return im

def star(size):
    """original four-point chrome star."""
    n = size * 3
    c = n / 2
    pts = []
    for i in range(160):
        a = i / 160 * 2 * math.pi
        r = c * .96 * (abs(math.cos(2 * a)) ** 5 * .86 + .14)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    y, x = np.mgrid[0:n, 0:n] / n
    v = 165 + 80 * np.sin((x * 2.1 + y * 1.3) * 7) + 30 * np.sin((x - y) * 17)
    rgb = np.dstack([v * .95, v * .98, v * 1.04]).clip(40, 255).astype(np.uint8)
    im = Image.fromarray(rgb).convert("RGBA")
    im.putalpha(mask)
    return im.resize((size, size), Image.LANCZOS)

def paper():
    rng = np.random.default_rng(7)
    acc = np.zeros((H, W))
    for cell, amp in ((260, 16), (110, 10), (38, 4)):
        g = rng.normal(0, 1, (H // cell + 3, W // cell + 3)).astype(np.float32)
        im = Image.fromarray(g, "F").resize((W + 2 * cell, H + 2 * cell), Image.BICUBIC)
        a = np.array(im)[cell:cell + H, cell:cell + W]
        acc += np.abs(a) * amp
    lit = np.gradient(acc, axis=0) * 5 + np.gradient(acc, axis=1) * 5
    v = np.clip(234 + lit, 205, 250).astype(np.uint8)
    return Image.fromarray(v).convert("RGBA")

def grid_bg(col=(246, 246, 244)):
    im = Image.new("RGBA", (W, H), col + (255,))
    d = ImageDraw.Draw(im)
    for x in range(180, 901, 72):
        d.line([(x, 520), (x, 1380)], fill=(212, 212, 206, 255), width=2)
    for y in range(520, 1381, 72):
        d.line([(180, y), (900, y)], fill=(212, 212, 206, 255), width=2)
    return im

# ------------------------------------------------------------------ assets
STUDY_M = extract("study", 0.0, 3.9)
STUDY_W = extract("study", 4.05, 3.9)
CONF = extract("confused", 0.0, 3.9)
WORLD = extract("world", 0.4, 4.5)
_w = f"{PR}/footage/frames/package.png"
if not os.path.exists(_w):
    subprocess.run(["ffmpeg", "-v", "error", "-ss", "14", "-i", f"{PR}/footage/world.mp4", "-frames:v", "1", _w], check=True)
PACK = Image.open(_w).convert("RGBA").resize((W, H)).crop((200, 560, 880, 1265))
LOGO = Image.open("assets/logo.png").convert("RGBA")
PERSON = Image.open("assets/person.png").convert("RGBA")
PERSON = PERSON.resize((900, int(PERSON.height * 900 / PERSON.width)), Image.LANCZOS)
STAR_BIG, STAR_MED = star(520), star(420)
PAPER = paper()
GRID = grid_bg()

def logo_h(h):
    return LOGO.resize((int(LOGO.width * h / LOGO.height), h), Image.LANCZOS)

def watermark():
    im = Image.new("RGBA", (360, 130), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 10, 359, 119], 22, fill=(255, 255, 255, 235))
    l = logo_h(90)
    im.alpha_composite(l, (16, 20))
    d = ImageDraw.Draw(im)
    d.text((88, 62), "GYANIRMAN", font=F(40, 800), fill=(10, 92, 72, 255), anchor="ls")
    d.text((90, 100), "জ্ঞাননির্মাণ", font=F(32, 700), fill=INK + (255,), anchor="ls")
    return im

MARK = watermark()

# ------------------------------------------------------------------ captions
# (voice line, fraction of the line at which the caption appears, text rows, centre y)
CAPS = [(0, 0, ["চাকরি বা পড়াশোনা", "করছেন?"], 1330),
        (1, 0, ["নতুন Skill শেখার"], 1360), (1, .62, ["সময় পাচ্ছেন না?"], 1360),
        (2, 0, ["ভাবনা নেই!"], 1340), (2, .48, ["নিজের সুবিধা মতো", "শিখুন"], 1340),
        (3, 0, ["জ্ঞাননির্মাণে,", "বাংলা ভাষাতেই"], 1500),
        (5, 0, ["Supreme Package-এ", "২৬টি কোর্স"], 1500),
        (7, 0, ["নতুন ব্যাচ শুরু হচ্ছে"], 420)]

def captions(im, t):
    for i, (line, frac, rows, cy) in enumerate(CAPS):
        a = START[line] + frac * LEN[line]
        nxt = CAPS[i + 1] if i + 1 < len(CAPS) else None
        b = START[line] + nxt[1] * LEN[line] if nxt and nxt[0] == line else CUT[line + 1]
        if not a - .05 <= t < b:
            continue
        u = prog(t, a - .05, a + .2)
        for r, row in enumerate(rows):
            sp = label(row, 92, sw=11, shadow=True)
            put(im, sp, W / 2, cy + (r - (len(rows) - 1) / 2) * 118 + 26 * (1 - ease(u)), alpha=u, scale=.9 + .1 * back(u))

# ------------------------------------------------------------------ scenes
def s_job(t, l):
    im = zoom(clip(STUDY_M, l), 1.02 + .05 * l / 3)
    if l < .35:
        im = Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, .25 + .75 * l / .35)
    return shade(im, 1000, 150)

def s_notime(t, l):
    top = gray(zoom(clip(CONF, l).crop((0, 0, W, 940)), 1.02 + .08 * l / 3), .85 * prog(l, .5, 1.6))
    im = vgrad((14, 16, 60), (30, 20, 100))
    im.alpha_composite(top, (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 936, W, 948], fill=TEAL + (255,))
    cx, cy, r = 540, 1660, 190
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(245, 246, 250, 255), outline=GOLD + (255,), width=16)
    for k in range(12):
        a = k * math.pi / 6
        d.line([cx + 150 * math.sin(a), cy - 150 * math.cos(a), cx + 172 * math.sin(a), cy - 172 * math.cos(a)],
               fill=INK + (255,), width=8)
    for sp, ln, wd, col in ((9.0, 140, 10, (220, 60, 70)), (0.75, 100, 16, INK)):
        a = l * sp
        d.line([cx, cy, cx + ln * math.sin(a), cy - ln * math.cos(a)], fill=col + (255,), width=wd)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=INK + (255,))
    for k, (x, y) in enumerate(((230, 1640), (855, 1570), (880, 1780))):
        u = prog(l, .3 + .2 * k, .6 + .2 * k)
        put(im, label("?", 170, GOLD, sw=6), x, y + 14 * math.sin(l * 4 + k), alpha=u, scale=back(u) if u else 0,
            angle=12 * (-1) ** k)
    return im

def s_free(t, l):
    im = zoom(clip(STUDY_W, l), 1.08 - .06 * l / 3, .5, .35)
    im = ImageEnhance.Color(im).enhance(1.12)
    return shade(im, 1000, 150)

def s_brand(t, l):
    im = zoom(clip(WORLD, l * 1.5), 1.04 + .03 * l / 2)
    return shade(im, 1280, 120)

SKILLS = [("Digital Marketing", "ডিজিটাল মার্কেটিং", (40, 136, 240), "chart"),
          ("Freelancing", "ফ্রিল্যান্সিং", (20, 160, 128), "laptop"),
          ("AI Tools", "এআই টুলস", (124, 77, 230), "ai")]

def skill_icon(kind, col):
    n = 600
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n - 1], 130, fill=col + (255,))
    w = WHITE + (255,)
    if kind == "chart":
        for i, h in enumerate((130, 210, 300)):
            d.rounded_rectangle([130 + i * 130, 480 - h, 220 + i * 130, 480], 18, fill=w)
        d.line([(120, 250), (260, 160), (340, 210), (470, 100)], fill=GOLD + (255,), width=30, joint="curve")
        d.polygon([(500, 78), (420, 90), (482, 152)], fill=GOLD + (255,))
    elif kind == "laptop":
        d.rounded_rectangle([130, 130, 470, 370], 26, outline=w, width=28)
        d.rounded_rectangle([60, 395, 540, 445], 24, fill=w)
        d.text((300, 250), "₹", font=F(150, 800), fill=GOLD + (255,), anchor="mm")
    else:
        d.rounded_rectangle([150, 150, 450, 450], 50, outline=w, width=28)
        for k in range(4):
            p = 200 + k * 66
            for a, b in (((p, 80), (p, 150)), ((p, 450), (p, 520)), ((80, p), (150, p)), ((450, p), (520, p))):
                d.line([a, b], fill=w, width=20)
        d.text((300, 298), "AI", font=F(160, 800), fill=w, anchor="mm")
    return im

ICONS = [skill_icon(k, c) for _, _, c, k in SKILLS]

def s_skills(t, l):
    beats = [0, at(10.70) - CUT[4], at(11.50) - CUT[4]]     # digital marketing, freelancing, AI
    k = max(j for j in range(3) if l >= beats[j])
    since = l - beats[k]
    u = prog(since, 0, .28)
    en, bn, col, _ = SKILLS[k]
    im = GRID.copy()
    put(im, ICONS[k], 540 + 500 * (1 - ease(u)), 860 + 10 * math.sin(l * 4), scale=.95, angle=8 * (1 - u) - 3)
    put(im, label(en, 100, col, WHITE, 8), 540, 1360, alpha=u, scale=.8 + .2 * back(u))
    put(im, label(bn, 74, INK), 540, 1490, alpha=prog(since, .1, .35))
    for j in range(3):
        ImageDraw.Draw(im).ellipse([468 + j * 56, 1640, 500 + j * 56, 1672], fill=(col if j == k else (205, 205, 200)) + (255,))
    put(im, STAR_BIG, 20, 60, angle=l * 22)
    put(im, STAR_MED, 1070, 1870, angle=-l * 26)
    return im

def s_pack(t, l):
    im = vgrad((10, 96, 84), (2, 30, 28))
    u = prog(l, 0, .4)
    card = PACK.resize((900, int(900 * PACK.height / PACK.width)), Image.LANCZOS)
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([40, 40, card.width - 40, card.height - 40], 60, fill=255)
    card.putalpha(mask.filter(ImageFilter.GaussianBlur(28)))
    put(im, card, 540, 820 + 12 * math.sin(l * 3), scale=.6 + .4 * back(u), alpha=u)
    n = int(round(26 * ease(prog(l, .25, 1.2))))
    big = str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    u2 = prog(l, .25, .5)
    put(im, chip(f"{big}টি কোর্স", 110, GOLD, DEEP), 540, 270, alpha=u2, scale=.7 + .3 * back(u2))
    return im

def s_perks(t, l):
    im = zoom(clip(STUDY_M, 1.0 + l), 1.16, .5, .2)
    im = Image.blend(im, Image.new("RGBA", im.size, (6, 12, 40, 255)), .5)
    for k, (txt, col) in enumerate((("লাইভ ক্লাস", (220, 62, 72)), ("কুইজ", (40, 136, 240)), ("সার্টিফিকেট", GREEN))):
        a = max(0, at((15.62, 16.45, 17.22)[k]) - CUT[6] - .1)   # as each word is said
        u = prog(l, a, a + .3)
        if u > 0:
            put(im, chip(txt, 104, col), 540 + 700 * (1 - ease(u)) * (-1) ** k, 780 + k * 260, alpha=u,
                angle=(-3, 2.5, -2)[k])
    put(im, label("সঙ্গে থাকছে", 92, sw=11, shadow=True), 540, 480, alpha=prog(l, 0, .25))
    return im

def calendar():
    im = Image.new("RGBA", (620, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 30, 619, 559], 56, fill=WHITE + (255,))
    d.rounded_rectangle([0, 30, 619, 190], 56, fill=ORANGE + (255,))
    d.rectangle([0, 130, 619, 190], fill=ORANGE + (255,))
    for x in (150, 470):
        d.rounded_rectangle([x - 22, 0, x + 22, 90], 20, fill=INK + (255,))
    d.text((310, 120), "জানুয়ারি ২০২৭", font=F(72, 800), fill=WHITE + (255,), anchor="mm")
    d.text((310, 385), "১", font=F(330, 800), fill=DEEP + (255,), anchor="mm")
    return im

CAL = calendar()

def s_batch(t, l):
    im = GRID.copy()
    u = prog(l, .05, .45)
    put(im, CAL, 540, 800, alpha=u, scale=.6 + .4 * back(u), angle=4 * (1 - u))
    r = ease(prog(l, .2, .7))
    put(im, PERSON, 540, H - PERSON.height / 2 + (1 - r) * 500, alpha=r)
    put(im, STAR_MED, 30, 80, angle=l * 24)
    put(im, STAR_MED, 1060, 1180, scale=.6, angle=-l * 30)
    return im

def s_end(t, l):
    im = PAPER.copy()
    put(im, STAR_BIG, 10, 40, angle=l * 20)
    put(im, STAR_BIG, 1080, 1890, angle=-l * 18)
    u = prog(l, 0, .35)
    put(im, logo_h(300), 540, 420, alpha=u, scale=.6 + .4 * back(u))
    put(im, label("GYANIRMAN", 124, (10, 92, 72)), 540, 660, alpha=prog(l, .1, .4))
    put(im, label("জ্ঞাননির্মাণ", 82, INK), 540, 782, alpha=prog(l, .18, .48))
    for a, sp, y in ((.35, chip("Admissions Open", 76, ORANGE), 980), (.6, chip("Enroll Now", 76, GREEN), 1150),
                     (.85, label("WhatsApp-এ “START” লিখুন", 70, INK), 1345),
                     (1.05, label("@gyanirman", 54, (90, 94, 104), weight=600), 1470)):
        v = prog(l, a, a + .3)
        put(im, sp, 540, y + 30 * (1 - ease(v)), alpha=v, scale=1 + (.025 * math.sin(l * 6) if y == 1150 else 0))
    return im

SCENES = [s_job, s_notime, s_free, s_brand, s_skills, s_pack, s_perks, s_batch, s_end]

def scene(i, t):
    return SCENES[i](t, t - CUT[i])

def frame(t):
    i = max(k for k in range(9) if t >= CUT[k])
    im = scene(i, t)
    captions(im, t)
    if i < 8:
        put(im, MARK, W - 210, 110)
    d = t - CUT[i]
    if i and d < .22:                       # whip transition into the new scene
        u = ease(d / .22)
        old = scene(i - 1, CUT[i] - 1 / FPS)
        both = Image.new("RGBA", (W * 2, H))
        both.paste(old, (0, 0))
        both.paste(im, (W, 0))
        im = both.crop((int(W * u), 0, int(W * u) + W, H))
        k = int(70 * math.sin(math.pi * d / .22)) + 1
        im = im.resize((W // k + 1, H), Image.BOX).resize((W, H), Image.BICUBIC) if k > 3 else im
    return im.convert("RGB")

# ------------------------------------------------------------------ audio
SR = 44100

def soundtrack(path):
    n = int(DUR * SR)
    rng = np.random.default_rng(3)
    music = np.zeros(n)
    beat = 60 / 108

    def add(buf, at, sig):
        i = int(at * SR)
        if i < n:
            buf[i:i + len(sig)] += sig[:n - i]

    tt = lambda d: np.arange(int(d * SR)) / SR
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    x = tt(.22)
    kick = np.sin(2 * np.pi * (48 * x + 70 * (1 - np.exp(-x * 30)) / 30)) * np.exp(-x * 17)
    x = tt(.05)
    hat = np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 90)
    x = tt(.16)
    clap = rng.normal(0, 1, len(x)) * np.exp(-x * 30)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]     # Am F C G
    b = 0
    while b * beat < DUR - 1.2:
        at = b * beat
        ch = chords[(b // 4) % 4]
        add(music, at, .55 * kick)
        add(music, at + beat / 2, .06 * hat)
        if b % 2:
            add(music, at, .09 * clap)
        x = tt(beat * .9)
        add(music, at, .22 * np.sin(2 * np.pi * note(ch[0] - 12) * x) * np.exp(-x * 3))
        for j, step in enumerate((0, .5)):
            x = tt(.35)
            m = ch[(b * 2 + j) % 3] + 12
            add(music, at + step * beat, .085 * (np.sin(2 * np.pi * note(m) * x) + .3 * np.sin(4 * np.pi * note(m) * x))
                * np.exp(-x * 11))
        if b % 4 == 0:
            x = tt(beat * 4)
            pad = sum(np.sin(2 * np.pi * note(m) * x) for m in ch) / 3
            add(music, at, .09 * pad * np.minimum(1, x * 3) * np.minimum(1, (x[-1] - x) * 3))
        b += 1
    for c in CUT[1:-1]:                                    # whooshes on every cut
        x = tt(.36)
        noise = np.convolve(rng.normal(0, 1, len(x)), np.ones(9) / 9, "same")
        add(music, c - .2, .28 * noise * np.sin(np.pi * x / .36) ** 3)
    music *= np.minimum(1, np.arange(n) / (SR * .3)) * np.clip((n - np.arange(n)) / (SR * 1.3), 0, 1)

    voice = np.zeros(n)
    v, sr = sf.read(f"{PR}/voice/narration.wav")
    assert sr == SR
    add(voice, LEAD, v * (.85 / np.abs(v).max()))
    env = np.convolve(np.abs(voice), np.ones(int(.25 * SR)) / int(.25 * SR), "same")
    duck = 1 - .65 * np.clip(env / .05, 0, 1)
    mix = voice + music * duck * .75
    mix /= max(1.0, np.abs(mix).max() / .95)
    sf.write(path, np.stack([mix, mix], 1), SR)

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2].split(",")]
        sheet = Image.new("RGB", (6 * 270, ((len(ts) + 5) // 6) * 480), (255, 0, 0))
        for i, tm in enumerate(ts):
            sheet.paste(frame(tm).resize((270, 480)), ((i % 6) * 270, (i // 6) * 480))
        sheet.save(f"{PR}/footage/frames/stills.png")
        sys.exit()
    wav = f"{PR}/footage/frames/mix.wav"
    soundtrack(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", str(DUR), "-movflags", "+faststart",
                          sys.argv[1]], stdin=subprocess.PIPE)
    for f in range(int(DUR * FPS)):
        p.stdin.write(frame(f / FPS).tobytes())
    p.stdin.close()
    sys.exit(p.wait())
