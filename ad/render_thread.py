"""21 s vertical ad: a golden thread drops from the Gyanirman quill and the camera
follows it through six skills, a tagline, the course advertisement and social handles.

Run from the repository root:  python ad/render_thread.py OUT.mp4 [--fb "Facebook page name"]
                               python ad/render_thread.py stills 0,3,7 sheet.png
Needs promo/footage/world.mp4 for the package artwork.
"""
import math, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 21.5
RED, DEEPRED = (176, 8, 34), (112, 12, 28)
YELLOW, WHITE, INK = (255, 222, 33), (255, 255, 255), (40, 4, 10)
GAP = 1500                                   # vertical distance between stops on the thread

FB = None
if "--fb" in sys.argv:
    i = sys.argv.index("--fb")
    FB = sys.argv[i + 1]
    del sys.argv[i:i + 2]

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, b: clamp((t - a) / (b - a))
ease = lambda u: 1 - (1 - u) ** 3
eio = lambda u: 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
back = lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2

def F(size, wght=800, wdth=82):
    f = ImageFont.truetype("fonts/AnekBangla.ttf", size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([wght, wdth])
    return f

def words(text, size, color=WHITE, wght=800, wdth=82, maxw=960):
    f = F(size, wght, wdth)
    bb = f.getbbox(text)
    if bb[2] - bb[0] > maxw:
        f = F(int(size * maxw / (bb[2] - bb[0])), wght, wdth)
        bb = f.getbbox(text)
    im = Image.new("RGBA", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), color + (0,))
    d = ImageDraw.Draw(im)
    d.text((20 - bb[0], 26 - bb[1]), text, font=f, fill=(60, 0, 10, 110))
    d.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=color + (255,))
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

# ------------------------------------------------------------------ assets
def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((x - W / 2) / W, (y - H * .45) / H)
    k = np.clip(1.12 - d * .55, 0, 1.1)[..., None]
    img = np.array(RED, np.float32) * k + np.random.default_rng(2).normal(0, 1.5, (H, W, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

BG = make_bg()
LOGO = Image.open("assets/logo.png").convert("RGBA")

def quill(h):
    """the logo feather in cream, used as the pen the thread flows from."""
    g = LOGO.resize((int(LOGO.width * h / LOGO.height), h), Image.LANCZOS)
    lum = np.array(g.convert("L"), np.float32)
    lum = 170 + 85 * (lum - lum.min()) / max(1, np.ptp(lum))
    rgb = np.dstack([lum, lum * .95, lum * .82]).clip(0, 255).astype(np.uint8)
    out = Image.fromarray(rgb).convert("RGBA")
    out.putalpha(g.getchannel("A"))
    return out

QUILL = quill(620)
_a = np.array(QUILL.getchannel("A"))
_ys, _xs = np.nonzero(_a > 128)
TIP = (int(_xs[_ys.argmax()]), int(_ys.max()))       # lowest opaque pixel = nib

def burst(seed):
    """straight-line star of stitches that holds each word."""
    im = Image.new("RGBA", (1000, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    cx, cy = 500, 350
    tips = [(cx, 10), (cx + 470, cy + rng.uniform(-40, 40)), (cx, 690), (cx - 470, cy + rng.uniform(-40, 40))]
    for i in range(4):
        a, b = tips[i], tips[(i + 1) % 4]
        for k in range(1, 9):
            u = k / 9
            p = (a[0] + (cx - a[0]) * u, a[1] + (cy - a[1]) * u)
            q = (cx + (b[0] - cx) * u, cy + (b[1] - cy) * u)
            d.line([p, q], fill=(255, 236, 190, 70), width=2)
        d.line([(cx, cy), a], fill=(255, 240, 205, 120), width=3)
    return im

SKILLS = [("গ্রাফিক", "ডিজাইন।"), ("ভিডিও", "এডিটিং।"), ("ডিজিটাল", "মার্কেটিং।"),
          ("ফ্রিল্যান্সিং।", ""), ("অ্যাফিলিয়েট", "মার্কেটিং।"), ("এআই ও", "অটোমেশন।")]
BURSTS = [burst(i) for i in range(6)]
SPRITES = []
for i, (a, b) in enumerate(SKILLS):
    if not b:
        SPRITES.append([(words(a, 230, YELLOW), 0)])
    elif i % 2 == 0:                                   # small white over big yellow
        SPRITES.append([(words(a, 150), -105), (words(b, 230, YELLOW), 70)])
    else:                                              # big yellow over small white
        SPRITES.append([(words(a, 230, YELLOW), -70), (words(b, 150), 115)])

def package(sec):
    path = f"{tempfile.gettempdir()}/pack_{sec}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(sec), "-i", "promo/footage/world.mp4",
                    "-frames:v", "1", path], check=True)
    im = Image.open(path).convert("RGBA").resize((W, H)).crop((200, 560, 880, 1265))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([14, 14, im.width - 14, im.height - 14], 56, fill=255)
    im.putalpha(mask.filter(ImageFilter.GaussianBlur(5)))
    return im.resize((470, int(470 * im.height / im.width)), Image.LANCZOS)

ADV, SUP = package(11.6), package(14.0)

def chip(text, size, bg, fg, padx=44, h=None):
    t = words(text, size, fg, wdth=90)
    im = Image.new("RGBA", (t.width + 2 * padx, h or t.height + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 30, fill=bg + (255,))
    im.alpha_composite(t, (padx, (im.height - t.height) // 2))
    return im

def insta_icon(n=120):
    k = 4
    im = Image.new("RGBA", (n * k, n * k), (0, 0, 0, 0))
    y, x = np.mgrid[0:n * k, 0:n * k] / (n * k)
    t = np.clip((x + (1 - y)) / 2, 0, 1)[..., None]
    col = (1 - t) * np.array((250, 160, 50)) + t * np.array((150, 50, 190))
    grad = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, n * k - 1, n * k - 1], 30 * k, fill=255)
    im.paste(grad, (0, 0), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([22 * k, 22 * k, 98 * k, 98 * k], 22 * k, outline=WHITE, width=8 * k)
    d.ellipse([42 * k, 42 * k, 78 * k, 78 * k], outline=WHITE, width=8 * k)
    d.ellipse([78 * k, 31 * k, 89 * k, 42 * k], fill=WHITE)
    return im.resize((n, n), Image.LANCZOS)

def fb_icon(n=120):
    k = 4
    im = Image.new("RGBA", (n * k, n * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n * k - 1, n * k - 1], fill=(24, 119, 242, 255))
    d.text((66 * k, 68 * k), "f", font=F(110 * k, 800, 100), fill=WHITE, anchor="mm")
    return im.resize((n, n), Image.LANCZOS)

def social_row(icon, label, handle):
    im = Image.new("RGBA", (900, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 899, 169], 42, fill=(255, 255, 255, 245))
    im.alpha_composite(icon, (28, 25))
    d.text((180, 62), label, font=F(44, 600, 95), fill=(110, 100, 110, 255), anchor="ls")
    size = 70
    while F(size, 800, 90).getlength(handle) > 690:
        size -= 2
    d.text((180, 134), handle, font=F(size, 800, 90), fill=INK + (255,), anchor="ls")
    return im

ROWS = [social_row(insta_icon(), "Instagram-এ ফলো করুন", "@Tanmoy_gyanirman")]
if FB:
    ROWS.append(social_row(fb_icon(), "Facebook-এ ফলো করুন", FB))

# ------------------------------------------------------------------ camera
# stops along the thread: 0 hook, 1-6 skills, 7 tagline
ARRIVE = [0.0, 1.75, 3.25, 4.75, 6.25, 7.75, 9.25, 10.9]
MOVE = .42

def camera(t):
    y = 0.0
    for i in range(1, len(ARRIVE)):
        y += GAP * eio(prog(t, ARRIVE[i] - MOVE, ARRIVE[i] + .06))
    return y

def thread_scene(t):
    cam = camera(t)
    im = BG.copy()
    d = ImageDraw.Draw(im)
    # quill at the top of the world, thread drawn from its nib
    qx, qy = 540, 470
    nib = (qx - QUILL.width / 2 + TIP[0], qy - QUILL.height / 2 + TIP[1] - cam)
    end = nib[1] + ease(prog(t, 0, .9)) * (H - nib[1]) if t < .9 else H
    sway = lambda y: 540 + (nib[0] - 540) * math.exp(-max(0, y - nib[1]) / 260) + 3 * math.sin((y + cam) / 170 + t * 3)
    last = 7 * GAP + 420 - cam                          # where the thread fans into roots
    stop = min(end, last, H)
    top = max(0, nib[1])
    if stop > top:
        pts = [(sway(y), y) for y in np.arange(top, stop, 12)] + [(sway(stop), stop)]
        d.line(pts, fill=(255, 244, 222, 255), width=7, joint="curve")
    if last < H:                                        # root network under the tagline
        grow = ease(prog(t, ARRIVE[7] - .2, ARRIVE[7] + .7))
        for k in range(-5, 6):
            pts = []
            for j in range(16):
                u = j / 15 * grow
                pts.append((540 + k * 118 * u ** 2.2, last + 260 * u))
            d.line(pts, fill=(255, 236, 200, 150), width=3)
        for r in (.45, .65, .85, 1.0):
            if grow >= r:
                d.line([(540 + k * 118 * r ** 2.2, last + 260 * r) for k in range(-5, 6)], fill=(255, 236, 200, 90), width=2)
    if nib[1] > -50:
        put(im, QUILL, qx, qy - cam, angle=2.5 * math.sin(t * 3))
    # hook text on the first screen
    if cam < H:
        put(im, words("আপনার পরের", 130), 540, 1130 - cam, scale=1.12 - .12 * ease(prog(t, 0, .35)))
        put(im, words("স্কিল কোনটা?", 230, YELLOW), 540, 1360 - cam, scale=1.15 - .15 * ease(prog(t, 0, .45)))
    for i in range(6):
        cy = (i + 1) * GAP + 930 - cam
        if not -700 < cy < H + 700:
            continue
        u = prog(t, ARRIVE[i + 1] - .22, ARRIVE[i + 1] + .22)
        put(im, BURSTS[i], 540, cy, alpha=ease(u), scale=.6 + .4 * ease(u))
        tilt = 3.5 if i % 2 == 0 else -3
        wob = 1 + .025 * math.sin(t * 5 + i)
        for sp, dy in SPRITES[i]:
            put(im, sp, 540, cy + dy, scale=(.7 + .3 * back(u)) * wob, angle=tilt, alpha=min(1, u * 2))
    base = 7 * GAP - cam
    if base < H:
        for text, size, col, y, at in (("ভাগ্যের অপেক্ষায়", 118, WHITE, 800, 0), ("ভবিষ্যৎ তৈরি হয় না।", 118, WHITE, 940, .15),
                                       ("তৈরি হয়", 200, YELLOW, 1160, .45), ("স্কিল দিয়ে।", 230, YELLOW, 1385, .65)):
            u = prog(t, ARRIVE[7] + at - .1, ARRIVE[7] + at + .3)
            put(im, words(text, size, col), 540, base + y + 700 + 40 * (1 - ease(u)) - 700, alpha=u)
    # vertical motion blur while travelling
    speed = abs(camera(t + .5 / FPS) - camera(t - .5 / FPS))
    k = int(speed * .5)
    if k > 6:
        step = max(2, k // 12)
        im = im.resize((W, max(1, H // step)), Image.BOX).resize((W, H), Image.BICUBIC)
    return im

def ad_scene(l):
    im = Image.new("RGBA", (W, H), DEEPRED + (255,))
    d = ImageDraw.Draw(im)
    for k in range(14):
        a = k / 14 * 2 * math.pi + l * .12
        d.polygon([(540, 760), (540 + 1600 * math.cos(a), 760 + 1600 * math.sin(a)),
                   (540 + 1600 * math.cos(a + .17), 760 + 1600 * math.sin(a + .17))], fill=(128, 14, 32, 255))
    def pop(sp, x, y, at, **kw):
        u = prog(l, at, at + .32)
        put(im, sp, x, y + 45 * (1 - ease(u)), alpha=min(1, u * 1.5), scale=.85 + .15 * back(u), **kw)
    pop(words("GYANIRMAN  •  জ্ঞাননির্মাণ", 68, WHITE, 700, 95), 540, 130, 0)
    pop(words("নতুন ব্যাচ শুরু", 160), 540, 310, .1)
    pop(chip("১ জানুয়ারি ২০২৭ থেকে", 104, YELLOW, INK), 540, 495, .3)
    for art, name, count, x, at, tilt in ((ADV, "Advance", "১৬টি কোর্স", 280, .55, 3), (SUP, "Supreme", "২৬টি কোর্স", 800, .75, -3)):
        pop(art, x, 850 + 8 * math.sin(l * 3 + at * 9), at, angle=tilt)
        pop(words(name, 76, WHITE, 800, 90), x, 1150, at + .1)
        pop(words(count, 98, YELLOW), x, 1265, at + .2)
    pop(words("লাইভ ক্লাস  •  কুইজ  •  সার্টিফিকেট", 74, WHITE, 700), 540, 1440, 1.2)
    pulse = 1 + .035 * math.sin(l * 7) if l > 1.9 else 1
    u = prog(l, 1.45, 1.8)
    put(im, chip("ভর্তি চলছে — আজই যোগ দিন", 92, WHITE, DEEPRED), 540, 1600, alpha=u, scale=pulse * (.85 + .15 * back(u)))
    pop(words("WhatsApp-এ “START” লিখে পাঠান", 70, WHITE, 700), 540, 1760, 1.75)
    return im

def social_scene(l):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    drop = ease(prog(l, 0, .5))
    d.line([(540, 0), (540, 250 * drop)], fill=(255, 244, 222, 255), width=7)
    def pop(sp, y, at, scale=1.0):
        u = prog(l, at, at + .32)
        put(im, sp, 540, y + 45 * (1 - ease(u)), alpha=min(1, u * 1.5), scale=scale * (.85 + .15 * back(u)))
    pop(quill(300), 420, .05)
    pop(words("GYANIRMAN", 190, WHITE, 800, 85), 700, .15)
    pop(words("জ্ঞাননির্মাণ", 130, YELLOW), 880, .25)
    for k, row in enumerate(ROWS):
        pop(row, 1130 + k * 200, .45 + k * .2)
    y = 1130 + len(ROWS) * 200
    pop(words("WhatsApp-এ “START” লিখুন", 84, YELLOW), y + 30, 1.0)
    pop(words("সেভ করুন, বন্ধুকে শেয়ার করুন", 68, WHITE, 700), y + 170, 1.25)
    return im

T_AD, T_SOC = 13.4, 17.8

def frame(t):
    if t < T_AD:
        im = thread_scene(t)
    elif t < T_SOC:
        im = ad_scene(t - T_AD)
    else:
        im = social_scene(t - T_SOC)
    for cut in (T_AD, T_SOC):                          # downward swipe between sections
        d = t - cut
        if 0 <= d < .3:
            u = eio(d / .3)
            old = thread_scene(cut - 1 / FPS) if cut == T_AD else ad_scene(T_SOC - T_AD)
            both = Image.new("RGBA", (W, H * 2))
            both.paste(old, (0, 0))
            both.paste(im, (0, H))
            im = both.crop((0, int(H * u), W, int(H * u) + H))
    return im.convert("RGB")

# ------------------------------------------------------------------ music
def soundtrack(path):
    sr = 44100
    n = int(DUR * sr)
    rng = np.random.default_rng(4)
    mix = np.zeros(n)
    beat = .5                                           # 120 bpm, a skill lands every 3 beats

    def add(at, sig):
        i = max(0, int(at * sr))
        if i < n:
            mix[i:i + len(sig)] += sig[:n - i]

    tt = lambda d: np.arange(int(d * sr)) / sr
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    x = tt(.24)
    kick = np.sin(2 * np.pi * (45 * x + 85 * (1 - np.exp(-x * 28)) / 28)) * np.exp(-x * 15)
    x = tt(.05)
    hat = np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 80)
    chords = [(45, 52, 60), (41, 48, 57), (43, 50, 59), (40, 47, 55)]
    for b in range(int((DUR - 1.2) / beat)):
        at, ch = .25 + b * beat, chords[(b // 4) % 4]
        if b >= 3:
            add(at, .55 * kick)
            add(at + beat / 2, .06 * hat)
        x = tt(beat)
        saw = sum(np.sin(2 * np.pi * note(ch[0]) * k * x) / k for k in range(1, 6))
        add(at, .1 * saw * np.minimum(1, x * 60) * np.exp(-x * 3.5))
        if b % 4 == 0:
            x = tt(beat * 4)
            pad = sum(np.sin(2 * np.pi * note(m + 12) * x) + .25 * np.sin(2 * np.pi * note(m + 24) * x) for m in ch) / 3
            add(at, .11 * pad * np.minimum(1, x * 2) * np.minimum(1, (x[-1] - x) * 2))
        for j in range(2):
            x = tt(.3)
            add(at + j * beat / 2, .05 * np.sin(2 * np.pi * note(ch[(b + j) % 3] + 24) * x) * np.exp(-x * 12))
    for i, a in enumerate(ARRIVE[1:]):                  # whoosh + impact for every stop
        x = tt(.5)
        noise = np.convolve(rng.normal(0, 1, len(x)), np.ones(6) / 6, "same")
        add(a - MOVE - .06, .34 * noise * np.sin(np.pi * x / .5) ** 3)
        x = tt(.35)
        add(a, .35 * np.sin(2 * np.pi * (52 * x + 40 * (1 - np.exp(-x * 12)) / 12)) * np.exp(-x * 9))
        x = tt(.4)
        add(a, .09 * np.sin(2 * np.pi * note(69 + [0, 3, 5, 7, 10, 12, 15][i]) * x) * np.exp(-x * 9))
    for c in (T_AD, T_SOC):
        x = tt(.55)
        noise = np.convolve(rng.normal(0, 1, len(x)), np.ones(6) / 6, "same")
        add(c - .25, .4 * noise * np.sin(np.pi * x / .55) ** 3)
    mix *= np.clip((n - np.arange(n)) / (sr * 1.3), 0, 1)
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
    wav = f"{tempfile.gettempdir()}/thread_mix.wav"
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
