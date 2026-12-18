"""Helper SVG: teks sebagai path (dari glyphs.json) + cek tabrakan tata letak."""
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = json.load(open(os.path.join(_HERE, "glyphs.json")))


def measure(s, size, font="body", track=0):
    f = FONTS[font]
    k = size / f["upm"]
    w = sum((f["glyphs"].get(c) or f["glyphs"]["?"])[0] for c in s) * k + track * max(len(s) - 1, 0)
    ys = [g[2] for g in ((f["glyphs"].get(c) or f["glyphs"]["?"]) for c in s) if g[2]]
    top = max((b[3] for b in ys), default=0) * k
    bot = min((b[1] for b in ys), default=0) * k
    return w, top, bot  # lebar, tinggi di atas baseline, kedalaman di bawah baseline (negatif)


class Canvas:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.defs, self.css, self.body, self.boxes = [], [], [], []
        self.used = set()

    def add(self, s):
        self.body.append(s)

    def reserve(self, name, x0, y0, x1, y1, pad=0):
        self.boxes.append((name, x0, y0, x1, y1, pad))

    def text(self, s, x, y, size, fill, font="body", anchor="start", track=0, stroke=None, sw=0,
             cls="", style="", reg=True, pad=4, shadow=None):
        """Gambar teks dengan baseline di y. Kembalikan (x0, y0, x1, y1)."""
        f = FONTS[font]
        k = size / f["upm"]
        w, top, bot = measure(s, size, font, track)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        parts, cx = [], 0.0
        for ch in s:
            g = f["glyphs"].get(ch) or f["glyphs"]["?"]
            if g[1]:
                gid = f"{font}-{ord(ch)}"
                self.used.add((gid, g[1]))
                parts.append(f'<use href="#{gid}" x="{round(cx, 1)}"/>')
            cx += g[0] + track / k
        inner = "".join(parts)
        st = f' stroke="{stroke}" stroke-width="{round(sw / k, 1)}" stroke-linejoin="round" paint-order="stroke"' if stroke else ""
        c = f' class="{cls}"' if cls else ""
        sty = f' style="{style}"' if style else ""
        tr = f'translate({round(x, 2)} {round(y, 2)}) scale({round(k, 5)} {-round(k, 5)})'
        if shadow:
            dx, dy, col = shadow
            self.body.append(f'<g transform="translate({dx} {dy})"><g transform="{tr}" fill="{col}"{st.replace(stroke or "#", col) if stroke else ""}>{inner}</g></g>')
        self.body.append(f'<g{c}{sty}><g transform="{tr}" fill="{fill}"{st}>{inner}</g></g>')
        box = (x - sw, y - top - sw, x + w + sw + (shadow[0] if shadow else 0), y - bot + sw + (shadow[1] if shadow else 0))
        if reg:
            self.boxes.append((s, *box, pad))
        return box

    def check(self):
        errs = []
        for i, a in enumerate(self.boxes):
            n, x0, y0, x1, y1, p = a
            if x0 < 0 or y0 < 0 or x1 > self.w or y1 > self.h:
                errs.append(f"keluar kanvas: '{n}' {tuple(round(v) for v in a[1:5])}")
            for b in self.boxes[i + 1:]:
                m, u0, v0, u1, v1, q = b
                g = max(p, q)
                if x0 < u1 + g and u0 < x1 + g and y0 < v1 + g and v0 < y1 + g:
                    errs.append(f"tabrakan: '{n}' vs '{m}'")
        if errs:
            raise SystemExit(f"[{self.title}]\n  " + "\n  ".join(errs))

    def svg(self):
        self.check()
        glyph_defs = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in sorted(self.used))
        css = "\n".join(self.css) + "\n@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" '
                f'aria-label="{self.title}"><title>{self.title}</title><defs>{glyph_defs}{"".join(self.defs)}</defs>'
                f'<style>{css}</style>{"".join(self.body)}</svg>')
