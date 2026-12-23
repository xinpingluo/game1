"""Paints every placeholder texture for the station scene into ../art.

Run:  python tools/make_art.py          (needs numpy, pillow, resvg-py)
      python tools/make_art.py dog      repaints only the named parts
Every PNG can later be replaced by hand-made art of the same size.
"""
import io, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import resvg_py

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art")
rng = np.random.default_rng(7)
random.seed(7)


def save(im, name):
    im.save(os.path.join(ART, name + ".png"))


def noise(n, cells, octaves=4, h=None):
    """Tileable value noise, 0..1."""
    h = h or n
    out, amp, tot = np.zeros((h, n)), 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((c, c))
        y, x = np.linspace(0, c, h, endpoint=False), np.linspace(0, c, n, endpoint=False)
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = y - yi, x - xi
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
        a, b = g[yi][:, xi], g[yi][:, (xi + 1) % c]
        d, e = g[(yi + 1) % c][:, xi], g[(yi + 1) % c][:, (xi + 1) % c]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (d * (1 - fx) + e * fx) * fy)
        tot += amp
        amp *= .5
    out /= tot
    return (out - out.min()) / (out.max() - out.min())


def grain(im, amt=14, blotch=16):
    """Paper grain and soft blotches, so flat shapes look painted."""
    a = np.asarray(im.convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    n = max(w, h)
    g = rng.normal(0, amt, (h, w)) * .6 + (noise(n, 6)[:h, :w] - .5) * 2 * blotch
    a[..., :3] += g[..., None]
    return Image.fromarray(a.clip(0, 255).astype("uint8"))


def bleed(im):
    """Push colour under transparent edges so mipmaps get no dark fringe."""
    a = np.asarray(im).astype(float)
    m = a[..., 3:] / 255
    acc, wt = a[..., :3] * m, m.copy()
    for r in (2, 6, 20, 60):
        pre = Image.fromarray(np.dstack([a[..., :3] * m, m * 255]).clip(0, 255).astype("uint8")).filter(ImageFilter.BoxBlur(r))
        p = np.asarray(pre).astype(float)
        gap = np.maximum(0, .02 - wt)
        acc += p[..., :3] * gap
        wt += p[..., 3:] / 255 * gap
    rgb = np.where(wt > 1e-5, acc / np.maximum(wt, 1e-5), a[..., :3])
    rgb = np.where(m > .5, a[..., :3], rgb)
    return Image.fromarray(np.dstack([rgb, a[..., 3:]]).clip(0, 255).astype("uint8"))


def svg(name, w, h, body, defs="", scale=1, g=8, b=8):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*scale}" height="{h*scale}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>'
    im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s)))).convert("RGBA")
    save(bleed(grain(im, g, b)), name)


def jit(c, v):
    d = random.uniform(-v, v)
    return tuple(int(max(0, min(255, x + d + random.uniform(-v, v) * .3))) for x in c)


# ---------------------------------------------------------------- masonry
def stone(w, h):
    im = Image.new("RGB", (w, h), (74, 58, 60))
    d = ImageDraw.Draw(im)
    y = 0
    while y < h:
        rh = random.choice([22, 28, 34])
        x = -random.randint(0, 40)
        while x < w:
            rw = random.randint(38, 88)
            c = jit(random.choice([(118, 86, 88), (102, 78, 86), (134, 100, 92), (92, 72, 80), (122, 94, 98)]), 10)
            j = lambda: random.uniform(-2, 2)
            d.polygon([(x + 2 + j(), y + 2 + j()), (x + rw - 2 + j(), y + 2 + j()), (x + rw - 2 + j(), y + rh - 2 + j()), (x + 2 + j(), y + rh - 2 + j())], fill=c)
            d.line([(x + 4, y + 4), (x + rw - 6, y + 4)], fill=jit(tuple(v + 26 for v in c), 6), width=2)
            x += rw
        y += rh
    return im


def bricks(w, h, cols, mortar, bw=30, bh=11):
    im = Image.new("RGB", (w, h), mortar)
    d = ImageDraw.Draw(im)
    for r, y in enumerate(range(0, h, bh)):
        for x in range(-bw + (r % 2) * bw // 2, w, bw):
            d.rectangle([x + 1, y + 1, x + bw - 2, y + bh - 2], fill=jit(random.choice(cols), 12))
    return im


CREAM = [(214, 178, 116), (200, 160, 100), (224, 192, 134)]
RED = [(168, 78, 50), (150, 66, 46), (186, 94, 58), (132, 62, 50)]
PX = 110  # facade pixels per metre


def facade():
    w, h = int(18 * PX), int(3.9 * PX)
    im = stone(w, h)
    cream = bricks(w, h, CREAM, (150, 118, 78))
    d = ImageDraw.Draw(im)

    def surround(x0, y0, x1, y1):
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        y, k = y0 - 34, 0
        while y < y1 + 6:
            e = 34 if k % 2 else 20
            md.rectangle([x0 - e, y, x1 + e, min(y + 33, y1 + 6)], fill=255)
            y, k = y + 34, k + 1
        im.paste(cream, (0, 0), mask)

    def window(cx):
        x0, x1, y0, y1 = cx - 62, cx + 62, 110, 292
        surround(x0, y0, x1, y1)
        d.rectangle([x0 - 26, y1, x1 + 26, y1 + 12], fill=(226, 214, 190))
        d.rectangle([x0, y0, x1, y1], fill=(246, 242, 228))
        for i in range(4):
            for j in range(3):
                a, b = x0 + 8 + i * 28 + (4 if i > 1 else 0), y0 + 9 + j * 57
                t = j / 3 + i * .05
                d.rectangle([a, b, a + 21, b + 49], fill=(int(74 + 120 * t), int(82 + 66 * t), int(92 - 8 * t)))
                d.polygon([(a, b), (a + 14, b), (a, b + 26)], fill=(150, 176, 186))

    def door(cx):
        x0, x1, y0 = cx - 60, cx + 60, 92
        surround(x0, y0, x1, h)
        d.rectangle([x0, y0, x1, h], fill=(238, 230, 208))
        d.rectangle([x0 + 9, y0 + 9, x1 - 9, y0 + 52], fill=(232, 178, 98))
        d.rectangle([x0 + 9, y0 + 60, x1 - 9, h], fill=(34, 74, 60))
        for a in (x0 + 20, cx + 7):
            for b0, b1 in ((y0 + 74, y0 + 180), (y0 + 196, h - 18)):
                d.rectangle([a, b0, a + 34, b1], fill=(26, 58, 48), outline=(64, 110, 90), width=2)
        d.ellipse([cx + 34, y0 + 184, cx + 44, y0 + 194], fill=(236, 190, 90))

    for m in (2.0, 5.0, 11.4, 14.0, 16.4):
        window(int(m * PX))
    door(int(8.2 * PX))
    # corner stones and plinth
    for x in (0, w - 44):
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        for k, y in enumerate(range(0, h, 34)):
            e = 44 if k % 2 else 28
            md.rectangle([x if x == 0 else w - e, y, (e if x == 0 else w), y + 33], fill=255)
        im.paste(cream, (0, 0), mask)
    # painted shade under the canopy
    a = np.asarray(im).astype(float)
    t = np.linspace(0, 1, h)[:, None, None]
    a *= .72 + .28 * np.clip(t * 1.8, 0, 1)
    save(grain(Image.fromarray(a.astype("uint8")), 9, 14), "facade")


def tiles():
    save(grain(stone(1024, 1024), 9, 16), "stone")
    save(grain(bricks(1020, 495, RED, (112, 88, 76)), 10, 22), "brick_red")
    save(grain(bricks(510, 495, CREAM, (150, 118, 78)), 9, 12), "brick_cream")
    im = Image.new("RGB", (1024, 1024), (62, 66, 84))
    d = ImageDraw.Draw(im)
    for r, y in enumerate(range(0, 1024, 32)):
        for x in range(-32 + (r % 2) * 16, 1024, 32):
            c = jit(random.choice([(92, 98, 120), (80, 86, 110), (106, 108, 126), (86, 92, 108)]), 9)
            d.rectangle([x + 1, y, x + 30, y + 29], fill=c)
            d.line([(x + 1, y + 29), (x + 30, y + 29)], fill=(48, 50, 68), width=3)
            if random.random() < .03:
                d.ellipse([x + 4, y + 8, x + 20, y + 24], fill=jit((122, 122, 98), 8))
    save(grain(im, 8, 16), "slate")
    # platform paving, metres 4x4
    im = Image.new("RGB", (512, 512), (168, 154, 138))
    d = ImageDraw.Draw(im)
    for r in range(4):
        for c in range(3):
            o = (r % 2) * 85
            d.rectangle([c * 171 - o + 2, r * 128 + 2, c * 171 - o + 168, r * 128 + 125], fill=jit((182, 166, 146), 9))
            if o and c == 0:
                d.rectangle([512 - o + 2, r * 128 + 2, 512, r * 128 + 125], fill=jit((182, 166, 146), 9))
    save(grain(im, 9, 20), "paving")
    # canopy dagger boards, one metre wide, repeats
    im = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 512, 60], fill=(250, 246, 234, 255))
    for i in range(8):
        x = i * 64
        d.polygon([(x + 3, 50), (x + 61, 50), (x + 61, 170), (x + 32, 226), (x + 3, 170)], fill=(248, 243, 230, 255))
        d.ellipse([x + 23, 138, x + 41, 156], fill=(0, 0, 0, 0))
    d.rectangle([0, 0, 512, 14], fill=(44, 84, 68, 255))
    save(bleed(im), "valance")


# ---------------------------------------------------------------- ground
WORLD = (-90.0, -170.0, 200.0)  # x0, z0, size: keep in step with field.gd


def track_x(z):  # keep in step with field.gd
    return np.where(z < -18, .7 - .012 * (z + 18) ** 2, .7)


def ground():
    x0, z0, size = WORLD
    k = max(1, round(size / 200))  # a bigger world gets more patches, not bigger ones
    n = min(2048 * k, 4096)
    xs = x0 + (np.arange(n) + .5) / n * size
    zs = z0 + (np.arange(n) + .5) / n * size
    X, Z = np.meshgrid(xs, zs)
    big, mid, fine = noise(n, 7 * k), noise(n, 26 * k), noise(n, 160 * k, 2)
    C = lambda *c: np.array(c, float)
    mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
    col = mix(C(112, 128, 48), C(176, 160, 62), (big - .3) * 1.9)
    col = mix(col, C(140, 152, 60), (mid - .55) * 2.4)
    dens = np.ones((n, n))
    # distant patchwork of fields
    far = np.clip((-Z - 72) / 8, 0, 1)
    cell = (np.floor((X + Z * .25) / 34).astype(int) * 7 + np.floor((Z - X * .18) / 26).astype(int) * 13) % 5
    pal = np.array([(150, 156, 70), (196, 168, 84), (122, 138, 60), (178, 130, 72), (168, 164, 82)], float)
    col = col + (pal[cell] - col) * (far * .75)[..., None]
    # rust-coloured drifts of dying bracken
    rust = np.clip((mid * .55 + big * .6 - .80) * 14, 0, 1) * (X > 12)
    col = mix(col, C(204, 112, 44), rust * .85)

    def path(pts, w):
        nonlocal col, dens
        P = np.array(pts, float)
        q = []
        for i in range(len(P) - 1):  # Catmull-Rom
            a, b, c, e = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for t in np.linspace(0, 1, 26, endpoint=False):
                q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
        q.append(P[-1])
        im = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(im)
        for (px, pz) in q:
            u, v, r = (px - x0) / size * n, (pz - z0) / size * n, w / 2 / size * n
            d.ellipse([u - r, v - r, u + r, v + r], fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(5 * (n / size) / (2048 / 200)))).astype(float) / 255
        m = np.clip((m + (fine - .5) * .55 + (mid - .5) * .3 - .32) * 4, 0, 1)
        col = mix(col, mix(C(206, 180, 112), C(178, 144, 90), (fine - .3) * 1.4), m)
        dens = np.minimum(dens, 1 - m)

    path([(4.6, 5.0), (8, 4.6), (12, 1), (15, -7), (13, -18), (17, -32), (12, -48), (2, -66), (-6, -92), (4, -130)], 1.9)
    path([(14.6, -6), (22, -12), (32, -14), (46, -24), (60, -44)], 1.3)
    path([(16, -30), (26, -42), (30, -62), (44, -88)], 1.2)
    # railway: stone ballast
    off = np.abs(X - track_x(Z)) / np.sqrt(1 + np.where(Z < -18, .024 * (Z + 18), 0) ** 2)
    b = np.clip((3.7 - off + (fine - .5) * .9) * 3, 0, 1)
    speck = rng.random((n, n))
    col = mix(col, mix(C(134, 122, 118), C(186, 172, 158), speck), b)
    dens = np.minimum(dens, 1 - b)
    # station yard is gravel
    y = np.clip(np.minimum.reduce([X + 17, -2.4 - X, Z + 37, 15 - Z]) * 1.5 + (fine - .5), 0, 1)
    col = mix(col, C(170, 150, 118), y)
    dens = np.minimum(dens, 1 - y)
    col += (fine[..., None] - .5) * 22
    save(Image.fromarray(col.clip(0, 255).astype("uint8")), "ground")
    save(Image.fromarray((dens * 255).clip(0, 255).astype("uint8")), "grass_density")
    wind = np.dstack([noise(256, 3, 4), noise(256, 8, 3), noise(256, 2, 3)])
    save(Image.fromarray((wind * 255).astype("uint8")), "wind")


# ---------------------------------------------------------------- plants
def dabs(d, cx, cy, rx, ry, n, tones, size):
    """Leaf dabs: dark ones first, sunlit ones last and to the upper right."""
    pts = []
    for _ in range(n):
        a, r = random.uniform(0, math.tau), math.sqrt(random.random())
        x, y = math.cos(a) * r, math.sin(a) * r
        light = (x * .55 - y * .8) * .5 + .5 + random.uniform(-.28, .28)
        pts.append((light, cx + x * rx, cy + y * ry))
    for light, x, y in sorted(pts):
        c = tones[max(0, min(len(tones) - 1, int(light * len(tones))))]
        s, a = size * random.uniform(.6, 1.3), random.uniform(0, math.tau)
        p = [(x + math.cos(a + k) * s * q, y + math.sin(a + k) * s * q) for k, q in ((0, 1.25), (1.5, .55), (3.14, 1.25), (4.6, .55))]
        d.polygon(p, fill=jit(c, 9) + (255,))


def tree(name, tones, seed, shape):
    random.seed(seed)
    W, H = 900, 1000
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bark, lit = (66, 46, 54, 255), (142, 96, 70, 255)

    def limb(x, y, a, ln, w, depth):
        x2, y2 = x + math.cos(a) * ln, y - math.sin(a) * ln
        nx, ny = math.sin(a), math.cos(a)
        d.polygon([(x - nx * w, y - ny * w), (x + nx * w, y + ny * w), (x2 + nx * w * .6, y2 + ny * w * .6), (x2 - nx * w * .6, y2 - ny * w * .6)], fill=bark)
        d.line([(x + nx * w * .6, y + ny * w * .6), (x2 + nx * w * .35, y2 + ny * w * .35)], fill=lit, width=max(1, int(w * .4)))
        if depth:
            for s in (-1, 1):
                limb(x2, y2, a + s * random.uniform(.3, .65), ln * random.uniform(.62, .8), w * .6, depth - 1)

    d.polygon([(400, 1000), (424, 900), (476, 900), (512, 1000)], fill=bark)
    limb(450, 930, math.pi / 2, 260, 27, 2 if name == "tree_gold" else 4)
    for cx, cy, rx, ry in shape:
        dabs(d, cx, cy, rx, ry, int(rx * ry / 24), tones, 13)
    save(bleed(grain(im, 8, 14)), name)


def plants():
    oak = [(450, 330, 330, 250), (230, 430, 180, 140), (680, 440, 180, 140), (450, 180, 210, 150)]
    tall = [(450, 420, 220, 260), (430, 220, 160, 180), (530, 330, 170, 180)]
    wide = [(300, 380, 240, 190), (600, 360, 250, 210), (450, 240, 230, 180)]
    tree("tree_orange", [(112, 44, 42), (166, 66, 38), (208, 94, 36), (236, 132, 46), (250, 178, 76)], 1, oak)
    tree("tree_gold", [(128, 78, 40), (182, 118, 40), (218, 158, 46), (242, 192, 70), (252, 220, 118)], 2, tall)
    tree("tree_green", [(44, 60, 48), (68, 86, 50), (102, 112, 50), (146, 142, 58), (194, 172, 78)], 3, wide)
    random.seed(4)
    im = Image.new("RGBA", (1024, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(9):
        x = 60 + k * 113
        dabs(d, x, 170, 95, random.randint(60, 88), 520, [(48, 52, 46), (76, 80, 46), (112, 100, 46), (160, 112, 48), (204, 150, 66)], 9)
        dabs(d, x, 236, 90, 22, 200, [(44, 48, 44), (62, 66, 44)], 9)
    save(bleed(grain(im, 8, 10)), "hedge")


def hills():
    W, H = 2048, 512

    def ridge(name, base, amp, top, bot, seed, woods):
        r = np.random.default_rng(seed)
        x = np.arange(W)
        y = sum(a * np.sin(x / W * math.tau * f + r.uniform(0, 6)) for a, f in ((1, 1), (.6, 2), (.35, 3), (.12, 9), (.05, 23)))
        y = base - amp * y / 1.4
        Y = np.arange(H)[:, None]
        t = np.clip((Y - y[None]) / (H * .55), 0, 1)[..., None]
        c = np.array(top, float) + (np.array(bot, float) - np.array(top, float)) * t
        c += (noise(W, 9)[:H] - .5)[..., None] * 26
        im = Image.fromarray(np.dstack([c, (Y > y[None]) * 255.]).clip(0, 255).astype("uint8"))
        d = ImageDraw.Draw(im)
        random.seed(seed)
        for _ in range(woods):
            cx, w = random.randint(0, W), random.randint(30, 160)
            for _ in range(w // 2):
                px = cx + random.gauss(0, w / 2)
                yy = y[int(px) % W] + random.uniform(0, 34) + 3
                s = random.uniform(5, 13)
                k = random.choice([.62, .72, .82])
                d.ellipse([px - s, yy - s * 1.2, px + s, yy + s * .7], fill=tuple(int(v * k) for v in top) + (255,))
        save(bleed(im), name)

    ridge("hills_far", 210, 70, (134, 158, 190), (186, 200, 208), 11, 0)
    ridge("hills_mid", 270, 60, (124, 140, 142), (190, 186, 158), 12, 14)
    ridge("hills_near", 320, 46, (142, 138, 84), (190, 172, 104), 13, 26)
    svg("village", 640, 360, """
<g fill="#8d8078"><path d="M300 330V170h52v160z"/><path d="M296 172L326 24l30 148z" fill="#6f7688"/><path d="M352 330v-92l66-40 66 40v92z" fill="#a59281"/><path d="M340 240l78-50 78 50z" fill="#767385"/></g>
<path d="M336 170h20v160h-20z" fill="#c9ad8c"/><path d="M326 24l30 148h-14z" fill="#98a0ac"/>
<g fill="#b99a7e"><path d="M60 330v-60h90v60zM170 330v-48h80v48zM510 330v-56h84v56z"/></g>
<g fill="#8b5f55"><path d="M50 272l24-36h62l24 36zM162 284l20-30h56l20 30zM500 276l22-34h60l22 34z"/></g>
<g fill="#7a5148"><path d="M80 218h12v26H80zM560 226h12v26h-12z"/></g>
<g fill="#f1cd86"><path d="M78 290h14v16H78zM112 290h14v16h-14zM196 296h12v14h-12zM538 292h14v16h-14zM388 262h12v34h-12zM430 262h12v34h-12z"/></g>
<g fill="#7f6f4b"><circle cx="20" cy="312" r="28"/><circle cx="268" cy="308" r="30"/><circle cx="620" cy="308" r="32"/></g><path d="M0 326h640v34H0z" fill="#9d9160"/>""")


# ---------------------------------------------------------------- props
def props():
    svg("bench", 512, 300, """
<g fill="#24443c"><path d="M52 290l10-200h22l-4 90h60v18H80l2 92zM430 290l-2-92h-60v-18h60l-4-90h22l14 200z"/></g>
<g fill="#8a4f34"><rect x="34" y="42" width="444" height="26" rx="5"/><rect x="34" y="78" width="444" height="26" rx="5"/><rect x="34" y="114" width="444" height="26" rx="5"/><rect x="22" y="168" width="468" height="26" rx="5"/></g>
<g fill="#c78154"><rect x="34" y="42" width="444" height="7" rx="3"/><rect x="34" y="78" width="444" height="7" rx="3"/><rect x="34" y="114" width="444" height="7" rx="3"/><rect x="22" y="168" width="468" height="9" rx="4"/></g>""")
    svg("churn", 220, 380, """
<path d="M48 360V160c0-40 28-44 30-84h64c2 40 30 44 30 84v200q-62 20-124 0z" fill="#8c98a4"/>
<path d="M126 76h16c2 40 30 44 30 84v200q-20 8-40 9V160c0-40-6-44-6-84z" fill="#dfe0d6"/>
<path d="M64 160c0-30 20-44 26-70v280q-14-2-26-6z" fill="#6d7888"/>
<path d="M62 44h96v30H62zM76 26h68v20H76z" fill="#a4aeb6"/><path d="M130 26h14v20h14v28h-20z" fill="#eceade"/>
<path d="M48 176h124v10H48zM48 326h124v10H48z" fill="#5f6a7a"/><path d="M40 180q-22 34 0 62M180 180q22 34 0 62" fill="none" stroke="#6d7888" stroke-width="9"/>""")
    svg("trolley", 720, 480, """
<path d="M40 330h600l50-90" fill="none" stroke="#a33227" stroke-width="22" stroke-linejoin="round"/><path d="M40 322h600" stroke="#dc5a3e" stroke-width="7"/>
<g fill="none" stroke="#a33227" stroke-width="13"><circle cx="150" cy="400" r="56"/><circle cx="510" cy="400" r="56"/><path d="M150 344v112M94 400h112M510 344v112M454 400h112"/></g><circle cx="150" cy="400" r="13" fill="#3b2a30"/><circle cx="510" cy="400" r="13" fill="#3b2a30"/>
<rect x="70" y="208" width="300" height="110" rx="12" fill="#3f5a5e"/><path d="M70 220q0-12 12-12h276q12 0 12 12v8H70z" fill="#6d8f8e"/><path d="M130 208h20v110h-20zM290 208h20v110h-20z" fill="#c69358"/>
<rect x="104" y="112" width="240" height="94" rx="11" fill="#7f4632"/><path d="M104 124q0-12 12-12h216q12 0 12 12v6H104z" fill="#b9714a"/><path d="M196 112q0-22 28-22t28 22" fill="none" stroke="#3b2a30" stroke-width="9"/><rect x="208" y="136" width="32" height="18" rx="3" fill="#e2b762"/>
<rect x="396" y="176" width="190" height="142" rx="6" fill="#b98450"/><g fill="#8c5e3a"><path d="M396 218h190v7H396zM396 266h190v7H396zM420 176h11v142h-11zM552 176h11v142h-11z"/></g><path d="M396 176h190v9H396z" fill="#e3b479"/>
<path d="M430 118h110l14 56H416z" fill="#a7452f"/><path d="M430 118h110l3 11H427z" fill="#dd7650"/><path d="M460 118q0-24 25-24t25 24" fill="none" stroke="#5c2a26" stroke-width="8"/>""")
    svg("sign", 900, 420, """
<g fill="#24443c"><path d="M112 60h30v360h-30zM758 60h30v360h-30z"/><path d="M127 26l22 34h-44zM773 26l22 34h-44z"/></g>
<rect x="30" y="76" width="840" height="190" rx="8" fill="#22332f"/><rect x="42" y="88" width="816" height="166" rx="4" fill="#f4ead0"/><rect x="54" y="100" width="792" height="142" rx="2" fill="none" stroke="#22332f" stroke-width="5"/>
<text x="450" y="205" font-family="Gill Sans MT,Trebuchet MS,Arial" font-weight="700" font-size="104" letter-spacing="10" text-anchor="middle" fill="#22332f">WAGFORD</text>""", g=5)
    svg("lamp", 200, 720, """
<path d="M88 720l6-520h14l8 520z" fill="#1f3f37"/><path d="M103 200h5l8 520h-9z" fill="#58836f"/><path d="M74 690h54v30H74zM82 420h38v12H82z" fill="#1f3f37"/>
<path d="M58 80h86l-18 116H76z" fill="#ffe2a0"/><path d="M104 80h40l-18 116h-22z" fill="#fff3cf"/><g fill="#1f3f37"><path d="M44 82l57-54 57 54zM94 10h14v24H94zM70 190h62v14H70zM98 82h6v110h-6z"/></g>""")
    svg("signal", 260, 900, """
<path d="M118 900l4-840h22l6 840z" fill="#e9e0ca"/><path d="M134 60h10l6 840h-14z" fill="#fff8e4"/><path d="M116 780h34v120h-34z" fill="#3a3038"/><path d="M133 20l16 42h-32z" fill="#b8372a"/>
<g transform="rotate(-8 134 130)"><path d="M10 104h150v46H10z" fill="#c93b2a"/><path d="M36 104h20v46H36z" fill="#fff6e2"/><path d="M10 104h150v8H10z" fill="#ec6a4c"/></g><circle cx="170" cy="134" r="17" fill="#33262e"/><circle cx="170" cy="134" r="9" fill="#ff8a5c"/>
<g stroke="#3a3038" stroke-width="5"><path d="M160 200v690M184 200v690" /><path d="M160 260h24M160 330h24M160 400h24M160 470h24M160 540h24M160 610h24M160 680h24M160 750h24M160 820h24"/></g>""")
    svg("leaf", 64, 64, '<path d="M6 34Q22 6 58 30Q34 60 6 34z" fill="#fff"/>', g=0, b=0)


# ---------------------------------------------------------------- the dog
def dog():
    """English springer spaniel in a station cap. Layers share one 800x1000 canvas."""
    W, H, S = 800, 1000, 1
    white, shade, brown, dark, mid = "#fbf4e6", "#c9c4d4", "#6b3a2c", "#46242a", "#8f5236"
    freck = lambda x0, y0, x1, y1, n: "".join(
        f'<ellipse cx="{random.uniform(x0,x1):.0f}" cy="{random.uniform(y0,y1):.0f}" rx="{random.uniform(3,7):.1f}" ry="{random.uniform(3,6):.1f}" fill="{brown}"/>' for _ in range(n))
    random.seed(5)
    svg("dog_tail", W, H, f"""
<path d="M548 880C600 890 660 850 690 782C702 756 726 764 722 792C716 800 738 806 720 828C722 846 700 858 694 866C660 920 600 944 540 936z" fill="{white}"/>
<path d="M548 906C610 914 664 880 700 826C704 850 660 940 540 936z" fill="{shade}"/>""", scale=S)
    svg("dog_body", W, H, f"""
<path d="M318 392C286 500 236 610 214 742C196 850 214 930 262 958H540C592 930 606 850 588 742C566 610 514 500 482 392z" fill="{white}"/>
<path d="M318 392C286 500 236 610 214 742C196 850 214 930 262 958H330C300 860 320 700 352 600C340 520 340 450 344 392z" fill="{shade}"/>
<path d="M262 598C222 690 192 780 206 866C216 920 250 930 282 906C318 850 316 740 306 672C298 630 284 604 262 598z" fill="{brown}"/>
<path d="M262 598C236 660 212 730 210 800C240 770 270 690 262 598z" fill="{dark}"/>
<path d="M532 590C570 670 604 760 596 850C590 912 556 926 526 902C494 860 498 760 506 690C512 640 520 606 532 590z" fill="{white}"/>
<path d="M524 602C548 640 560 690 556 740C530 716 516 660 524 602z" fill="{brown}"/>
<path d="M200 930C196 900 236 888 278 896C312 904 322 936 306 962H214C202 956 200 944 200 930z" fill="{white}"/>
<path d="M602 930C606 900 566 888 524 896C490 904 480 936 496 962H588C600 956 602 944 602 930z" fill="{white}"/>
<path d="M326 610C316 730 330 830 320 902C292 912 286 954 312 966H388C402 948 398 918 392 902L400 640z" fill="{white}"/>
<path d="M326 610C316 730 330 830 320 902C292 912 286 954 312 966H338C330 930 350 900 348 860C344 770 340 690 346 620z" fill="{shade}"/>
<path d="M474 610C484 730 470 830 480 902C508 912 514 954 488 966H412C398 948 402 918 408 902L400 640z" fill="{white}"/>
<path d="M400 650L408 902C402 918 398 948 412 966H424C416 930 428 900 424 860z" fill="{shade}"/>
<g stroke="#8b8298" stroke-width="5" stroke-linecap="round"><path d="M330 944v20M354 942v22M446 942v22M470 944v20M236 940v20M262 938v22M540 938v22M566 940v20"/></g>
<path d="M340 480Q360 560 352 620Q376 570 384 640Q400 580 418 640Q424 570 448 620Q440 560 460 480z" fill="#fffaf0"/>
<path d="M352 620Q376 570 384 640Q400 580 418 640Q424 570 448 620Q440 700 400 730Q360 700 352 620z" fill="{shade}" opacity=".55"/>
{freck(330,760,384,890,17)}{freck(418,740,474,890,17)}{freck(510,770,570,880,9)}{freck(330,520,460,600,5)}""", scale=S)
    svg("dog_head", W, H, f"""
<path d="M314 396Q400 470 486 396L492 432Q400 506 308 432z" fill="#1f5fa8"/><path d="M440 432Q470 420 486 396L492 432Q470 456 444 466z" fill="#4c93d8"/>
<circle cx="400" cy="482" r="21" fill="#e9b64a"/><circle cx="406" cy="476" r="9" fill="#fbe3a0"/>
<path d="M400 158C316 158 284 226 288 292C292 350 334 384 350 414C368 446 432 446 450 414C466 384 508 350 512 292C516 226 484 158 400 158z" fill="{brown}"/>
<path d="M470 184C500 212 514 252 512 292C508 350 466 384 450 414C462 360 486 330 486 280C486 240 480 206 470 184z" fill="{mid}"/>
<path d="M400 158C384 158 380 176 384 220C388 268 366 300 346 332C330 366 340 412 366 430Q400 448 434 430C460 412 470 366 454 332C434 300 412 268 416 220C420 176 416 158 400 158z" fill="{white}"/>
<path d="M346 332C330 366 340 412 366 430Q384 440 400 440V404C372 402 352 372 346 332z" fill="{shade}" opacity=".75"/>
<path d="M366 338Q400 316 434 338Q436 366 400 378Q364 366 366 338z" fill="#33202a"/><path d="M384 338Q400 330 418 338Q408 346 392 346z" fill="#8b7480"/>
<path d="M400 376V396M400 396Q380 416 358 402M400 396Q420 416 442 402" fill="none" stroke="#33202a" stroke-width="6" stroke-linecap="round"/>
<path d="M384 410Q400 418 416 410Q418 440 400 444Q382 440 384 410z" fill="#e0786c"/>
<g><ellipse cx="336" cy="282" rx="24" ry="26" fill="#2a171c"/><ellipse cx="464" cy="282" rx="24" ry="26" fill="#2a171c"/><ellipse cx="337" cy="286" rx="17" ry="18" fill="#7a431f"/><ellipse cx="463" cy="286" rx="17" ry="18" fill="#7a431f"/><circle cx="338" cy="284" r="11" fill="#160c10"/><circle cx="462" cy="284" r="11" fill="#160c10"/><circle cx="346" cy="274" r="7" fill="#fff"/><circle cx="470" cy="274" r="7" fill="#fff"/></g>
<path d="M312 246Q332 232 354 244M446 244Q468 232 488 246" fill="none" stroke="{mid}" stroke-width="9" stroke-linecap="round"/>
{freck(356,372,384,404,5)}{freck(418,372,446,404,5)}
<path d="M298 186C300 110 340 84 400 84C462 84 500 110 502 186Q400 150 298 186z" fill="#23304f"/><path d="M430 88C478 96 500 124 502 186Q480 176 452 171C458 136 450 108 430 88z" fill="#47608f"/>
<path d="M296 160Q400 124 504 160L504 194Q400 156 296 194z" fill="#b8372a"/><path d="M452 143Q482 150 504 160V194Q478 183 452 177z" fill="#e2634a"/>
<path d="M300 192Q400 154 500 192Q494 222 400 208Q306 222 300 192z" fill="#151c30"/><path d="M400 172Q452 172 496 190Q480 200 440 192z" fill="#4a5a80"/>
<circle cx="400" cy="124" r="17" fill="#e9b64a"/><path d="M392 118l8-8 8 8-3 13h-10z" fill="#8a5a1e"/>""", scale=S)
    ear = lambda f: f"""<g transform="{f}"><path d="M312 196C262 186 214 232 198 300C186 352 188 408 214 420C226 430 236 414 246 424C262 436 272 412 284 408C312 384 318 330 320 286z" fill="{brown}"/>
<path d="M312 196C262 186 214 232 198 300C190 340 188 384 200 408C214 340 250 250 312 196z" fill="{'#46242a' if not f else '#b06a42'}"/>
<path d="M232 330Q226 380 238 404M262 316Q256 370 262 404M290 300Q288 350 284 386" fill="none" stroke="{dark}" stroke-width="6" stroke-linecap="round"/></g>"""
    svg("dog_ear_l", W, H, ear(""), scale=S)
    svg("dog_ear_r", W, H, ear("translate(800 0) scale(-1 1)"), scale=S)
    svg("dog_blink", W, H, f'<g fill="{brown}"><ellipse cx="336" cy="282" rx="27" ry="29"/><ellipse cx="464" cy="282" rx="27" ry="29"/></g><path d="M314 288Q336 304 358 288M442 288Q464 304 486 288" fill="none" stroke="#2a171c" stroke-width="7" stroke-linecap="round"/>', scale=S)


if __name__ == "__main__":
    os.makedirs(ART, exist_ok=True)
    for f in (facade, tiles, ground, plants, hills, props, dog):
        if f.__name__ not in (sys.argv[1:] or "facade tiles ground plants hills props".split()):   # the painted spaniel only on request
            continue
        f()
        print("painted", f.__name__)
