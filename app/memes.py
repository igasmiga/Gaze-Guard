"""The meme wall: original drawings made with Pillow, plus the user's own pictures."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageOps

INK, RED, YELLOW, BLUE = "#13251c", "#d91f2b", "#ffd60a", "#cfe6ff"
CARD_W, GAP = 270, 24
K = 6  # drawings are made 6x larger than their 200x130 grid, then scaled down


class Pen:
    """Draws on a 200x130 grid with thick round lines."""

    def __init__(self):
        self.img = Image.new("RGBA", (200 * K, 130 * K), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def line(self, *pts, color=INK, w=5):
        pts = [(x * K, y * K) for x, y in pts]
        r = w * K / 2
        self.d.line(pts, fill=color, width=w * K)
        for x, y in pts:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def curve(self, a, c, b, **kw):
        ts = [i / 24 for i in range(25)]
        self.line(*[tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r
                          for p, q, r in zip(a, c, b)) for t in ts], **kw)

    def poly(self, *pts, fill):
        self.d.polygon([(x * K, y * K) for x, y in pts], fill=fill)
        self.line(*pts, pts[0])

    def rect(self, x, y, w, h, fill, r=0):
        o = 2.5  # the outline is centred on the edge
        self.d.rounded_rectangle([v * K for v in (x - o, y - o, x + w + o, y + h + o)],
                                 (r + o) * K, fill=fill, outline=INK, width=5 * K)

    def oval(self, x, y, rx, ry, fill=None):
        o = 2.5
        self.d.ellipse([v * K for v in (x - rx - o, y - ry - o, x + rx + o, y + ry + o)],
                       fill=fill, outline=INK, width=5 * K)

    def face(self, x, y):
        self.oval(x, y, 19, 19, "#ffe3c2")
        self.line((x - 7, y - 4), (x - 7, y - 3))
        self.line((x + 7, y - 4), (x + 7, y - 3))
        self.curve((x - 7, y + 10), (x, y + 3), (x + 7, y + 10))


def couch(p):
    p.rect(24, 34, 152, 60, "#e0785c", 12)
    p.rect(14, 84, 172, 30, "#c9583d", 8)
    p.face(54, 64)
    p.line((72, 76), (124, 80), (160, 78))
    p.line((90, 77), (112, 55))
    p.rect(106, 38, 15, 24, "#4b9be0", 2)


def sign(p):
    p.face(62, 30)
    p.line((62, 49), (62, 93), (47, 123))
    p.line((62, 93), (77, 123))
    p.line((62, 64), (96, 70))
    p.rect(92, 42, 94, 52, "#d9b382")
    p.line((106, 60), (172, 60))
    p.line((106, 76), (150, 76))


def graph(p):
    p.line((24, 12), (24, 116), (184, 116))
    p.line((34, 26), (70, 42), (96, 33), (130, 75), (170, 107), color=RED, w=8)
    p.line((170, 84), (170, 107), (147, 107), color=RED, w=8)


def fridge(p):
    p.rect(106, 8, 66, 112, BLUE, 5)
    p.line((106, 50), (172, 50))
    p.line((116, 26), (116, 38))
    p.line((116, 62), (116, 82))
    p.face(52, 38)
    p.line((52, 57), (52, 93), (39, 120))
    p.line((52, 93), (65, 120))
    p.line((52, 70), (98, 68))


def pigeon(p):
    p.oval(100, 74, 46, 29, "#9fb0bd")
    p.oval(146, 42, 17, 17, "#9fb0bd")
    p.poly((162, 42), (177, 47), (162, 51), fill="#ffb000")
    p.line((149, 38), (149, 39))
    p.line((90, 102), (90, 120))
    p.line((108, 102), (108, 120))
    p.line((54, 76), (28, 62))
    p.poly((140, 60), (147, 86), (154, 66), fill=RED)


def phone(p):
    p.rect(66, 6, 68, 118, "#fff", 9)
    p.line((80, 30), (120, 30))
    p.line((80, 48), (120, 48))
    p.line((80, 66), (106, 66))
    p.oval(100, 108, 4, 4)
    for a, b in (((44, 40), (28, 32)), ((44, 64), (24, 64)), ((156, 40), (172, 32)), ((156, 64), (176, 64))):
        p.line(a, b, color=RED)


def cap(p):
    p.line((58, 72), (58, 100))
    p.curve((58, 100), (100, 122), (142, 100))
    p.line((142, 100), (142, 72))
    p.poly((100, 28), (24, 58), (100, 88), (176, 58), fill=INK)
    p.line((176, 58), (176, 94))
    p.line((34, 116), (56, 116))
    p.line((144, 116), (166, 116))


def captions(n):
    return [
        (couch, f"{n}, senior scrolling specialist"), (graph, "Your grades, live"),
        (sign, "Will explain sensors for food"), (phone, "0 employers viewed your profile"),
        (pigeon, "This pigeon got the job instead"), (fridge, "Work experience: opening the fridge"),
        (cap, "Degree used as a coffee mat"), (couch, "Five more minutes, said in 2019"),
        (sign, "Networking event: the bus stop"), (graph, "Motivation after one video"),
        (pigeon, "Your new manager has feedback"), (phone, "The exam has seen your message")]


@lru_cache(None)
def drawing(draw):
    pen = Pen()
    draw(pen)
    return pen.img


@lru_cache(None)
def impact(size):
    for name in ("impact.ttf", "Impact.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def wrap(text, font, width):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.getlength(longer) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return "\n".join(lines)


def card(content, bg, h, s):
    """content: (drawing, caption) or a PIL image; s: display scale."""
    w, pad = int(CARD_W * s), int(15 * s)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    if isinstance(content, tuple):
        font = impact(int(20 * s))
        text = wrap(content[1], font, w - 2 * pad)
        box = d.multiline_textbbox((0, 0), text, font=font, align="center")
        top = h - pad - box[3]
        d.multiline_text((w / 2, top), text, font=font, fill=INK, align="center", anchor="ma")
        art = ImageOps.contain(drawing(content[0]), (w - 2 * pad, max(20, top - pad - int(8 * s))),
                               Image.Resampling.LANCZOS)
        img.paste(art, ((w - art.width) // 2, pad), art)
    else:
        img.paste(ImageOps.fit(content, (w - 2 * pad, h - 2 * pad)), (pad, pad))
    d.rectangle((0, 0, w - 1, h - 1), outline=INK, width=max(2, int(3 * s)))
    return img


def lane(index, name, own, h, s):
    """One strip of cards as (image, mask of the cards). It repeats seamlessly."""
    m = captions(name)
    items = m[index * 4:] + m[:index * 4]
    for k, picture in enumerate(own):
        items.insert((k * 2 + index) % (len(items) + 1), picture)
    step = int((CARD_W + GAP) * s)
    img = Image.new("RGB", (step * len(items), h))
    mask = Image.new("L", img.size)
    for i, item in enumerate(items):
        bg = BLUE if (i + 1) % 4 == 0 else YELLOW if (i + 1) % 3 == 0 else "#fff"
        c = card(item, bg, h, s)
        x = i * step + (step - c.width) // 2
        img.paste(c, (x, 0))
        mask.paste(255, (x, 0, x + c.width, h))
    return img, mask


def news(name):
    return (f'Local student {name} found staring at nothing. Experts blame "just one video". '
            f"Pigeon promoted to team lead. Family asks when {name} will get a real job. "
            "Exam remains on schedule.")


SHOUT = {
    1: ["The exam will not pass itself.", "Hello? Textbook speaking.", "That wall is not on the syllabus."],
    2: ["Your CV is getting shorter.", "A pigeon just applied for your job.", "Rent is due in 30 years. Forever."],
    3: ["UNEMPLOYED. LOOK BACK NOW.", "CAREER OVER. EYES ON THE PAGE."]}
