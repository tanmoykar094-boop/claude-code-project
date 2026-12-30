"""33 s vertical course showcase with original 2D book mascots and an instrumental track.

Run from the repository root:
    python courses/render_courses.py OUT.mp4 [--wa "+91 ..."] [--no-offer]
    python courses/render_courses.py stills 0,4,8 sheet.png
"""
import math, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 33.0
INSTAGRAM, FACEBOOK = "@Tanmoy_gyanirman", "Tanmoy learn & earn"
WHATSAPP, OFFER = None, True
if "--wa" in sys.argv:
    i = sys.argv.index("--wa")
    WHATSAPP = sys.argv[i + 1]
    del sys.argv[i:i + 2]
if "--no-offer" in sys.argv:
    sys.argv.remove("--no-offer")
    OFFER = False

YELLOW, WHITE, INK = (255, 221, 30), (255, 255, 255), (38, 18, 30)
RED, DARKRED = (190, 6, 8), (140, 0, 6)

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, b: clamp((t - a) / (b - a))
ease = lambda u: 1 - (1 - u) ** 3
back = lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2
shade = lambda c, k: tuple(int(clamp(v * k, 0, 255)) for v in c)

def F(size, w=800):
    f = ImageFont.truetype("fonts/BalooDa2.ttf", int(size), layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([w])
    return f

def words(text, size, fill=YELLOW, sw=9, stroke=(90, 0, 10), w=800, maxw=1000):
    f = F(size, w)
    bb = f.getbbox(text, stroke_width=sw)
    if bb[2] - bb[0] > maxw:
        f = F(size * maxw / (bb[2] - bb[0]), w)
        bb = f.getbbox(text, stroke_width=sw)
    im = Image.new("RGBA", (bb[2] - bb[0] + 30, bb[3] - bb[1] + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = (15 - bb[0], 15 - bb[1])
    if sw:
        d.text((o[0], o[1] + 9), text, font=f, fill=(0, 0, 0, 90), stroke_width=sw, stroke_fill=(0, 0, 0, 90))
    d.text(o, text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    return im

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

# ------------------------------------------------------------------ backgrounds
def clouds(d, y, col, edge):
    rng = np.random.default_rng(8)
    for k in range(16):
        x, r = k * 76 + rng.uniform(-20, 20), rng.uniform(80, 140)
        d.ellipse([x - r, y - r * .7 + rng.uniform(-30, 30), x + r, y + r], fill=col, outline=edge, width=6)
    d.rectangle([0, y + 60, W, H], fill=col)

def comic_bg(t):
    im = Image.new("RGBA", (W, H), DARKRED + (255,))
    d = ImageDraw.Draw(im)
    for k in range(22):
        a = k / 22 * 2 * math.pi + t * .14
        d.polygon([(540, 900), (540 + 1800 * math.cos(a), 900 + 1800 * math.sin(a)),
                   (540 + 1800 * math.cos(a + .13), 900 + 1800 * math.sin(a + .13))], fill=RED + (255,))
    for y in range(0, 520, 34):                       # halftone dots
        r = 8 * (1 - y / 520)
        for x in range((y // 34 % 2) * 17, W, 34):
            d.ellipse([x - r, y - r, x + r, y + r], fill=(100, 0, 8, 255))
    clouds(d, 1710, (240, 226, 200, 255), (120, 70, 50, 255))
    return im

def play_bg():
    im = Image.new("RGBA", (W, H), (246, 196, 120, 255))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(21)
    cols = [(236, 108, 132), (120, 190, 214), (250, 222, 110), (170, 140, 214), (255, 244, 232), (140, 200, 140)]
    for _ in range(70):
        x, y, r = rng.uniform(0, W), rng.uniform(0, 1350), rng.uniform(40, 120)
        c, ctr = cols[rng.integers(len(cols))], cols[rng.integers(len(cols))]
        for k in range(6):
            a = k * math.pi / 3
            d.ellipse([x + r * .7 * math.cos(a) - r * .55, y + r * .7 * math.sin(a) - r * .55,
                       x + r * .7 * math.cos(a) + r * .55, y + r * .7 * math.sin(a) + r * .55], fill=c + (255,))
        d.ellipse([x - r * .45, y - r * .45, x + r * .45, y + r * .45], fill=ctr + (255,))
    im = im.filter(ImageFilter.GaussianBlur(5))
    d = ImageDraw.Draw(im)
    d.ellipse([-400, 1470, W + 400, 2600], fill=(108, 164, 76, 255))
    d.ellipse([220, 1650, 860, 1760], fill=(78, 126, 58, 255))
    return im

PLAY = play_bg()

# ------------------------------------------------------------------ mascot
SS = 2
MW, MH = 900, 1180                                    # mascot canvas in output pixels

def mascot(t, color, title, sub, prop, mood=0):
    im = Image.new("RGBA", (MW * SS, MH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda *v: [a * SS for a in v]
    step = math.sin(t * 5.2)
    bob = abs(math.cos(t * 5.2)) * 16
    ol = shade(color, .42) + (255,)

    def limb(pts, width, col):
        q = [(x * SS, y * SS) for x, y in pts]
        d.line(q, fill=ol, width=(width + 12) * SS, joint="curve")
        d.line(q, fill=col + (255,), width=width * SS, joint="curve")
        for x, y in (q[0], q[-1]):
            r = width * SS / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))

    def shoe(x, y, flip):
        d.rounded_rectangle(P(x - 78 + 22 * flip, y - 42, x + 78 + 22 * flip, y + 36), 36 * SS, fill=(226, 52, 56, 255), outline=(90, 10, 20, 255), width=6 * SS)
        d.rounded_rectangle(P(x - 82 + 22 * flip, y + 14, x + 82 + 22 * flip, y + 48), 16 * SS, fill=WHITE + (255,), outline=(90, 10, 20, 255), width=5 * SS)
        for k in range(3):
            d.line(P(x - 26 + 26 * k + 22 * flip, y - 36, x - 8 + 26 * k + 22 * flip, y - 8), fill=WHITE + (255,), width=8 * SS)

    # legs
    for side, sx in ((-1, 355), (1, 545)):
        lift = max(0, step * side) * 45
        foot = (sx + side * 22, 1085 - lift)
        limb([(sx, 860 - bob), (sx + side * 26, 975 - bob - lift * .6), foot], 52, shade(color, .82))
        shoe(foot[0], foot[1], side)

    # book body: back cover, pages, front cover
    top, bot, left, right = 150 - bob, 890 - bob, 215, 665
    d.rounded_rectangle(P(left + 52, top - 36, right + 52, bot - 26), 34 * SS, fill=shade(color, .6) + (255,), outline=ol, width=7 * SS)
    d.polygon(P(right - 8, top + 6, right + 46, top - 26, right + 46, bot - 34, right - 8, bot - 4), fill=(252, 246, 230, 255), outline=ol)
    for k in range(1, 6):
        x = right - 8 + k * 9
        d.line(P(x, top + 6 - k * 5, x, bot - 6 - k * 5), fill=(196, 184, 160, 255), width=2 * SS)
    grad = np.linspace(1.22, .82, int((bot - top) * SS))[:, None, None]
    body = Image.fromarray(np.clip(np.array(color) * grad, 0, 255).astype(np.uint8).repeat(int((right - left) * SS), 1))
    m = Image.new("L", body.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, body.width - 1, body.height - 1], 36 * SS, fill=255)
    im.paste(body, (left * SS, int(top * SS)), m)
    d.rounded_rectangle(P(left, top, right, bot), 36 * SS, outline=ol, width=8 * SS)
    d.line(P(left + 34, top + 14, left + 34, bot - 14), fill=shade(color, .72) + (255,), width=8 * SS)

    # face
    blink = (t % 2.7) < .12
    look = math.sin(t * 1.7) * 11
    ey = top + 140
    for ex in (355, 525):
        if blink:
            d.arc(P(ex - 60, ey - 30, ex + 60, ey + 40), 20, 160, fill=INK + (255,), width=13 * SS)
        else:
            d.ellipse(P(ex - 62, ey - 76, ex + 62, ey + 76), fill=WHITE + (255,), outline=ol, width=7 * SS)
            d.ellipse(P(ex - 33 + look, ey - 30, ex + 33 + look, ey + 46), fill=(40, 96, 170, 255))
            d.ellipse(P(ex - 19 + look, ey - 14, ex + 19 + look, ey + 30), fill=INK + (255,))
            d.ellipse(P(ex - 14 + look, ey - 18, ex + 4 + look, ey), fill=WHITE + (255,))
        lift = 14 * math.sin(t * 2.4 + (ex > 440))
        d.arc(P(ex - 62, ey - 140 - lift, ex + 62, ey - 56 - lift), 210, 330, fill=INK + (255,), width=17 * SS)
    open_ = 46 + 16 * math.sin(t * 6) * (mood == 0)
    d.chord(P(355, top + 190, 525, top + 260 + open_), 0, 180, fill=(110, 16, 34, 255), outline=ol, width=6 * SS)
    d.rectangle(P(372, top + 228 + open_ / 2 - 20, 508, top + 228 + open_ / 2 - 3), fill=WHITE + (255,))
    for cx in (290, 590):
        d.ellipse(P(cx - 32, top + 225, cx + 32, top + 262), fill=(255, 130, 130, 170))

    # cover label
    d.rounded_rectangle(P(262, top + 350, 618, bot - 46), 30 * SS, fill=(255, 252, 244, 255), outline=ol, width=6 * SS)
    cy = top + 350 + (bot - 46 - top - 350) / 2
    for txt, size, dy, col in ((title, 76, -50, shade(color, .55)), (sub, 76, 36, shade(color, .55)), ("GYANIRMAN", 34, 118, (10, 92, 72))):
        if not txt:
            continue
        if not sub and dy == -50:
            dy = -8
        f = F(size * SS)
        s = min(1, 320 * SS / f.getlength(txt))
        d.text((440 * SS, (cy + dy) * SS), txt, font=F(size * SS * s), fill=col + (255,), anchor="mm")

    # arms and gloves
    wave = math.sin(t * 7) * 34
    hands = []
    for side, sh in ((-1, (left + 6, 560 - bob)), (1, (right + 30, 540 - bob))):
        if side == 1:
            hand = (785 + wave * .5, 345 - bob + abs(wave) * .4)
            elbow = (790, 540 - bob)
        else:
            hand = (105, 700 - bob + step * 16)
            elbow = (110, 560 - bob)
        limb([sh, elbow, hand], 44, color)
        hands.append(hand)
    for x, y in hands:
        for dx, dy, r in ((-34, -40, 25), (2, -52, 26), (36, -38, 25), (0, 0, 52)):
            d.ellipse(P(x + dx - r, y + dy - r, x + dx + r, y + dy + r), fill=WHITE + (255,), outline=ol, width=6 * SS)

    # prop held in the low hand, or worn on the head
    x, y = hands[0]
    gold = (252, 196, 40, 255)
    if prop == "megaphone":
        d.polygon(P(x - 70, y - 62, x + 96, y - 150, x + 96, y + 30, x - 70, y - 4), fill=gold, outline=ol, width=7 * SS)
        d.ellipse(P(x + 72, y - 150, x + 122, y + 30), fill=(230, 80, 60, 255), outline=ol, width=7 * SS)
        for k in range(3):
            a = -0.55 + k * .55
            r = 60 + 24 * ((t * 3) % 1)
            d.line(P(x + 130 + math.cos(a) * 14, y - 60 + math.sin(a) * 50, x + 130 + math.cos(a) * r, y - 60 + math.sin(a) * (r + 40)), fill=gold, width=11 * SS)
    elif prop == "laptop":
        d.rounded_rectangle(P(x - 100, y - 130, x + 80, y - 10), 14 * SS, fill=(60, 66, 84, 255), outline=ol, width=6 * SS)
        d.rectangle(P(x - 82, y - 114, x + 62, y - 26), fill=(150, 224, 255, 255))
        d.text(((x - 10) * SS, (y - 70) * SS), "₹", font=F(70 * SS), fill=(20, 90, 70, 255), anchor="mm")
        d.rounded_rectangle(P(x - 122, y - 12, x + 102, y + 14), 10 * SS, fill=(190, 196, 208, 255), outline=ol, width=5 * SS)
    elif prop == "coin":
        for k in range(3):
            yy = y - 62 - k * 30
            d.ellipse(P(x - 62, yy - 34, x + 62, yy + 34), fill=gold, outline=(150, 100, 0, 255), width=7 * SS)
        d.text((x * SS, (y - 122) * SS), "₹", font=F(56 * SS), fill=(120, 76, 0, 255), anchor="mm")
    elif prop == "robot":
        d.rounded_rectangle(P(x - 74, y - 160, x + 74, y - 34), 38 * SS, fill=(214, 222, 236, 255), outline=ol, width=7 * SS)
        d.line(P(x, y - 160, x, y - 200), fill=ol, width=9 * SS)
        d.ellipse(P(x - 16, y - 226, x + 16, y - 194), fill=(255, 90, 90, 255) if (t * 3) % 1 < .5 else gold)
        for ex in (-30, 30):
            d.ellipse(P(x + ex - 17, y - 122, x + ex + 17, y - 88), fill=(40, 200, 230, 255))
        d.text((x * SS, (y - 60) * SS), "AI", font=F(34 * SS), fill=INK + (255,), anchor="mm")
    elif prop == "cap":
        yy = top - 34
        d.rectangle(P(360, yy - 30, 530, yy + 34), fill=(30, 30, 44, 255))
        d.polygon(P(445, yy - 110, 640, yy - 46, 445, yy + 14, 250, yy - 46), fill=(44, 44, 64, 255), outline=WHITE, width=5 * SS)
        sway = math.sin(t * 4) * 18
        d.line(P(445, yy - 46, 610 + sway * .3, yy - 30, 612 + sway, yy + 70), fill=gold, width=10 * SS)
        d.ellipse(P(590 + sway, yy + 60, 634 + sway, yy + 112), fill=gold)
    elif prop == "crown":
        yy = top - 8
        d.polygon(P(320, yy, 300, yy - 126, 376, yy - 62, 440, yy - 150, 504, yy - 62, 580, yy - 126, 560, yy), fill=gold, outline=(150, 90, 0, 255), width=8 * SS)
        for px, py, c in ((300, -126, (230, 50, 60)), (440, -150, (60, 170, 240)), (580, -126, (230, 50, 60))):
            d.ellipse(P(px - 18, yy + py - 18, px + 18, yy + py + 18), fill=c + (255,))
    return im.resize((MW, MH), Image.LANCZOS)

# ------------------------------------------------------------------ segments
# start, end, colour, cover title, cover sub, prop, heading, description rows
COURSES = [
    (3.0, 7.0, (46, 134, 214), "ডিজিটাল", "মার্কেটিং", "megaphone", "ডিজিটাল মার্কেটিং", ["সোশ্যাল মিডিয়া, অ্যাড আর কন্টেন্ট দিয়ে", "অনলাইনে প্রচার করতে শিখুন"]),
    (7.0, 11.0, (30, 162, 132), "ফ্রিল্যান্সিং", "", "laptop", "ফ্রিল্যান্সিং", ["স্কিল থেকে পোর্টফোলিও,", "পোর্টফোলিও থেকে ক্লায়েন্ট"]),
    (11.0, 15.0, (236, 130, 36), "অ্যাফিলিয়েট", "মার্কেটিং", "coin", "অ্যাফিলিয়েট মার্কেটিং", ["প্রোডাক্ট প্রোমোট করে", "কমিশন পাওয়ার পদ্ধতি বুঝুন"]),
    (15.0, 19.0, (130, 86, 214), "এআই ও", "অটোমেশন", "robot", "এআই ও অটোমেশন", ["AI টুল দিয়ে কাজ করুন", "আরও দ্রুত ও সহজে"]),
]
PACKS = [
    (19.0, 23.5, (38, 92, 200), "Advance", "১৬ কোর্স", "cap", "Advance Package", "১৬টি কোর্স", "১৪,৯৯৯", "৮,৯৯৯"),
    (23.5, 28.0, (16, 140, 108), "Supreme", "২৬ কোর্স", "crown", "Supreme Package", "২৬টি কোর্স", "২৬,৯৯৯", "১৫,৯৯৯"),
]
T_END = 28.0

def intro(t):
    im = comic_bg(t)
    for k, (txt, size, y, at) in enumerate((("পরিচয় করুন", 150, 640, .0), ("আমাদের", 170, 850, .5), ("কোর্স", 300, 1140, .95))):
        u = prog(t, at, at + .4)
        if u > 0:
            put(im, words(txt, size, sw=13), 540, y, scale=.35 + .65 * back(u), alpha=min(1, u * 2), angle=6 + math.sin(t * 4 + k))
    put(im, words("GYANIRMAN • জ্ঞাননির্মাণ", 70, WHITE, 6), 540, 250, alpha=prog(t, .2, .6))
    put(im, words("নতুন ব্যাচ ১ জানুয়ারি ২০২৭", 66, WHITE, 6), 540, 1500, alpha=prog(t, 1.6, 2.0))
    return im

def course(t, c):
    a, b, color, title, sub, prop, head, desc = c
    l = t - a
    show = l >= 1.1
    im = comic_bg(t) if show else PLAY.copy()
    enter = ease(prog(l, 0, .7))
    m = mascot(t, color, title, sub, prop)
    zoom = 1.0 if show else 1.08 + .05 * l
    put(im, m, 540 + (1 - enter) * 900, 1020 if show else 1080, scale=zoom * (.9 if show else 1.0), angle=2 * math.sin(t * 2.6))
    if show:
        u = prog(l, 1.1, 1.45)
        put(im, words(head, 130, sw=12), 540, 240, scale=.5 + .5 * back(u), angle=4)
        panel = Image.new("RGBA", (1010, 230), (0, 0, 0, 0))
        ImageDraw.Draw(panel).rounded_rectangle([0, 0, 1009, 229], 44, fill=(255, 251, 240, 255), outline=(110, 20, 20, 255), width=8)
        g = prog(l, 1.3, 1.65)
        put(im, panel, 540, 1785, alpha=g, scale=.85 + .15 * back(g))
        for k, row in enumerate(desc):
            v = prog(l, 1.5 + k * .25, 1.85 + k * .25)
            put(im, words(row, 60, INK, 0), 540, 1745 + k * 80 + 30 * (1 - ease(v)), alpha=v)
    return im

def pack(t, p):
    a, b, color, title, sub, prop, head, count, old, new = p
    l = t - a
    im = comic_bg(t)
    enter = ease(prog(l, 0, .6))
    put(im, mascot(t, color, title, sub, prop), 540 - (1 - enter) * 900, 880, scale=.82, angle=2 * math.sin(t * 2.6))
    u = prog(l, .2, .6)
    put(im, words(head, 130, sw=12), 540, 170, scale=.5 + .5 * back(u), angle=4, alpha=min(1, u * 2))
    put(im, words(f"{count}  •  লাইভ ক্লাস  •  সার্টিফিকেট", 56, WHITE, 6), 540, 310, alpha=prog(l, .5, .9))
    card = Image.new("RGBA", (920, 390), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, 919, 389], 50, fill=(255, 250, 238, 255), outline=(110, 20, 20, 255), width=9)
    if OFFER:
        d.text((250, 92), f"₹{old}", font=F(86, 600), fill=(130, 110, 110, 255), anchor="mm")
        w = F(86, 600).getlength(f"₹{old}")
        d.line([250 - w / 2 - 8, 96, 250 - w / 2 - 8 + (w + 16) * prog(l, 1.3, 1.6), 80], fill=(220, 30, 30, 255), width=11)
        d.text((660, 92), "অফার মূল্য", font=F(66), fill=(10, 92, 72, 255), anchor="mm")
        d.text((460, 228), f"₹{new}", font=F(190), fill=RED + (255,), anchor="mm")
        d.text((460, 348), "৩১ ডিসেম্বর ২০২৬ পর্যন্ত", font=F(52), fill=INK + (255,), anchor="mm")
    else:
        d.text((460, 140), "ভর্তি চলছে", font=F(150), fill=RED + (255,), anchor="mm")
        d.text((460, 300), "দাম জানতে মেসেজ করুন", font=F(68), fill=INK + (255,), anchor="mm")
    v = prog(l, .8, 1.2)
    beat = 1 + .025 * math.sin(l * 8) if l > 1.8 else 1
    put(im, card, 540, 1590 + 60 * (1 - ease(v)), alpha=v, scale=beat)
    return im

def icon_instagram(n=130):
    k = 3
    y, x = np.mgrid[0:n * k, 0:n * k] / (n * k)
    u = np.clip((x + 1 - y) / 2, 0, 1)[..., None]
    grad = Image.fromarray(((1 - u) * (250, 165, 50) + u * (150, 45, 190)).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", grad.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, n * k - 1, n * k - 1], 34 * k, fill=255)
    grad.putalpha(m)
    d = ImageDraw.Draw(grad)
    d.rounded_rectangle([24 * k, 24 * k, 106 * k, 106 * k], 24 * k, outline=WHITE, width=9 * k)
    d.ellipse([46 * k, 46 * k, 84 * k, 84 * k], outline=WHITE, width=9 * k)
    d.ellipse([85 * k, 34 * k, 97 * k, 46 * k], fill=WHITE)
    return grad.resize((n, n), Image.LANCZOS)

def icon_facebook(n=130):
    im = Image.new("RGBA", (n * 3, n * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n * 3 - 1, n * 3 - 1], fill=(24, 119, 242, 255))
    d.text((n * 1.65, n * 1.72), "f", font=F(n * 3), fill=WHITE, anchor="mm")
    return im.resize((n, n), Image.LANCZOS)

def icon_whatsapp(n=130):
    k = 3
    im = Image.new("RGBA", (n * k, n * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n * k - 1, n * k - 1], fill=(37, 200, 96, 255))
    d.ellipse([26 * k, 24 * k, 108 * k, 106 * k], outline=WHITE, width=9 * k)
    d.polygon([(30 * k, 82 * k), (22 * k, 112 * k), (52 * k, 102 * k)], fill=WHITE)
    d.arc([47 * k, 40 * k, 101 * k, 92 * k], 105, 180, fill=WHITE, width=13 * k)
    for x, y in ((51, 55), (75, 87)):
        d.ellipse([(x - 8) * k, (y - 9) * k, (x + 8) * k, (y + 9) * k], fill=WHITE)
    return im.resize((n, n), Image.LANCZOS)

def row(icon, label, value):
    im = Image.new("RGBA", (960, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 959, 189], 48, fill=(255, 255, 255, 255), outline=(225, 214, 220, 255), width=4)
    im.alpha_composite(icon, (32, 30))
    d.text((195, 72), label, font=F(46, 600), fill=(112, 100, 112, 255), anchor="ls")
    s = min(1, 730 / F(76).getlength(value))
    d.text((195, 154), value, font=F(76 * s), fill=INK + (255,), anchor="ls")
    return im

ROWS = [row(icon_whatsapp(), "WhatsApp-এ মেসেজ করুন", WHATSAPP or "“START” লিখে পাঠান"),
        row(icon_instagram(), "Instagram-এ ফলো করুন", INSTAGRAM),
        row(icon_facebook(), "Facebook-এ ফলো করুন", FACEBOOK)]
LOGO = Image.open("assets/logo.png").convert("RGBA")
LOGO = LOGO.resize((int(LOGO.width * 300 / LOGO.height), 300), Image.LANCZOS)

def ending(l):
    im = Image.new("RGBA", (W, H), (238, 241, 244, 255))
    def pop(sp, y, at):
        u = prog(l, at, at + .4)
        put(im, sp, 540, y + 50 * (1 - ease(u)), alpha=min(1, u * 1.6), scale=.85 + .15 * back(u))
    pop(LOGO, 300, 0)
    pop(words("GYANIRMAN", 170, (10, 92, 72), 0), 570, .2)
    pop(words("জ্ঞাননির্মাণ", 100, INK, 0), 730, .35)
    pop(words("ভর্তি চলছে — আজই যোগাযোগ করুন", 66, (200, 20, 30), 0), 890, .7)
    for k, r in enumerate(ROWS):
        pop(r, 1100 + k * 225, 1.0 + k * .3)
    pop(words("শিখুন নিজের ভাষায়, নিজের গতিতে", 58, (90, 84, 96), 0, w=600), 1800, 2.0)
    return im

def scene(t):
    if t < 3.0:
        return intro(t)
    for c in COURSES:
        if t < c[1]:
            return course(t, c)
    for p in PACKS:
        if t < p[1]:
            return pack(t, p)
    return ending(t - T_END)

CUTS = [c[0] for c in COURSES] + [p[0] for p in PACKS] + [T_END]

def frame(t):
    im = scene(t)
    for c in CUTS:                                       # flash wipe at each new section
        d = t - c
        if 0 <= d < .25:
            u = ease(d / .25)
            old = scene(c - 1 / FPS)
            r = int(2200 * u)
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).ellipse([540 - r, 960 - r, 540 + r, 960 + r], fill=255)
            im = Image.composite(im, old, m)
    return im.convert("RGB")

# ------------------------------------------------------------------ music
def soundtrack(path):
    """bright, steady instrumental: marimba melody, plucked chords, bass, light percussion."""
    sr = 44100
    n = int(DUR * sr)
    rng = np.random.default_rng(12)
    mix = np.zeros(n)
    beat = 60 / 112
    tt = lambda d: np.arange(int(d * sr)) / sr
    note = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(at, sig):
        i = max(0, int(at * sr))
        if i < n:
            mix[i:i + len(sig)] += sig[:n - i]

    def marimba(m, at, amp):
        x = tt(.7)
        f = note(m)
        add(at, amp * np.minimum(1, x * 300) * (np.sin(2 * np.pi * f * x) * np.exp(-x * 7)
            + .35 * np.sin(2 * np.pi * f * 3.93 * x) * np.exp(-x * 22)))

    def pluck(m, at, amp):
        x = tt(.5)
        add(at, amp * np.exp(-x * 9) * sum(np.sin(2 * np.pi * note(m) * k * x) / k ** 1.6 for k in range(1, 6)))

    chords = [(48, (60, 64, 67)), (43, (59, 62, 67)), (45, (60, 64, 69)), (41, (60, 65, 69))]   # C G Am F
    tunes = [[76, 0, 79, 76, 72, 0, 74, 76], [74, 0, 79, 74, 71, 0, 72, 74],
             [72, 0, 76, 81, 79, 0, 76, 72], [77, 0, 76, 72, 74, 0, 72, 0]]
    x = tt(.18)
    kick = np.sin(2 * np.pi * (50 * x + 60 * (1 - np.exp(-x * 30)) / 30)) * np.exp(-x * 18)
    x = tt(.05)
    shaker = np.diff(rng.normal(0, 1, len(x) + 1)) * np.sin(np.pi * x / .05)
    x = tt(.13)
    clap = np.convolve(rng.normal(0, 1, len(x)), [1, -.8], "same") * np.exp(-x * 34)
    bar = 0
    while bar * 4 * beat < DUR - 1.5:
        at = bar * 4 * beat
        root, ch = chords[bar % 4]
        for b in range(4):
            if bar >= 1:
                if b in (0, 2):
                    add(at + b * beat, .36 * kick)
                else:
                    add(at + b * beat, .07 * clap)
            add(at + (b + .5) * beat, .045 * shaker)
            add(at + (b + .25) * beat, .02 * shaker)
            for k, m in enumerate(ch):
                pluck(m, at + (b + .5) * beat + k * .012, .045)
        for b, m in ((0, root), (1.5, root), (2, root + 7), (3, root + 12)):
            x = tt(beat * .9)
            add(at + b * beat, .17 * (np.sin(2 * np.pi * note(m) * x) + .3 * np.sin(4 * np.pi * note(m) * x)) * np.exp(-x * 4) * np.minimum(1, x * 80))
        for k, m in enumerate(tunes[bar % 4]):
            if m and bar >= 1:
                marimba(m, at + k * beat / 2, .17)
        x = tt(beat * 4)
        pad = sum(np.sin(2 * np.pi * note(m) * x) for m in ch) / 3
        add(at, .055 * pad * np.minimum(1, x * 2) * np.minimum(1, (x[-1] - x) * 3))
        bar += 1
    for c in CUTS:
        x = tt(.4)
        noise = np.convolve(rng.normal(0, 1, len(x)), np.ones(8) / 8, "same")
        add(c - .22, .2 * noise * np.sin(np.pi * x / .4) ** 3)
        for k, m in enumerate((84, 88, 91)):
            marimba(m, c + .05 + k * .07, .1)
    for k, m in enumerate((72, 76, 79, 84)):
        marimba(m, DUR - 2.0 + k * .12, .2)
    mix *= np.clip((n - np.arange(n)) / (sr * 1.2), 0, 1)
    mix /= np.abs(mix).max() / .9
    sf.write(path, np.stack([mix, mix], 1), sr)

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2].split(",")]
        sheet = Image.new("RGB", (6 * 270, ((len(ts) + 5) // 6) * 480), (0, 255, 0))
        for i, tm in enumerate(ts):
            sheet.paste(frame(tm).resize((270, 480)), ((i % 6) * 270, (i // 6) * 480))
        sheet.save(sys.argv[3])
        sys.exit()
    wav = f"{tempfile.gettempdir()}/courses_mix.wav"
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
