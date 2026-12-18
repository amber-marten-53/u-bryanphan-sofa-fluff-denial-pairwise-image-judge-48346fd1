import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import math
import random
import struct
import zlib

W = H = 1024
BUF = bytearray(W * H * 3)


def write_png(filename, width, height, pixels):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    with open(filename, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        f.write(chunk(b'IHDR', ihdr))
        f.write(chunk(b'IDAT', compressed))
        f.write(chunk(b'IEND', b''))


def vgrad(c1, c2, y0, y1):
    return (c1, c2, y0, y1)


def _blend(idx, r, g, b, a):
    if a <= 0.0:
        return
    if a >= 1.0:
        BUF[idx] = r
        BUF[idx + 1] = g
        BUF[idx + 2] = b
        return
    ia = 1.0 - a
    BUF[idx] = int(BUF[idx] * ia + r * a + 0.5)
    BUF[idx + 1] = int(BUF[idx + 1] * ia + g * a + 0.5)
    BUF[idx + 2] = int(BUF[idx + 2] * ia + b * a + 0.5)


def fill_vertical(y0, y1, ctop, cbot):
    y0 = max(0, y0)
    y1 = min(H, y1)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        r = int(ctop[0] + (cbot[0] - ctop[0]) * t + 0.5)
        g = int(ctop[1] + (cbot[1] - ctop[1]) * t + 0.5)
        b = int(ctop[2] + (cbot[2] - ctop[2]) * t + 0.5)
        off = y * W * 3
        BUF[off:off + W * 3] = bytes((r, g, b)) * W


def ellipse(cx, cy, rx, ry, fill=None, outline=None, ow=0.0, rot=0.0,
            alpha=1.0, grad=None, soft=None):
    if grad is None and fill is not None and len(fill) == 4 and isinstance(fill[0], tuple):
        grad = fill
        fill = (0, 0, 0)
    if rx <= 0 or ry <= 0 or (fill is None and outline is None and grad is None):
        return
    ca = math.cos(rot)
    sa = math.sin(rot)
    orx = rx + ow
    ory = ry + ow
    ex = math.sqrt((orx * ca) ** 2 + (ory * sa) ** 2)
    ey = math.sqrt((orx * sa) ** 2 + (ory * ca) ** 2)
    x0 = max(0, int(cx - ex - 1))
    x1 = min(W - 1, int(cx + ex + 1))
    y0 = max(0, int(cy - ey - 1))
    y1 = min(H - 1, int(cy + ey + 1))
    mn = min(rx, ry)
    mn_o = min(orx, ory)
    irx = 1.0 / rx
    iry = 1.0 / ry
    iorx = 1.0 / orx
    iory = 1.0 / ory
    if grad is not None:
        g1, g2, gy0, gy1 = grad
        giy = 1.0 / max(1e-6, gy1 - gy0)
    for y in range(y0, y1 + 1):
        py = y + 0.5 - cy
        row = y * W * 3
        if grad is not None:
            t = (y + 0.5 - gy0) * giy
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            fr = g1[0] + (g2[0] - g1[0]) * t
            fg = g1[1] + (g2[1] - g1[1]) * t
            fb = g1[2] + (g2[2] - g1[2]) * t
        if outline is not None:
            ocr, ocg, ocb = outline
        for x in range(x0, x1 + 1):
            px = x + 0.5 - cx
            if rot != 0.0:
                lx = px * ca + py * sa
                ly = -px * sa + py * ca
            else:
                lx = px
                ly = py
            idx = row + x * 3
            if outline is not None:
                qo = math.sqrt((lx * iorx) ** 2 + (ly * iory) ** 2)
                if soft is not None:
                    ao = (1.0 - qo) * soft
                else:
                    ao = (1.0 - qo) * mn_o + 0.5
                if ao > 0.0:
                    _blend(idx, ocr, ocg, ocb, alpha * (1.0 if ao > 1.0 else ao))
            if fill is not None or grad is not None:
                qi = math.sqrt((lx * irx) ** 2 + (ly * iry) ** 2)
                if soft is not None:
                    ai = (1.0 - qi) * soft
                else:
                    ai = (1.0 - qi) * mn + 0.5
                if ai > 0.0:
                    if ai > 1.0:
                        ai = 1.0
                    if grad is None:
                        fr, fg, fb = fill
                    _blend(idx, int(fr), int(fg), int(fb), alpha * ai)


def capsule(x1, y1, x2, y2, r, fill, outline=None, ow=0.0, alpha=1.0,
            grad=None):
    if grad is None and fill is not None and len(fill) == 4 and isinstance(fill[0], tuple):
        grad = fill
        fill = (0, 0, 0)
    if r <= 0:
        return
    orr = r + ow
    ex = max(x1 + orr, x2 + orr)
    ey = max(y1 + orr, y2 + orr)
    sx = min(x1 - orr, x2 - orr)
    sy = min(y1 - orr, y2 - orr)
    x0 = max(0, int(sx - 1))
    x1i = min(W - 1, int(ex + 1))
    y0 = max(0, int(sy - 1))
    y1i = min(H - 1, int(ey + 1))
    vx = x2 - x1
    vy = y2 - y1
    l2 = vx * vx + vy * vy
    il2 = 1.0 / l2 if l2 > 1e-9 else 0.0
    if grad is not None:
        g1, g2, gy0, gy1 = grad
        giy = 1.0 / max(1e-6, gy1 - gy0)
    if outline is not None:
        ocr, ocg, ocb = outline
    for y in range(y0, y1i + 1):
        py = y + 0.5
        row = y * W * 3
        if grad is not None:
            t = (py - gy0) * giy
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            fr = g1[0] + (g2[0] - g1[0]) * t
            fg = g1[1] + (g2[1] - g1[1]) * t
            fb = g1[2] + (g2[2] - g1[2]) * t
        for x in range(x0, x1i + 1):
            px = x + 0.5
            t = ((px - x1) * vx + (py - y1) * vy) * il2
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            dx = px - (x1 + t * vx)
            dy = py - (y1 + t * vy)
            dist = math.sqrt(dx * dx + dy * dy)
            idx = row + x * 3
            if outline is not None:
                ao = orr - dist + 0.5
                if ao > 0.0:
                    _blend(idx, ocr, ocg, ocb, alpha * (1.0 if ao > 1.0 else ao))
            ai = r - dist + 0.5
            if ai > 0.0:
                if ai > 1.0:
                    ai = 1.0
                if grad is None:
                    fr, fg, fb = fill
                _blend(idx, int(fr), int(fg), int(fb), alpha * ai)


def rrect(x0, y0, x1, y1, rad, fill, outline=None, ow=0.0, alpha=1.0,
          grad=None):
    if grad is None and fill is not None and len(fill) == 4 and isinstance(fill[0], tuple):
        grad = fill
        fill = (0, 0, 0)
    if ow:
        ox0, oy0, ox1, oy1, orad = x0 - ow, y0 - ow, x1 + ow, y1 + ow, rad + ow
    else:
        ox0, oy0, ox1, oy1, orad = x0, y0, x1, y1, rad
    bx0 = max(0, int(min(ox0, x0) - 1))
    bx1 = min(W - 1, int(max(ox1, x1) + 1))
    by0 = max(0, int(min(oy0, y0) - 1))
    by1 = min(H - 1, int(max(oy1, y1) + 1))
    cx = (ox0 + ox1) * 0.5
    cy = (oy0 + oy1) * 0.5
    hx = (ox1 - ox0) * 0.5 - orad
    hy = (oy1 - oy0) * 0.5 - orad
    icx = (x0 + x1) * 0.5
    icy = (y0 + y1) * 0.5
    ihx = (x1 - x0) * 0.5 - rad
    ihy = (y1 - y0) * 0.5 - rad
    if grad is not None:
        g1, g2, gy0, gy1 = grad
        giy = 1.0 / max(1e-6, gy1 - gy0)
    if outline is not None:
        ocr, ocg, ocb = outline
    for y in range(by0, by1 + 1):
        py = y + 0.5
        row = y * W * 3
        if grad is not None:
            t = (py - gy0) * giy
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            fr = g1[0] + (g2[0] - g1[0]) * t
            fg = g1[1] + (g2[1] - g1[1]) * t
            fb = g1[2] + (g2[2] - g1[2]) * t
        for x in range(bx0, bx1 + 1):
            px = x + 0.5
            idx = row + x * 3
            if outline is not None:
                qx = abs(px - cx) - hx
                qy = abs(py - cy) - hy
                if qx < 0.0:
                    qx = 0.0
                if qy < 0.0:
                    qy = 0.0
                sd = math.hypot(qx, qy) - orad
                ao = 0.5 - sd
                if ao > 0.0:
                    _blend(idx, ocr, ocg, ocb, alpha * (1.0 if ao > 1.0 else ao))
            if fill is not None:
                qx = abs(px - icx) - ihx
                qy = abs(py - icy) - ihy
                if qx < 0.0:
                    qx = 0.0
                if qy < 0.0:
                    qy = 0.0
                sd = math.hypot(qx, qy) - rad
                ai = 0.5 - sd
                if ai > 0.0:
                    if ai > 1.0:
                        ai = 1.0
                    if grad is None:
                        fr, fg, fb = fill
                    _blend(idx, int(fr), int(fg), int(fb), alpha * ai)


def polygon(pts, fill, outline=None, ow=0.0, alpha=1.0, grad=None):
    if grad is None and fill is not None and len(fill) == 4 and isinstance(fill[0], tuple):
        grad = fill
        fill = (0, 0, 0)
    n = len(pts)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bx0 = max(0, int(min(xs) - ow - 1))
    bx1 = min(W - 1, int(max(xs) + ow + 1))
    by0 = max(0, int(min(ys) - ow - 1))
    by1 = min(H - 1, int(max(ys) + ow + 1))
    if grad is not None:
        g1, g2, gy0, gy1 = grad
        giy = 1.0 / max(1e-6, gy1 - gy0)
    if outline is not None:
        ocr, ocg, ocb = outline
    for y in range(by0, by1 + 1):
        py = y + 0.5
        row = y * W * 3
        if grad is not None:
            t = (py - gy0) * giy
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            fr = g1[0] + (g2[0] - g1[0]) * t
            fg = g1[1] + (g2[1] - g1[1]) * t
            fb = g1[2] + (g2[2] - g1[2]) * t
        for x in range(bx0, bx1 + 1):
            px = x + 0.5
            inside = False
            md2 = 1e30
            j = n - 1
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[j]
                if (ay > py) != (by > py):
                    xin = (bx - ax) * (py - ay) / (by - ay) + ax
                    if px < xin:
                        inside = not inside
                ex = bx - ax
                ey = by - ay
                l2 = ex * ex + ey * ey
                if l2 > 1e-9:
                    t = ((px - ax) * ex + (py - ay) * ey) / l2
                    if t < 0.0:
                        t = 0.0
                    elif t > 1.0:
                        t = 1.0
                    dx = px - (ax + t * ex)
                    dy = py - (ay + t * ey)
                    d2 = dx * dx + dy * dy
                    if d2 < md2:
                        md2 = d2
                j = i
            d = math.sqrt(md2)
            sd = -d if inside else d
            idx = row + x * 3
            if outline is not None:
                ao = 0.5 - (sd - ow)
                if ao > 0.0:
                    _blend(idx, ocr, ocg, ocb, alpha * (1.0 if ao > 1.0 else ao))
            ai = 0.5 - sd
            if ai > 0.0:
                if ai > 1.0:
                    ai = 1.0
                if grad is None:
                    fr, fg, fb = fill
                _blend(idx, int(fr), int(fg), int(fb), alpha * ai)


def puff(cx, cy, r, alpha=1.0):
    if r <= 0:
        return
    ellipse(cx, cy, r + 3.0, r + 3.0, fill=(146, 168, 178), alpha=alpha)
    ellipse(cx, cy, r, r, fill=(255, 253, 245),
            grad=vgrad((255, 254, 248), (221, 232, 237), cy - r, cy + r),
            alpha=alpha)
    ellipse(cx - r * 0.28, cy - r * 0.30, r * 0.42, r * 0.30,
            fill=(255, 255, 253), alpha=0.72 * alpha)


def feather(cx, cy, length, rot, alpha=1.0):
    ca = math.cos(rot)
    sa = math.sin(rot)
    ellipse(cx, cy, length * 0.62, length * 0.20, fill=(250, 241, 222),
            outline=(150, 166, 174), ow=2.0, rot=rot, alpha=alpha)
    capsule(cx - ca * length * 0.5, cy - sa * length * 0.5,
            cx + ca * length * 0.5, cy + sa * length * 0.5,
            1.6, (170, 148, 118), alpha=alpha)


def paint_room():
    fill_vertical(0, 650, (250, 238, 216), (231, 205, 170))
    ellipse(150, 30, 320, 240, fill=(255, 246, 210), alpha=0.38, soft=1.7)
    # framed paw-print picture
    rrect(108, 86, 288, 246, 10, fill=(120, 77, 42),
          outline=(64, 36, 16), ow=5)
    rrect(124, 102, 272, 230, 5, fill=(247, 234, 207),
          outline=(174, 135, 86), ow=4)
    pc = (160, 111, 66)
    ellipse(198, 181, 30, 24, fill=pc)
    ellipse(162, 155, 11, 14, fill=pc, rot=-0.35)
    ellipse(186, 140, 11, 14, fill=pc)
    ellipse(212, 140, 11, 14, fill=pc)
    ellipse(235, 155, 11, 14, fill=pc, rot=0.35)
    # baseboard and wooden floor
    rrect(0, 610, 1024, 652, 0, fill=(239, 223, 198),
          outline=(181, 154, 123), ow=3)
    capsule(0, 618, 1024, 618, 2.5, (255, 250, 238), alpha=0.6)
    fill_vertical(650, 1024, (191, 131, 79), (124, 77, 42))
    for y in (700, 760, 832, 912, 988):
        capsule(0, y, 1024, y, 1.6, (111, 67, 34), alpha=0.42)
    for x4, x5, ya, yb in ((230, 230, 650, 700), (640, 640, 650, 700),
                           (900, 900, 650, 700), (420, 420, 700, 760),
                           (780, 780, 700, 760), (200, 200, 760, 832),
                           (580, 580, 760, 832), (930, 930, 760, 832),
                           (340, 340, 832, 912), (720, 720, 832, 912),
                           (150, 150, 912, 988), (520, 520, 912, 988),
                           (860, 860, 912, 988)):
        capsule(x4, ya, x5, yb, 1.4, (108, 64, 32), alpha=0.35)
    # oval rug
    ellipse(512, 852, 440, 148, fill=(42, 76, 75), outline=(30, 61, 60), ow=7)
    ellipse(512, 848, 416, 137, fill=(90, 137, 129),
            grad=vgrad((112, 158, 148), (62, 105, 101), 710, 990))
    ellipse(512, 848, 398, 125, fill=(213, 193, 158),
            outline=(141, 124, 98), ow=3)
    ellipse(512, 848, 382, 114, fill=(75, 121, 115))
    ellipse(512, 848, 352, 99, fill=(62, 105, 100))
    for dx in (-300, -240, 240, 300):
        ellipse(512 + dx, 848, 22, 12, fill=(104, 146, 137), alpha=0.7)
        ellipse(512 + dx, 848, 11, 6, fill=(213, 193, 158), alpha=0.8)
    for dy in (-70, 70):
        ellipse(512, 848 + dy, 28, 12, fill=(104, 146, 137), alpha=0.6)
    # soft shadow under the sofa
    ellipse(512, 706, 438, 68, fill=(26, 21, 17), alpha=0.28, soft=2.6)


def paint_sofa():
    line = (17, 37, 44)
    rrect(150, 320, 874, 640, 64,
          fill=vgrad((70, 117, 128), (33, 68, 79), 320, 640),
          outline=line, ow=7)
    # back cushions
    rrect(188, 346, 496, 560, 42,
          fill=vgrad((84, 134, 143), (54, 97, 107), 346, 560),
          outline=line, ow=5)
    rrect(524, 346, 836, 560, 42,
          fill=vgrad((82, 131, 140), (52, 94, 104), 346, 560),
          outline=line, ow=5)
    for bx, by in ((274, 414), (342, 414), (410, 414),
                   (308, 474), (376, 474)):
        ellipse(bx, by, 6.5, 6.5, fill=(42, 83, 93))
        ellipse(bx - 2, by - 2, 2.2, 2.2, fill=(112, 158, 164), alpha=0.8)
    for bx, by in ((570, 414), (638, 414), (706, 414),
                   (604, 474), (672, 474)):
        ellipse(bx, by, 6.5, 6.5, fill=(42, 83, 93))
        ellipse(bx - 2, by - 2, 2.2, 2.2, fill=(112, 158, 164), alpha=0.8)
    # seat base and cushions
    rrect(148, 558, 876, 708, 40,
          fill=vgrad((51, 91, 101), (28, 59, 69), 558, 708),
          outline=line, ow=7)
    rrect(174, 544, 500, 654, 34,
          fill=vgrad((91, 142, 150), (58, 102, 111), 544, 654),
          outline=line, ow=5)
    rrect(520, 544, 848, 654, 34,
          fill=vgrad((88, 138, 146), (56, 99, 108), 544, 654),
          outline=line, ow=5)
    capsule(210, 612, 470, 612, 2.2, (36, 70, 78), alpha=0.5)
    capsule(550, 612, 815, 612, 2.2, (36, 70, 78), alpha=0.5)
    # padded arms
    rrect(112, 430, 206, 704, 46,
          fill=vgrad((78, 128, 138), (37, 76, 87), 430, 704),
          outline=line, ow=7)
    rrect(818, 430, 912, 704, 46,
          fill=vgrad((76, 126, 136), (36, 74, 85), 430, 704),
          outline=line, ow=7)
    rrect(128, 448, 190, 472, 10, fill=(126, 172, 178), alpha=0.55)
    rrect(834, 448, 896, 472, 10, fill=(126, 172, 178), alpha=0.55)
    # sofa feet
    rrect(190, 698, 232, 752, 8, fill=(83, 51, 27),
          outline=(43, 24, 12), ow=4)
    rrect(794, 698, 836, 752, 8, fill=(83, 51, 27),
          outline=(43, 24, 12), ow=4)
    # jagged tear in the right back cushion
    hole = [(624, 394), (674, 370), (742, 378), (790, 358),
            (816, 412), (805, 468), (824, 504), (770, 522),
            (730, 548), (690, 528), (648, 520), (660, 468),
            (632, 440)]
    polygon(hole, fill=(19, 23, 25), outline=(14, 31, 37), ow=5)
    polygon([(624, 394), (590, 376), (610, 420), (640, 432)],
            fill=(106, 153, 160), outline=line, ow=4)
    polygon([(816, 412), (846, 398), (828, 448), (805, 468)],
            fill=(96, 144, 152), outline=line, ow=4)
    polygon([(730, 548), (742, 580), (700, 560), (690, 528)],
            fill=(88, 136, 144), outline=line, ow=4)
    polygon([(648, 520), (618, 536), (632, 496), (660, 468)],
            fill=(116, 162, 168), outline=line, ow=4)
    # exposed spring
    sp = [(670, 506), (686, 484), (668, 468), (696, 456),
          (682, 438), (710, 428)]
    for i in range(0, len(sp) - 1):
        capsule(sp[i][0], sp[i][1], sp[i + 1][0], sp[i + 1][1], 4.2,
                (174, 182, 186), outline=(68, 80, 86), ow=2.5)
    # torn seam on right seat cushion
    polygon([(744, 596), (800, 586), (828, 612), (822, 646),
             (774, 652), (734, 636)], fill=(21, 24, 26),
            outline=line, ow=4)
    polygon([(744, 596), (716, 584), (726, 618), (734, 636)],
            fill=(103, 151, 158), outline=line, ow=4)


def paint_fluff_back():
    # the great cushion eruption behind the sofa's right side
    big = [
        (886, 365, 52), (865, 302, 58), (808, 286, 68), (744, 300, 64),
        (678, 326, 58), (626, 302, 44), (720, 226, 60), (788, 206, 64),
        (852, 214, 52), (918, 270, 42), (944, 332, 36), (614, 366, 36),
        (586, 330, 30), (760, 548, 46), (812, 566, 38), (846, 596, 34),
        (700, 560, 40), (660, 530, 34), (892, 470, 34), (930, 410, 28),
        (650, 230, 44), (700, 176, 42), (748, 150, 36), (806, 148, 32),
        (860, 162, 28), (924, 206, 26), (642, 418, 30), (820, 438, 28),
        (762, 500, 32), (716, 520, 27),
    ]
    for cx, cy, r in big:
        puff(cx, cy, r)
    # stray bits already airborne
    for cx, cy, r in ((585, 155, 18), (530, 200, 12), (372, 180, 14),
                      (305, 260, 11), (925, 155, 16), (958, 360, 13),
                      (660, 98, 10), (420, 120, 9)):
        puff(cx, cy, r)
    feather(560, 255, 44, 0.62)
    feather(380, 305, 38, -0.42)
    feather(905, 460, 32, 0.18)
    feather(300, 355, 34, 0.12)


def paint_dog():
    line = (58, 33, 14)
    # ground shadow under the dog
    ellipse(488, 884, 270, 48, fill=(20, 17, 13), alpha=0.30, soft=2.4)
    # sweeping fluffy tail behind the body
    tsegs = [(602, 786, 674, 804, 40), (668, 804, 746, 790, 37),
             (738, 792, 798, 752, 33), (790, 756, 824, 696, 29),
             (818, 706, 834, 648, 26)]
    for x1, y1, x2, y2, r in tsegs:
        capsule(x1, y1, x2, y2, r + 6, line)
    ellipse(836, 626, 46, 56, fill=line, rot=0.25)
    tg = vgrad((238, 180, 95), (186, 120, 46), 620, 838)
    for x1, y1, x2, y2, r in tsegs:
        capsule(x1, y1, x2, y2, r, None, grad=tg)
    ellipse(836, 626, 40, 50, fill=None, rot=0.25, grad=tg)
    ellipse(826, 612, 20, 28, fill=(249, 207, 136), alpha=0.5, rot=0.25)
    for x1, y1, x2, y2, r in ((618, 774, 676, 789, 6),
                              (692, 787, 752, 770, 6),
                              (766, 750, 802, 710, 5),
                              (612, 818, 686, 833, 5),
                              (720, 822, 778, 789, 5)):
        capsule(x1, y1, x2, y2, r, (176, 108, 42), alpha=0.42)

    # body silhouette: haunches, torso, front legs and paws
    body_ell = [(392, 762, 112, 126, 0), (596, 764, 122, 128, 0),
                (492, 706, 168, 160, 0)]
    body_caps = [(430, 735, 414, 842, 38), (556, 735, 574, 842, 38)]
    body_paws = [(406, 864, 62, 32, 0), (578, 864, 62, 32, 0)]
    hind_paws = [(326, 860, 52, 27, 0), (658, 860, 52, 27, 0)]
    for cx, cy, rx, ry, rot in body_ell + body_paws + hind_paws:
        ellipse(cx, cy, rx + 6, ry + 6, fill=line, rot=rot)
    for x1, y1, x2, y2, r in body_caps:
        capsule(x1, y1, x2, y2, r + 6, line)
    bg = vgrad((235, 175, 88), (182, 116, 45), 630, 905)
    for cx, cy, rx, ry, rot in body_ell:
        ellipse(cx, cy, rx, ry, fill=None, grad=bg, rot=rot)
    for x1, y1, x2, y2, r in body_caps:
        capsule(x1, y1, x2, y2, r, None, grad=bg)
    for cx, cy, rx, ry, rot in body_paws:
        ellipse(cx, cy, rx, ry, fill=None, grad=bg, rot=rot)
    for cx, cy, rx, ry, rot in hind_paws:
        ellipse(cx, cy, rx, ry, fill=None,
                grad=vgrad((207, 144, 63), (165, 102, 39), 835, 895), rot=rot)
    ellipse(420, 630, 118, 84, fill=(250, 203, 130), alpha=0.26)
    for x1, y1, x2, y2 in ((610, 754, 626, 786), (366, 742, 352, 774),
                           (440, 782, 430, 820), (572, 782, 584, 820)):
        capsule(x1, y1, x2, y2, 5, (170, 104, 40), alpha=0.38)
    # cream chest ruff
    ellipse(488, 678, 96, 116,
            fill=vgrad((251, 226, 181), (229, 184, 113), 565, 800))
    for cx, cy, rx, ry in ((424, 714, 36, 46), (552, 714, 36, 46),
                          (448, 772, 34, 42), (528, 772, 34, 42),
                          (488, 804, 38, 31), (396, 688, 29, 36),
                          (580, 688, 29, 36)):
        ellipse(cx, cy, rx, ry, fill=(247, 216, 166), alpha=0.88)
    for x1, y1, x2, y2 in ((462, 648, 458, 704), (510, 656, 514, 718),
                           (436, 736, 430, 780), (542, 736, 548, 780),
                           (488, 750, 486, 802)):
        capsule(x1, y1, x2, y2, 4, (214, 163, 94), alpha=0.42)

    # red collar and gold tag
    csegs = [(402, 598, 436, 620), (436, 620, 536, 620),
             (536, 620, 570, 598)]
    for x1, y1, x2, y2 in csegs:
        capsule(x1, y1, x2, y2, 18, (110, 26, 25))
    for x1, y1, x2, y2 in csegs:
        capsule(x1, y1, x2, y2, 14, (201, 55, 50))
    capsule(432, 612, 536, 612, 4, (240, 110, 96), alpha=0.6)
    ellipse(486, 642, 23, 27, fill=(126, 86, 23), outline=(126, 86, 23), ow=0)
    ellipse(486, 640, 19, 23, fill=(246, 202, 87),
            grad=vgrad((255, 230, 142), (216, 160, 53), 617, 668))
    ellipse(480, 630, 6, 4, fill=(255, 246, 200), alpha=0.7)
    ellipse(486, 642, 7, 6, fill=(141, 96, 28), alpha=0.65)
    ellipse(478, 633, 2.5, 3, fill=(141, 96, 28), alpha=0.65)
    ellipse(486, 631, 2.5, 3, fill=(141, 96, 28), alpha=0.65)
    ellipse(494, 633, 2.5, 3, fill=(141, 96, 28), alpha=0.65)

    # head silhouette with floppy ears
    ellipse(486, 452, 152, 136, fill=line)
    ellipse(486, 452, 146, 130, fill=None,
            grad=vgrad((244, 188, 104), (207, 140, 59), 325, 590))
    ellipse(460, 394, 88, 55, fill=(252, 206, 130), alpha=0.28)
    for ex, ey, rot in ((356, 500, -0.20), (616, 500, 0.20)):
        ellipse(ex, ey, 60, 104, fill=line, rot=rot)
        ellipse(ex, ey, 54, 98, fill=None, rot=rot,
                grad=vgrad((229, 164, 78), (165, 99, 35), 405, 610))
        ellipse(ex, ey + 2, 27, 64, fill=(176, 106, 43), rot=rot, alpha=0.9)
    for x1, y1, x2, y2 in ((336, 540, 326, 580), (352, 548, 348, 588),
                           (636, 540, 646, 580), (620, 548, 624, 588)):
        capsule(x1, y1, x2, y2, 5, (198, 131, 55), alpha=0.7)

    # cream muzzle and chin
    mg = vgrad((253, 232, 191), (231, 193, 134), 470, 590)
    ellipse(450, 522, 67, 52, fill=None, grad=mg)
    ellipse(522, 522, 67, 52, fill=None, grad=mg)
    ellipse(486, 556, 64, 38, fill=None,
            grad=vgrad((250, 225, 183), (231, 191, 132), 520, 595))
    ellipse(486, 596, 42, 12, fill=(155, 102, 45), alpha=0.35)
    # cheek blush
    ellipse(409, 514, 26, 15, fill=(232, 127, 102), alpha=0.22)
    ellipse(563, 514, 26, 15, fill=(232, 127, 102), alpha=0.22)

    # expressive eyes looking innocently off to the side
    for ex, ey in ((440, 450), (532, 450)):
        ellipse(ex, ey, 38, 42, fill=(252, 248, 238),
                outline=line, ow=5)
    for ix, iy in ((432, 444), (524, 444)):
        ellipse(ix, iy, 18, 20, fill=(111, 67, 27))
        ellipse(ix - 1, iy - 1, 10, 11.5, fill=(25, 15, 9))
        ellipse(ix - 8, iy - 8, 5.5, 5.5, fill=(255, 255, 251))
        ellipse(ix + 5, iy + 4, 2.5, 2.5, fill=(255, 255, 251), alpha=0.8)
    capsule(417, 398, 462, 390, 7, (128, 76, 30), alpha=0.80)
    capsule(514, 382, 559, 373, 7, (128, 76, 30), alpha=0.80)
    capsule(425, 394, 455, 389, 2.5, (220, 162, 84), alpha=0.6)

    # nose, closed smug smile, whisker dots
    ellipse(486, 510, 31, 23, fill=(37, 24, 15),
            outline=(20, 12, 7), ow=4)
    ellipse(477, 502, 10, 6, fill=(121, 95, 78), alpha=0.65)
    ellipse(477, 516, 4, 3, fill=(12, 8, 6))
    ellipse(495, 516, 4, 3, fill=(12, 8, 6))
    mouth = (69, 38, 18)
    for x1, y1, x2, y2 in ((486, 532, 486, 548),
                           (486, 548, 468, 554), (468, 554, 450, 550),
                           (450, 550, 438, 540),
                           (486, 548, 504, 554), (504, 554, 522, 550),
                           (522, 550, 534, 540)):
        capsule(x1, y1, x2, y2, 3.8, mouth)
    for wx, wy in ((428, 520), (438, 532), (448, 543),
                   (544, 520), (534, 532), (524, 543)):
        ellipse(wx, wy, 3, 3, fill=(137, 91, 50), alpha=0.72)
    # forehead and cheek fur accents
    for x1, y1, x2, y2 in ((428, 364, 456, 350), (486, 350, 512, 342),
                           (404, 470, 392, 512), (568, 470, 580, 512)):
        capsule(x1, y1, x2, y2, 4.5, (250, 203, 126), alpha=0.55)

    # telltale cotton tufts caught on the supposedly innocent dog
    puff(492, 336, 22)
    puff(516, 329, 16)
    puff(470, 344, 14)
    puff(627, 442, 12)


def paint_fluff_front():
    # torn cushion corner on the floor
    polygon([(188, 905), (226, 878), (282, 870), (302, 902),
             (286, 940), (238, 952), (200, 936)],
            fill=(92, 141, 148), outline=(18, 39, 46), ow=5)
    polygon([(210, 898), (250, 884), (274, 892), (250, 912),
             (216, 918)], fill=(69, 113, 122), alpha=0.6)
    capsule(224, 914, 268, 900, 2.5, (35, 69, 77), alpha=0.6)
    ellipse(244, 925, 6, 6, fill=(40, 77, 85))
    # cushions' worth of fluff spilled around the proud sitter
    piles = [
        (310, 900, 48), (255, 922, 38), (360, 925, 42), (415, 942, 34),
        (495, 950, 32), (575, 940, 38), (650, 922, 46), (710, 948, 36),
        (790, 920, 44), (850, 938, 34), (910, 905, 28), (290, 948, 28),
        (455, 938, 26), (660, 935, 26), (376, 902, 28), (612, 906, 30),
    ]
    for cx, cy, r in piles:
        puff(cx, cy, r)
    for cx, cy, r in ((285, 645, 12), (955, 576, 10), (880, 800, 15),
                      (220, 820, 14)):
        puff(cx, cy, r)
    feather(332, 620, 26, -0.30)
    feather(864, 610, 24, 0.40)


def generate_image():
    global BUF
    BUF = bytearray(W * H * 3)
    paint_room()
    paint_sofa()
    paint_fluff_back()
    paint_dog()
    paint_fluff_front()
    os.makedirs('/output', exist_ok=True)
    write_png('/output/entry.png', W, H, BUF)


if __name__ == '__main__':
    generate_image()
