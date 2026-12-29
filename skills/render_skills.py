"""16:9 kinetic-typography reel: "10 skills to learn before 2027" in Bangla.

Run from the repository root:  python skills/render_skills.py OUT.mp4
                               python skills/render_skills.py stills 0,3,7   (seconds)
Voice lines are skills/voice/lNN.wav with their lengths in skills/voice/lines.json.
"""
import json, math, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 1.5                                   # design canvas 1280x720, output 1920x1080
W, H, FPS = 1920, 1080, 30
TEXT, ACC, ACC2, DARK = (236, 229, 238), (146, 88, 160), (196, 140, 212), (52, 27, 52)
P = "skills/voice/"
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

LINES = json.load(open(P + "lines.json"))
START, t = [], 0.12
for i, (d, _) in enumerate(LINES):
    START.append(t)
    t += d + (0.16 if i != len(LINES) - 1 else 0)
DUR = round(t + 1.4, 2)
CUT = [0] + [s - 0.08 for s in START[1:]] + [DUR]

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, b: clamp((t - a) / (b - a))
ease = lambda u: 1 - (1 - u) ** 3
back = lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2

def F(size, w=800):
    f = ImageFont.truetype("fonts/BalooDa2.ttf", int(size * S), layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([w])
    return f

def put(base, sp, x, y, alpha=1.0, scale=1.0, blur=0.0):
    """centre sprite at design coords."""
    if alpha <= .004 or scale <= .01:
        return
    if scale != 1:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.LANCZOS)
    if blur > .3:
        p = int(blur * 3) + 2
        c = Image.new("RGBA", (sp.width + 2 * p, sp.height + 2 * p), (0, 0, 0, 0))
        c.paste(sp, (p, p))
        sp = c.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 1:
        sp = sp.copy()
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(x * S - sp.width / 2), int(y * S - sp.height / 2)
    sx, sy = max(0, -x), max(0, -y)
    if sx < sp.width and sy < sp.height and x < W and y < H:
        base.alpha_composite(sp, (max(0, x), max(0, y)), (sx, sy))

def words(text, size, color=TEXT, weight=800):
    f = F(size, weight)
    bb = f.getbbox(text)
    im = Image.new("RGBA", (bb[2] - bb[0] + 16, bb[3] - bb[1] + 16), color + (0,))
    ImageDraw.Draw(im).text((8 - bb[0], 8 - bb[1]), text, font=f, fill=color + (255,))
    return im

def pill(text, size, bg=ACC, fg=TEXT):
    w = words(text, size, fg)
    im = Image.new("RGBA", (w.width + int(34 * S), w.height + int(14 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], int(10 * S), fill=bg + (255,))
    im.alpha_composite(w, ((im.width - w.width) // 2, (im.height - w.height) // 2))
    return im

def pop(base, sp, x, y, l, at=0.0, rise=24, maxw=1180):
    u = prog(l, at, at + .26)
    if u <= 0:
        return
    k = min(1.0, maxw * S / sp.width)
    put(base, sp, x, y + rise * (1 - ease(u)), alpha=min(1, u * 1.6), scale=k * (.82 + .18 * back(u)), blur=7 * (1 - u))

# ------------------------------------------------------------------ background
def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((x - W * .46) / W, (y - H * .52) / H)
    glow = np.clip(1 - d * 1.35, 0, 1)[..., None]
    img = np.array((40, 19, 40), np.float32) + glow * np.array((34, 19, 38), np.float32)
    rays = (np.sin((x * .9 + y * 1.7) / 95) * np.sin((x * .4 - y) / 210))[..., None]
    img += rays * 4 * np.clip(1 - y / H, 0, 1)[..., None]
    img += np.random.default_rng(5).normal(0, 1.6, (H, W, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

BG = make_bg()
RNG = np.random.default_rng(11)
DOTS = [(RNG.uniform(0, 1280), RNG.uniform(0, 720), RNG.uniform(1, 3.2), RNG.uniform(6, 22), RNG.uniform(0, 6)) for _ in range(46)]

def background(t):
    im = BG.copy()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x, y, r, v, ph in DOTS:
        yy = (y - v * t) % 720
        a = int(60 + 50 * math.sin(t * 1.7 + ph))
        d.ellipse([(x - r) * S, (yy - r) * S, (x + r) * S, (yy + r) * S], fill=(225, 190, 235, a))
    im.alpha_composite(layer)
    return im

def ring(im, x, y, u, r0=30, r1=260):
    if not 0 < u < 1:
        return
    r = (r0 + (r1 - r0) * ease(u)) * S
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([x * S - r, y * S - r, x * S + r, y * S + r],
                                  outline=(240, 225, 245, int(170 * (1 - u))), width=4)
    im.alpha_composite(layer)

# ------------------------------------------------------------------ icons
def icon(kind):
    n = 512
    im = Image.new("RGBA", (n, n), TEXT + (0,))
    d = ImageDraw.Draw(im)
    c = TEXT + (255,)
    L = lambda pts, w=20: d.line(pts, fill=c, width=w, joint="curve")
    R = lambda box, r=30, w=20: d.rounded_rectangle(box, r, outline=c, width=w)
    E = lambda box, w=20: d.ellipse(box, outline=c, width=w)
    if kind == "ai":
        R([140, 140, 372, 372], 34); d.text((256, 256), "AI", font=F(80), fill=c, anchor="mm")
        for p in (190, 256, 322):
            L([(p, 70), (p, 140)]); L([(p, 372), (p, 442)]); L([(70, p), (140, p)]); L([(372, p), (442, p)])
    elif kind == "chart":
        for i, h in enumerate((110, 180, 260)):
            R([105 + i * 115, 430 - h, 180 + i * 115, 430], 10)
        L([(90, 230), (200, 140), (280, 180), (420, 70)]); L([(350, 68), (422, 68), (422, 140)])
    elif kind == "video":
        R([80, 180, 432, 420], 30); L([(80, 180), (100, 100), (445, 75), (432, 150), (80, 180)])
        for x in (160, 250, 340): L([(x, 96), (x + 50, 165)], 16)
        d.polygon([(215, 240), (215, 360), (325, 300)], outline=c, width=20)
    elif kind == "design":
        L([(256, 50), (380, 260), (325, 390), (187, 390), (132, 260), (256, 50)]); L([(256, 60), (256, 235)], 16)
        E([224, 232, 288, 296]); R([180, 420, 332, 465], 10)
    elif kind == "copy":
        R([100, 70, 350, 440], 26)
        for y in (150, 215, 280): L([(150, y), (290, y)], 18)
        L([(270, 400), (290, 335), (420, 205), (465, 250), (335, 380), (270, 400)])
    elif kind == "social":
        R([70, 90, 442, 370], 70); L([(150, 366), (130, 450), (240, 370)])
        L([(256, 310), (170, 220), (172, 175), (215, 160), (256, 195), (297, 160), (340, 175), (342, 220), (256, 310)])
    elif kind == "link":
        d.arc([60, 200, 260, 400], 60, 320, fill=c, width=34); d.arc([250, 110, 450, 310], 240, 140, fill=c, width=34)
        L([(180, 310), (332, 200)], 34)
    elif kind == "laptop":
        R([110, 110, 402, 320], 26); L([(50, 370), (462, 370), (430, 420), (82, 420), (50, 370)])
        L([(215, 170), (170, 215), (215, 260)]); L([(297, 170), (342, 215), (297, 260)])
    elif kind == "brand":
        E([176, 60, 336, 220]); d.arc([90, 250, 422, 590], 180, 360, fill=c, width=20); L([(90, 420), (422, 420)])
        star = [(256 + r * math.cos(a), 340 + r * math.sin(a)) for i in range(10)
                for r, a in [(52 if i % 2 == 0 else 22, -math.pi / 2 + i * math.pi / 5)]]
        d.polygon(star, fill=c)
    elif kind == "sales":
        E([70, 100, 390, 420]); E([150, 180, 310, 340]); d.ellipse([205, 235, 255, 285], fill=c)
        L([(232, 258), (440, 60)]); L([(370, 58), (442, 58), (442, 130)])
    elif kind == "cap":
        d.polygon([(256, 110), (480, 205), (256, 300), (32, 205)], outline=c, width=20)
        L([(130, 250), (130, 370), (256, 420), (382, 370), (382, 250)]); L([(440, 222), (440, 360)])
    return im

SKILLS = [("এআই টুলস ও", "অটোমেশন", "AI TOOLS & AUTOMATION", "ai"),
          ("ডিজিটাল", "মার্কেটিং", "DIGITAL MARKETING", "chart"),
          ("ভিডিও", "এডিটিং", "VIDEO EDITING", "video"),
          ("গ্রাফিক", "ডিজাইন", "GRAPHIC DESIGN", "design"),
          ("কপিরাইটিং", "", "COPYWRITING", "copy"),
          ("সোশ্যাল মিডিয়া", "ম্যানেজমেন্ট", "SOCIAL MEDIA MANAGEMENT", "social"),
          ("অ্যাফিলিয়েট", "মার্কেটিং", "AFFILIATE MARKETING", "link"),
          ("ফ্রিল্যান্সিং", "", "FREELANCING", "laptop"),
          ("পার্সোনাল", "ব্র্যান্ডিং", "PERSONAL BRANDING", "brand"),
          ("সেলস", "স্কিল", "SALES SKILL", "sales")]
ICONS = [icon(s[3]) for s in SKILLS]
CAP = icon("cap")

def small(ic, px):
    return ic.resize((int(px * S), int(px * S)), Image.LANCZOS)

def logo_round(px):
    n = int(px * S)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, n - 1, n - 1], fill=(250, 250, 250, 255))
    g = Image.open("assets/logo.png").convert("RGBA")
    k = n * .72 / g.height
    g = g.resize((int(g.width * k), int(g.height * k)), Image.LANCZOS)
    im.alpha_composite(g, ((n - g.width) // 2, (n - g.height) // 2))
    return im

LOGO = logo_round(84)

def arrow_dots(im, x0, x1, y, u):
    d = ImageDraw.Draw(im)
    end = x0 + (x1 - x0) * ease(u)
    x = x0
    while x < end:
        d.ellipse([(x - 4) * S, (y - 4) * S, (x + 4) * S, (y + 4) * S], fill=TEXT + (255,))
        x += 18
    if u >= 1:
        d.line([(x1 - 14) * S, (y - 13) * S, (x1 + 4) * S, y * S, (x1 - 14) * S, (y + 13) * S], fill=TEXT + (255,), width=6)

# ------------------------------------------------------------------ scenes
def hook(im, l):
    # everything is on screen from frame 0 so the first frame works as the thumbnail
    u = prog(l, 0, .3)
    put(im, pill("থামুন!", 108, (214, 58, 92)), 640, 135, scale=1.22 - .22 * ease(u))
    put(im, words("আপনার বয়স কি", 62), 640, 285)
    jig = 1 + .05 * math.sin(math.pi * prog(l, .9, 1.3))
    put(im, words("১৮", 220), 355, 455, scale=jig)
    arrow_dots(im, 505, 765, 455, prog(l, .25, 1.0))
    put(im, words("৩০", 220), 925, 455, scale=1 + .05 * math.sin(math.pi * prog(l, 1.6, 2.0)))
    pop(im, pill("বছরের মধ্যে?", 54), 640, 625, l, 1.7)
    ring(im, 355, 455, prog(l, .9, 1.6))
    ring(im, 925, 455, prog(l, 1.6, 2.3))

def ten(im, l):
    pop(im, words("তাহলে এই", 52, ACC2), 640, 150, l, 0)
    pop(im, words("১০টা স্কিল", 170), 640, 300, l, .12)
    pop(im, pill("শেখা শুরু করুন", 62), 640, 455, l, .6)
    for i, ic in enumerate(ICONS):
        pop(im, small(ic, 54), 185 + i * 101, 610, l, .8 + i * .1, rise=30)

def year(im, l, L):
    pop(im, words("কারণ", 52, ACC2), 640, 130, l, 0)
    pop(im, words("২০২৭", 250), 640, 300, l, .1)
    u = prog(l, .35, L - .45)
    pct = int(100 * (1 - (1 - u) ** 2))
    d = ImageDraw.Draw(im)
    x0, x1, y = 290, 990, 480
    d.rounded_rectangle([x0 * S, y * S, x1 * S, (y + 20) * S], 15, outline=(150, 120, 156, 255), width=3)
    if pct > 1:
        d.rounded_rectangle([x0 * S, y * S, (x0 + (x1 - x0) * pct / 100) * S, (y + 20) * S], 15, fill=ACC2 + (255,))
    put(im, words("২০২৭ লোড হচ্ছে", 28, ACC2), x0 + 100, 445)
    put(im, words(f"{pct}%".translate(BN), 32), x1 - 35, 445)
    pop(im, pill("শুরু হতে চলেছে", 58), 640, 600, l, L * .5)
    ring(im, 640, 300, prog(l, L - .55, L))

def degree(im, l):
    pop(im, words("আজ শুধু ডিগ্রি থাকলেই", 72), 640, 160, l, 0)
    pop(im, pill("যথেষ্ট নয়!", 104), 640, 305, l, .5)
    pop(im, small(CAP, 170), 400, 520, l, .8)
    pop(im, words("+", 110, ACC2), 560, 515, l, 1.1)
    pop(im, pill("স্কিল চাই", 80, (232, 224, 236), DARK), 815, 520, l, 1.3)

def follow(im, l, L):
    pop(im, words("তবে তার আগে", 54, ACC2), 640, 125, l, 0)
    pop(im, pill("ফলো করুন", 100), 640, 250, l, .15)
    u = prog(l, .35, .7)
    if u <= 0:
        return
    card = Image.new("RGBA", (int(470 * S), int(260 * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, card.width - 1, card.height - 1], int(26 * S), fill=(232, 224, 236, 255))
    card.alpha_composite(LOGO, (int(36 * S), int(36 * S)))
    d.text((140 * S, 74 * S), "gyanirman", font=F(40), fill=DARK + (255,), anchor="ls")
    d.text((140 * S, 112 * S), "জ্ঞাননির্মাণ", font=F(28, 600), fill=ACC + (255,), anchor="ls")
    done = l >= L * .72
    d.rounded_rectangle([36 * S, 160 * S, 434 * S, 224 * S], int(14 * S), fill=(ACC2 if done else DARK) + (255,))
    d.text((235 * S, 192 * S), "Following" if done else "Follow", font=F(34), fill=TEXT + (255,), anchor="mm")
    put(im, card, 640, 505 + 90 * (1 - ease(u)), alpha=u)
    m = ease(prog(l, L * .4, L * .72))
    if m > 0:
        x, y = 980 - 300 * m, 690 - 175 * m
        press = .85 if done and l < L * .72 + .12 else 1
        cur = Image.new("RGBA", (90, 110), (0, 0, 0, 0))
        ImageDraw.Draw(cur).polygon([(8, 6), (8, 86), (30, 68), (46, 104), (66, 95), (50, 61), (78, 58)],
                                    fill=(255, 255, 255, 255), outline=(30, 20, 30, 255), width=5)
        put(im, cur, x + 25, y + 35, scale=press)
    ring(im, 660, 535, prog(l, L * .72, L * .72 + .55), 20, 170)

def skill(im, i, l, L):
    a, b, en, _ = SKILLS[i]
    u = ease(prog(l, 0, .24))
    out = prog(l, L - .12, L)
    dx = 420 * (1 - u) - 420 * out
    al = min(1, prog(l, 0, .16) * 1.0) * (1 - out)
    ghost = words(f"{i+1:02d}".translate(BN), 430, ACC2)
    put(im, ghost, 1020 + dx * .5, 340, alpha=.10 * al)
    box = Image.new("RGBA", (int(330 * S), int(330 * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rounded_rectangle([0, 0, box.width - 1, box.height - 1], int(44 * S), fill=(255, 255, 255, 26),
                        outline=(235, 215, 242, 120), width=3)
    ic = small(ICONS[i], 210)
    reveal = int(ic.height * ease(prog(l, .08, .5)))
    if reveal > 0:
        box.alpha_composite(ic.crop((0, 0, ic.width, reveal)), ((box.width - ic.width) // 2, (box.height - ic.height) // 2))
    put(im, box, 300 + dx, 345 + 6 * math.sin(l * 4), alpha=al, scale=.8 + .2 * back(prog(l, 0, .3)))
    tag = pill(f"স্কিল {i+1:02d}".translate(BN), 36)
    x = 545
    put(im, tag, x + tag.width / S / 2 + dx, 205, alpha=al)
    rows = [r for r in (a, b) if r]
    size = 108 if max(len(r) for r in rows) <= 11 else 92
    for j, row in enumerate(rows):
        v = prog(l, .1 + j * .1, .36 + j * .1)
        sp = words(row, size)
        k = min(1, 660 * S / sp.width)
        y = (355 if len(rows) == 1 else 300 + j * 112)
        put(im, sp, x + sp.width * k / S / 2 + dx + 40 * (1 - ease(v)), y, alpha=v * (1 - out), scale=k, blur=6 * (1 - v))
    sub = words(en, 30, ACC2, 700)
    put(im, sub, x + sub.width / S / 2 + dx, 500, alpha=prog(l, .3, .55) * (1 - out))
    d = ImageDraw.Draw(im)
    for j in range(10):
        cx = 640 + (j - 4.5) * 34
        r = 8 if j == i else 4.5
        d.ellipse([(cx - r) * S, (650 - r) * S, (cx + r) * S, (650 + r) * S],
                  fill=(TEXT if j <= i else (125, 98, 130)) + (255,))
    ring(im, 300, 345, prog(l, .2, .8), 60, 250)

def outro(im, l):
    pop(im, words("আপনি কোনটা আগে শিখবেন?", 76), 640, 115, l, 0)
    pop(im, pill("কমেন্টে নম্বরটা লিখুন", 70), 640, 250, l, .5)
    for i in range(10):
        x, y = 368 + (i % 5) * 136, 380 + (i // 5) * 112
        hot = int(l * 6) % 10 == i
        chip = Image.new("RGBA", (int(110 * S), int(90 * S)), (0, 0, 0, 0))
        d = ImageDraw.Draw(chip)
        d.rounded_rectangle([0, 0, chip.width - 1, chip.height - 1], int(18 * S),
                            fill=(ACC2 if hot else (255, 255, 255))[:3] + (255 if hot else 30,), outline=(235, 215, 242, 140), width=3)
        d.text((chip.width / 2, chip.height / 2), str(i + 1).translate(BN), font=F(52), fill=(DARK if hot else TEXT) + (255,), anchor="mm")
        pop(im, chip, x, y, l, .7 + i * .06)
    u = prog(l, 1.5, 1.9)
    put(im, LOGO, 420, 632, alpha=u)
    put(im, words("@gyanirman  •  জ্ঞাননির্মাণ", 38), 720, 632 + 20 * (1 - ease(u)), alpha=u)

def frame(t):
    i = max(k for k in range(len(LINES)) if t >= CUT[k])
    l, L = t - CUT[i], CUT[i + 1] - CUT[i]
    im = background(t)
    if i == 0: hook(im, l)
    elif i == 1: ten(im, l)
    elif i == 2: year(im, l, L)
    elif i == 3: degree(im, l)
    elif i == 4: follow(im, l, L)
    elif i < 15: skill(im, i - 5, l, L)
    else: outro(im, l)
    if 0 < i < 5 or i == 15:                 # zoom-through between the big text scenes
        u = prog(l, 0, .18)
        if u < 1:
            z = 1 + .14 * (1 - ease(u))
            w, h = W / z, H / z
            im = im.resize((W, H), Image.BILINEAR, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
            im = im.filter(ImageFilter.GaussianBlur(7 * (1 - u)))
    return im.convert("RGB")

# ------------------------------------------------------------------ audio
SR = 44100

def soundtrack(path):
    n = int(DUR * SR)
    rng = np.random.default_rng(9)
    music, voice = np.zeros(n), np.zeros(n)
    beat = 60 / 112

    def add(buf, at, sig):
        i = max(0, int(at * SR))
        if i < n:
            buf[i:i + len(sig)] += sig[:n - i]

    tt = lambda d: np.arange(int(d * SR)) / SR
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    x = tt(.2)
    kick = np.sin(2 * np.pi * (46 * x + 80 * (1 - np.exp(-x * 30)) / 30)) * np.exp(-x * 18)
    x = tt(.04)
    hat = np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 100)
    chords = [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)]          # Dm Bb F C
    b = 0
    while b * beat < DUR - 1.0:
        at, ch = b * beat, chords[(b // 4) % 4]
        add(music, at, .5 * kick)
        add(music, at + beat / 2, .065 * hat)
        add(music, at + beat * .75, .03 * hat)
        x = tt(beat * .9)
        add(music, at + beat / 2, .2 * np.sin(2 * np.pi * note(ch[0] - 12) * x) * np.exp(-x * 4))
        x = tt(.25)
        for q in (0, .5):
            m = ch[(b + int(q * 2)) % 3] + 24
            add(music, at + q * beat, .055 * np.sin(2 * np.pi * note(m) * x) * np.exp(-x * 16))
        if b % 4 == 0:
            x = tt(beat * 4)
            pad = sum(np.sin(2 * np.pi * note(m + 12) * x) for m in ch) / 3
            add(music, at, .07 * pad * np.minimum(1, x * 3) * np.minimum(1, (x[-1] - x) * 3))
        b += 1
    for k, c in enumerate(CUT[1:-1], 1):
        x = tt(.3)
        noise = np.convolve(rng.normal(0, 1, len(x)), np.ones(7) / 7, "same")
        add(music, c - .16, .24 * noise * np.sin(np.pi * x / .3) ** 3)
        if 5 <= k < 15:                                        # rising "ding" per skill
            x = tt(.3)
            add(music, c + .02, .12 * np.sin(2 * np.pi * note(74 + (k - 5)) * x) * np.exp(-x * 14))
    x = tt(.45)                                                # hook impact
    add(music, 0.0, .8 * np.sin(2 * np.pi * (38 * x + 90 * (1 - np.exp(-x * 14)) / 14)) * np.exp(-x * 7))
    music *= np.clip((n - np.arange(n)) / (SR * 1.2), 0, 1)

    for i, s in enumerate(START):
        v, sr = sf.read(f"{P}l{i:02d}.wav")
        v = np.interp(np.arange(int(len(v) * SR / sr)) * sr / SR, np.arange(len(v)), v)
        add(voice, s, v * .85 / max(1e-6, np.abs(v).max()))
    env = np.convolve(np.abs(voice), np.ones(SR // 4) / (SR // 4), "same")
    mix = voice + music * (1 - .62 * np.clip(env / .05, 0, 1)) * .75
    mix /= max(1.0, np.abs(mix).max() / .95)
    sf.write(path, np.stack([mix, mix], 1), SR)

if __name__ == "__main__":
    tmp = tempfile.gettempdir()
    if sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2].split(",")]
        sheet = Image.new("RGB", (4 * 480, ((len(ts) + 3) // 4) * 270), (0, 255, 0))
        for i, tm in enumerate(ts):
            sheet.paste(frame(tm).resize((480, 270)), ((i % 4) * 480, (i // 4) * 270))
        sheet.save(sys.argv[3])
        sys.exit()
    print("duration", DUR)
    wav = f"{tmp}/skills_mix.wav"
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
