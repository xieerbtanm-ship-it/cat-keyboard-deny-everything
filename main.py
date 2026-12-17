#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure-stdlib procedural illustration. Draws one 1024x1024 PNG of a cat
caught sitting on a keyboard, one paw raised in denial, the other still
planted on the keys, gibberish glowing on the monitor behind it.

Usage: python3 main.py [output_path]   (default /output/entry.png)
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor for antialiasing
FW, FH = W * SS, H * SS
fb = bytearray(FW * FH * 3)


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- palette -------------------------------------------------------------
INK      = C("23202e")
WALL_TOP = C("2b2a4a")
WALL_BOT = C("191830")
DESK     = C("5b3a52")
DESK_TOP = C("7a4a63")
BEZEL    = C("17151f")
SCR_TOP  = C("b8ffe9")
SCR_BOT  = C("39d8b4")
SCR_TXT  = C("0b5c46")
SCR_TXT2 = C("087a5c")
GLOW     = C("7df0cf")
FUR      = C("f59a3c")
FUR_DK   = C("d97a24")
FUR_XDK  = C("b85d14")
CREAM    = C("fff1dc")
PINK     = C("ff8fab")
PINK_DK  = C("f26d8d")
WHITE    = C("ffffff")
KEY      = C("f2ead8")
KEY_SH   = C("cbbfa3")
KEY_HOT  = C("ffd23f")
KB_BODY  = C("33304a")
KB_EDGE  = C("211f33")
RED      = C("ff5964")
TEAL     = C("2ec4b6")


# ---- raster helpers (coordinates in final-image space) -------------------
def _row(y, x0, x1, col):
    if y < 0 or y >= FH:
        return
    x0 = max(0, x0); x1 = min(FW - 1, x1)
    if x1 < x0:
        return
    i = (y * FW + x0) * 3
    fb[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _row(yy, int(x * SS), int((x + w) * SS) - 1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _row(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def thick_line(x1, y1, x2, y2, w, col):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)


def arc(cx, cy, r, a0, a1, w, col):
    steps = max(4, int(abs(a1 - a0) * r * SS / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, col)


def rot_ellipse(cx, cy, rx, ry, ang, col):
    ca, sa = math.cos(ang), math.sin(ang)
    ext = math.hypot(rx, ry)
    for yy in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
        y = yy / SS
        # solve span by sampling the row finely then filling min..max
        xs = []
        x = cx - ext
        while x <= cx + ext:
            dx, dy = x - cx, y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1:
                xs.append(x)
            x += 1.0
        if xs:
            _row(yy, int(min(xs) * SS), int(max(xs) * SS), col)


# ---- scene ---------------------------------------------------------------
def background():
    for y in range(H):
        rect(0, y, W, 1, mix(WALL_TOP, WALL_BOT, y / H))
    # soft radial-ish glow behind the monitor (concentric translucent feel)
    for r, col in ((430, C("2e4a5e")), (360, C("2c5a66")), (290, C("2a6b6a"))):
        ellipse(740, 320, r, r * 0.82, col)
    # desk
    polygon([(0, 700), (W, 700), (W, H), (0, H)], DESK)
    polygon([(0, 700), (W, 700), (W, 726), (0, 726)], DESK_TOP)
    rect(0, 726, W, 5, C("472c40"))


def monitor():
    # stand
    polygon([(712, 560), (768, 560), (792, 700), (688, 700)], BEZEL)
    ellipse(740, 702, 120, 16, BEZEL)
    # bezel + screen
    rrect(498, 78, 478, 492, 26, BEZEL)
    rrect(522, 102, 430, 420, 14, SCR_BOT)
    for y in range(102, 522):
        t = (y - 102) / 420
        col = mix(SCR_TOP, SCR_BOT, t)
        # keep inside the rounded screen roughly
        inset = 14 if (y < 122 or y > 502) else 0
        rect(522 + inset, y, 430 - 2 * inset, 1, col)
    # title bar dots
    for i, col in enumerate((RED, KEY_HOT, TEAL)):
        circle(552 + i * 34, 132, 10, col)
    rect(660, 124, 180, 15, C("8fe8cd"))
    # gibberish rows: deterministic pseudo-glyphs (keyboard mash)
    seed = 1234567
    def rnd(n):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        return seed % n
    y = 168
    row = 0
    while y < 492:
        x = 548 + (26 if row % 3 == 2 else 0)
        end = 548 + 150 + rnd(230)
        if row == 5:
            end = 925  # the long mash line
        while x < end:
            word = 3 + rnd(7)
            for _ in range(word):
                if x >= 928:
                    break
                col = SCR_TXT if rnd(4) else SCR_TXT2
                # one glyph = a few strokes in a 13x19 cell
                bits = rnd(1 << 12)
                for gy in range(4):
                    for gx in range(3):
                        if bits >> (gy * 3 + gx) & 1:
                            rect(x + gx * 4, y + gy * 5, 3, 4, col)
                x += 15
            x += 12
        y += 34
        row += 1
    # blinking cursor block at end of mash
    rect(548, 474, 15, 22, SCR_TXT)
    # thin glass-glare streaks that don't hide the gibberish
    thick_line(596, 108, 552, 300, 13, C("d9fff2"))
    thick_line(640, 108, 612, 240, 8, C("d9fff2"))


def keyboard():
    # body in perspective
    polygon([(70, 752), (954, 752), (1004, 972), (20, 972)], KB_EDGE)
    polygon([(82, 742), (942, 742), (990, 958), (34, 958)], KB_BODY)
    # key grid interpolated between top and bottom edges
    rows = 4
    cols = 13
    for r in range(rows):
        t0 = r / rows
        t1 = (r + 0.82) / rows
        y_top = 758 + (946 - 758) * t0
        y_bot = 758 + (946 - 758) * t1
        lx_top = 104 + (58 - 104) * t0
        rx_top = 920 + (966 - 920) * t0
        lx_bot = 104 + (58 - 104) * t1
        rx_bot = 920 + (966 - 920) * t1
        for c in range(cols):
            if r == 3 and 4 <= c <= 8:
                continue  # spacebar drawn separately
            u0 = c / cols
            u1 = (c + 0.86) / cols
            pts = [
                (lx_top + (rx_top - lx_top) * u0, y_top),
                (lx_top + (rx_top - lx_top) * u1, y_top),
                (lx_bot + (rx_bot - lx_bot) * u1, y_bot),
                (lx_bot + (rx_bot - lx_bot) * u0, y_bot),
            ]
            hot = (r in (1, 2, 3) and c in (9, 10, 11))  # under guilty paw
            polygon(pts, KEY_HOT if hot else KEY)
            # key legend dot
            cxk = sum(p[0] for p in pts) / 4
            cyk = sum(p[1] for p in pts) / 4
            circle(cxk, cyk, 4.5, FUR_XDK if hot else KEY_SH)
    # spacebar
    polygon([(392, 902), (668, 902), (678, 946), (382, 946)], KEY)
    # a few keycaps popped off by the crime
    for (x, y, a) in ((120, 706, -0.4), (905, 700, 0.5), (845, 660, -0.2)):
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for dx, dy in ((-26, -17), (26, -17), (26, 17), (-26, 17)):
            pts.append((x + dx * ca - dy * sa, y + dx * sa + dy * ca))
        polygon(pts, KEY)
        circle(x, y, 6, KEY_SH)


def tail():
    # curling up on the right of the body, striped tip
    pts = [(640, 830), (780, 855), (868, 795), (884, 685), (842, 600)]
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 60, FUR)
    # stripe bands across the tail (not dots)
    for (x1, y1, x2, y2) in ((852, 742, 896, 758), (868, 662, 910, 668),
                             (838, 606, 878, 624)):
        thick_line(x1, y1, x2, y2, 20, FUR_DK)
    circle(842, 600, 31, CREAM)


def cat_body():
    ellipse(430, 690, 255, 225, FUR)                 # torso sitting
    ellipse(430, 735, 150, 155, CREAM)               # belly
    # haunches / feet sprawled on the keys
    rot_ellipse(215, 855, 105, 58, 0.35, FUR)
    rot_ellipse(612, 872, 92, 52, -0.25, FUR)
    for fx in (150, 205):                           # toe lines, left foot
        thick_line(fx, 838, fx - 6, 884, 7, FUR_XDK)
    # body stripes
    for (x, y, a0, a1) in ((235, 640, 2.6, 3.6), (250, 730, 2.7, 3.5),
                           (625, 640, -0.4, 0.6), (612, 730, -0.3, 0.5)):
        arc(x, y, 62, a0, a1, 17, FUR_DK)


def raised_paw():
    # cat's left arm up beside its face: "wasn't me!"
    thick_line(255, 640, 168, 500, 92, FUR)
    thick_line(168, 500, 150, 430, 84, FUR)
    ellipse(146, 392, 62, 72, FUR)                   # paw pad facing viewer
    ellipse(146, 408, 40, 44, CREAM)
    circle(146, 424, 19, PINK)                       # main bean
    for dx, dy in ((-32, -26), (-11, -38), (11, -38), (32, -26)):
        circle(146 + dx, 408 + dy, 11, PINK)         # toe beans
    # denial motion arcs
    arc(146, 392, 96, -2.5, -1.2, 9, WHITE)
    arc(146, 392, 122, -2.4, -1.35, 9, KEY_HOT)


def planted_paw():
    # the other paw: still flat on the glowing keys. A dark underlay
    # outlines arm+paw so it reads as a separate limb against the body.
    thick_line(578, 648, 716, 790, 108, FUR_XDK)
    thick_line(578, 648, 716, 790, 92, FUR)
    ellipse(738, 812, 84, 56, FUR_XDK)
    ellipse(738, 808, 78, 50, FUR)
    for dx in (-50, -17, 17, 50):                   # toes pressing keys
        ellipse(738 + dx, 846, 18, 26, FUR_XDK)
        ellipse(738 + dx, 843, 15, 23, FUR)
        thick_line(738 + dx, 858, 738 + dx, 868, 6, FUR_XDK)
    # impact starbursts where it presses
    for (x, y) in ((648, 862), (832, 856)):
        for a in (0.3, 1.2, 2.2, 3.4, 4.4, 5.4):
            thick_line(x, y, x + 24 * math.cos(a), y + 24 * math.sin(a),
                       7, KEY_HOT)


def cat_head():
    # ears pressed back / flattened sideways (caught!)
    polygon([(232, 312), (158, 168), (398, 202)], FUR)      # left ear
    polygon([(628, 312), (702, 168), (462, 202)], FUR)      # right ear
    polygon([(248, 282), (202, 196), (358, 216)], PINK)
    polygon([(612, 282), (658, 196), (502, 216)], PINK)
    # head
    ellipse(430, 392, 242, 222, FUR)
    # forehead stripes
    for dx, ln in ((-78, 58), (0, 74), (78, 58)):
        thick_line(430 + dx, 182, 430 + dx * 0.82, 182 + ln, 19, FUR_DK)
    # cheek stripes
    for s in (-1, 1):
        thick_line(430 + s * 228, 430, 430 + s * 168, 448, 15, FUR_DK)
        thick_line(430 + s * 222, 486, 430 + s * 166, 492, 15, FUR_DK)
    # cream muzzle
    ellipse(430, 512, 138, 92, CREAM)
    # wide innocent eyes staring at the viewer
    for s in (-1, 1):
        ex = 430 + s * 104
        ellipse(ex, 392, 62, 74, WHITE)
        ellipse(ex, 400, 34, 46, INK)                # huge pupils
        circle(ex - 13, 378, 13, WHITE)
        circle(ex + 14, 420, 7, WHITE)
        arc(ex, 392, 68, math.pi * 1.08, math.pi * 1.92, 10, INK)  # lid line
        # raised worried brows
        arc(ex, 300, 52, math.pi * 1.15, math.pi * 1.85, 13, FUR_XDK)
    # nose + tiny denying "o" mouth
    polygon([(404, 478), (456, 478), (430, 508)], PINK_DK)
    thick_line(430, 508, 430, 522, 7, INK)
    ellipse(430, 548, 21, 27, INK)
    ellipse(430, 560, 12, 12, PINK_DK)
    # blush
    ellipse(262, 500, 40, 22, C("ffb59e"))
    ellipse(598, 500, 40, 22, C("ffb59e"))
    # whiskers
    for s in (-1, 1):
        for dy, tilt in ((-26, -34), (0, -4), (26, 28)):
            thick_line(430 + s * 96, 500 + dy,
                       430 + s * 300, 500 + dy + tilt, 6, WHITE)
    # sweat drops of guilt
    for (x, y, r) in ((716, 262, 16), (150, 240, 14)):
        polygon([(x, y - r * 1.7), (x - r * 0.8, y + r * 0.4),
                 (x + r * 0.8, y + r * 0.4)], C("8fd8ff"))
        circle(x, y + r * 0.35, r * 0.8, C("8fd8ff"))


def exclamations():
    for (x, y, s) in ((96, 120, 1.0), (900, 596, 0.75)):
        rrect(x - 13 * s, y - 52 * s, 26 * s, 66 * s, 12 * s, RED)
        circle(x, y + 36 * s, 14 * s, RED)


def draw():
    background()
    monitor()
    keyboard()
    tail()
    cat_body()
    planted_paw()
    raised_paw()
    cat_head()
    exclamations()


# ---- PNG output ----------------------------------------------------------
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * FW + x * SS) * 3 + ch
                    for dx in range(SS):
                        s += fb[base + dx * 3]
                out[i + ch] = s // (SS * SS)
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    size = write_png(out, downsample())
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
