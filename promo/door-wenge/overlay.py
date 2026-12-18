"""Branding + engineering-style labels drawn over each output frame (cairo)."""
import os, math
import cairocffi as cairo
from PIL import Image
from timeline import FPS, B0, C0, D0, FEATURES

HERE = os.path.dirname(os.path.abspath(__file__))
GOLD = (0.86, 0.69, 0.38)
DARK = (0.13, 0.09, 0.06)
FONT = "Montserrat"
_LOGO = None


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Painter:
    def __init__(self, w, h):
        self.W, self.H, self.S = w, h, w / 720.0
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        self.c = cairo.Context(self.surf)

    # ---------- primitives ----------
    def text(self, x, y, s, size, bold=True, col=(1, 1, 1), align="left", alpha=1.0):
        c, S = self.c, self.S
        c.select_font_face(FONT, 0, 1 if bold else 0)
        c.set_font_size(size * S)
        xb, yb, w, h, _, _ = c.text_extents(s)
        X = x * S
        if align == "center":
            X -= w / 2 + xb
        elif align == "right":
            X -= w + xb
        c.set_source_rgba(*col, alpha)
        c.move_to(X, y * S)
        c.show_text(s)

    def rrect(self, x, y, w, h, r):
        c = self.c
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        c.close_path()

    def label(self, x, y, s, size=22, align="left", alpha=1.0):
        """tag anchored at pixel (x,y) of the 720-wide frame"""
        c, S = self.c, self.S
        c.select_font_face(FONT, 0, 1)
        c.set_font_size(size * S)
        xb, yb, w, h, _, _ = c.text_extents(s)
        pad, ph = 12 * S, 10 * S
        bw, bh = w + 2 * pad, size * S + 2 * ph
        X, Y = x * S, y * S
        bx = X if align == "left" else (X - bw if align == "right" else X - bw / 2)
        by = Y - bh / 2
        self.rrect(bx, by, bw, bh, 8 * S)
        c.set_source_rgba(*DARK, 0.88 * alpha); c.fill_preserve()
        c.set_source_rgba(*GOLD, alpha); c.set_line_width(2 * S); c.stroke()
        c.set_source_rgba(1, 1, 1, alpha)
        c.move_to(bx + pad - xb, by + ph + size * S * 0.82)
        c.show_text(s)

    def line(self, p, q, w=2.4, alpha=1.0):
        c, S = self.c, self.S
        c.set_source_rgba(*GOLD, alpha); c.set_line_width(w * S)
        c.move_to(p[0] * S, p[1] * S); c.line_to(q[0] * S, q[1] * S); c.stroke()

    def arrow(self, tip, frm, alpha=1.0):
        c, S = self.c, self.S
        a = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
        L, A = 14, 0.45
        c.set_source_rgba(*GOLD, alpha)
        c.move_to(tip[0] * S, tip[1] * S)
        c.line_to((tip[0] - L * math.cos(a - A)) * S, (tip[1] - L * math.sin(a - A)) * S)
        c.line_to((tip[0] - L * math.cos(a + A)) * S, (tip[1] - L * math.sin(a + A)) * S)
        c.close_path(); c.fill()

    # ---------- composed elements ----------
    def dim(self, a, b, off, txt, prog, horiz=True):
        if prog <= 0:
            return
        A = (a[0], a[1] + off) if horiz else (a[0] + off, a[1])
        B = (b[0], b[1] + off) if horiz else (b[0] + off, b[1])
        e = ease(prog)
        self.line(a, A, 1.6, 0.9 * e); self.line(b, B, 1.6, 0.9 * e)
        m = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        pa = (m[0] + (A[0] - m[0]) * e, m[1] + (A[1] - m[1]) * e)
        pb = (m[0] + (B[0] - m[0]) * e, m[1] + (B[1] - m[1]) * e)
        self.line(pa, pb, 2.6)
        if e > 0.05:
            self.arrow(pa, m, e); self.arrow(pb, m, e)
        ta = ease((prog - 0.5) * 2)
        if ta > 0:
            self.label(m[0], m[1], txt, 24, "center", ta)

    def callout(self, pt, lx, ly, txt, prog, align="left", fade=1.0):
        if prog <= 0 or fade <= 0:
            return
        c, S = self.c, self.S
        e = ease(prog) * fade
        c.set_source_rgba(*GOLD, e); c.arc(pt[0] * S, pt[1] * S, 7 * S, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(1, 1, 1, e); c.arc(pt[0] * S, pt[1] * S, 3 * S, 0, 2 * math.pi); c.fill()
        k = ease(prog)
        mid = (pt[0] + (lx - pt[0]) * k, pt[1] + (ly - pt[1]) * k)
        self.line(pt, mid, 2.2, fade)
        ta = ease((prog - 0.55) * 2.2) * fade
        if ta > 0:
            self.label(lx, ly, txt, 22, align, ta)

    def brand_bar(self, alpha=1.0):
        if alpha <= 0:
            return
        c, S = self.c, self.S
        h = 92 * S
        c.set_source_rgba(*DARK, 0.9 * alpha); c.rectangle(0, self.H - h, self.W, h); c.fill()
        c.set_source_rgba(*GOLD, alpha); c.rectangle(0, self.H - h, self.W, 3 * S); c.fill()
        self.text(360, 1280 - 92 + 38, "DOORS & WOOD  |  NASIR TRADING COMPANY", 21, True, GOLD, "center", alpha)
        self.text(360, 1280 - 92 + 70, "doorsnwood.com", 20, False, (1, 1, 1), "center", alpha)

    def logo(self, cx, cy, width, alpha=1.0):
        global _LOGO
        if alpha <= 0:
            return
        if _LOGO is None:
            _LOGO = cairo.ImageSurface.create_from_png(os.path.join(HERE, "assets", "logo.png"))
        c, S = self.c, self.S
        sx, sy, sw, sh = 250, 100, 652, 490          # visible logo area inside the 1152x768 png
        sc = width * S / sw
        c.save()
        c.translate(cx * S - sw * sc / 2, cy * S - sh * sc / 2)
        c.scale(sc, sc)
        c.rectangle(0, 0, sw, sh); c.clip()
        c.set_source_surface(_LOGO, -sx, -sy)
        c.paint_with_alpha(alpha)
        c.restore()

    def logo_on_card(self, cx, cy, width, alpha):
        """logo is dark brown: put it on a light card when the background is dark"""
        if alpha <= 0:
            return
        c, S = self.c, self.S
        w, h = (width + 60) * S, (width * 490 / 652 + 30) * S
        self.rrect(cx * S - w / 2, cy * S - h / 2, w, h, 16 * S)
        c.set_source_rgba(0.95, 0.92, 0.86, 0.96 * alpha); c.fill()
        self.logo(cx, cy, width, alpha)

    def features(self, t):
        c, S = self.c, self.S
        a = ease((t - 19.1) / 0.5)
        if a <= 0:
            return
        x, y0, rowh = 40, 560, 62
        self.rrect(x * S, (y0 - 60) * S, 470 * S, (len(FEATURES) * rowh + 80) * S, 14 * S)
        c.set_source_rgba(*DARK, 0.82 * a); c.fill_preserve()
        c.set_source_rgba(*GOLD, a); c.set_line_width(2 * S); c.stroke()
        self.text(x + 24, y0 - 18, "WHY WENGE?", 24, True, GOLD, "left", a)
        for i, (txt, ts) in enumerate(FEATURES):
            k = ease((t - ts) / 0.45)
            if k <= 0:
                continue
            yy = y0 + 30 + i * rowh
            dx = (1 - k) * 30
            # check mark
            c.set_source_rgba(*GOLD, k); c.set_line_width(4 * S)
            c.move_to((x + 28 + dx) * S, (yy - 9) * S)
            c.line_to((x + 38 + dx) * S, (yy + 1) * S)
            c.line_to((x + 56 + dx) * S, (yy - 20) * S)
            c.stroke()
            self.text(x + 72 + dx, yy, txt, 25, True, (1, 1, 1), "left", k)

    def end_card(self, t):
        c, S = self.c, self.S
        a = ease((t - D0 / FPS) / 0.8)
        c.set_source_rgba(0.06, 0.04, 0.03, 0.72 * a); c.rectangle(0, 0, self.W, self.H); c.fill()
        self.logo_on_card(360, 360, 360, a)
        b = ease((t - D0 / FPS - 0.6) / 0.7)
        self.text(360, 640, "NASIR TRADING COMPANY", 30, True, GOLD, "center", b)
        c.set_source_rgba(*GOLD, b); c.rectangle(210 * S, 668 * S, 300 * S, 2 * S); c.fill()
        self.text(360, 740, "0321 2620327", 40, True, (1, 1, 1), "center", b)
        self.text(360, 800, "0345 3042367", 40, True, (1, 1, 1), "center", b)
        d = ease((t - D0 / FPS - 1.2) / 0.7)
        self.label(360, 900, "doorsnwood.com", 30, "center", d)
        self.text(360, 990, "Made to your size  |  Delivery all over Pakistan", 21, False, (0.92, 0.88, 0.80), "center", d)

    def to_image(self):
        self.surf.flush()
        return Image.frombuffer("RGBA", (self.W, self.H), bytes(self.surf.get_data()), "raw", "BGRA", 0, 1)


def draw(base, pts, f):
    """base: PIL RGB render, pts: projected points of its render, f: output frame"""
    t = f / FPS
    p = Painter(*base.size)
    if f < B0:                                  # door opens
        out = ease((t - 5.5) / 0.5)
        p.logo(360, 150, 300, ease((t - 0.3) / 1.2) * (1 - out))
        k = ease((t - 2.2) / 0.8) * (1 - out)
        p.text(360, 1100, "SOLID WENGE WOOD DOOR", 34, True, DARK, "center", k)
        p.text(360, 1142, "Raised panel design", 22, False, DARK, "center", k)
    elif f < C0:                                # size drawing
        u = t - B0 / FPS
        p.text(360, 120, "DOOR SIZE", 34, True, DARK, "center", ease(u / 0.6))
        p.dim(pts["door_bl"], pts["door_br"], 46, "39 in", (u - 0.5) / 1.6)
        p.dim(pts["door_tl"], pts["door_bl"], -58, "81 in", (u - 1.8) / 1.6, horiz=False)
        k = ease((u - 3.4) / 0.6)
        if k > 0:
            p.label(pts["door_br"][0] + 30, (pts["door_tl"][1] + pts["door_bl"][1]) / 2, "1.5 in thick", 22, "left", k)
        p.brand_bar(ease(u / 0.6))
    elif f < D0:                                # close-up, then features
        fade = 1 - ease((t - 19.0) / 0.5)
        p.callout(pts["panel_bevel"], 330, 1010, "Raised panel edge", (t - 12.5) / 1.2, "center", fade)
        p.callout(pts["edge_mid"], 700, 760, "1.5 in thick", (t - 14.0) / 1.2, "right", fade)
        p.callout(pts["grain"], 60, 250, "Real Wenge grain", (t - 15.9) / 1.2, "left", fade)
        p.features(t)
        p.brand_bar(1.0)
    else:
        p.end_card(t)
    img = base.convert("RGBA")
    img.alpha_composite(p.to_image())
    return img.convert("RGB")
