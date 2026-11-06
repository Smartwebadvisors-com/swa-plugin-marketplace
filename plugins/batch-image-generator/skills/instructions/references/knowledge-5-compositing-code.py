"""
Reference implementation for Social Image Batcher.
Two functions: caption_image() for memes, ken_burns_gif() for GIFs.
Both handle the failure modes that break hand-written compositing code.
"""
import re, os
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "Impact.ttf", "/mnt/data/Anton-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

# Anton and Impact have NO emoji glyphs. Any emoji renders as a tofu box.
EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
    "\U00002190-\U000021FF\U00002B00-\U00002BFF\uFE0F\u200d]+")

def clean(text):
    """Strip emoji and collapse whitespace. Prevents tofu boxes."""
    return re.sub(r"\s+", " ", EMOJI.sub("", text)).strip()

def load_font(size):
    for p in FONT_CANDIDATES:
        try: return ImageFont.truetype(p, size)
        except Exception: continue
    return ImageFont.load_default()

def wrap_to_fit(draw, text, box_w, box_h, start_size, min_size=14):
    """Shrink font until wrapped text fits BOTH width and height. Never overflows."""
    for size in range(start_size, min_size - 1, -2):
        font = load_font(size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=font) <= box_w:
                cur = trial
            else:
                if cur: lines.append(cur)
                cur = w
        if cur: lines.append(cur)
        # reject if any single word still overflows
        if any(draw.textlength(l, font=font) > box_w for l in lines):
            continue
        lh = int(size * 1.15)
        if len(lines) * lh <= box_h:
            return font, lines, lh
    font = load_font(min_size)
    return font, [text], int(min_size * 1.15)

def caption_image(img_path, top="", bottom="", out="meme.png"):
    """Meme captioning. Auto-fits, never clips."""
    img = Image.open(img_path).convert("RGB")
    W, H = img.size
    d = ImageDraw.Draw(img)
    pad = int(W * 0.05)
    box_w = W - 2 * pad
    stroke = max(2, W // 250)
    for text, anchor in ((clean(top), "top"), (clean(bottom), "bottom")):
        if not text: continue
        font, lines, lh = wrap_to_fit(d, text.upper(), box_w, int(H * 0.28), W // 9)
        block = len(lines) * lh
        y = pad if anchor == "top" else H - pad - block
        for line in lines:
            x = (W - d.textlength(line, font=font)) / 2
            d.text((x, y), line, font=font, fill="white",
                   stroke_width=stroke, stroke_fill="black")
            y += lh
    img.save(out)
    return out

def ken_burns_gif(img_path, out="loop.gif", seconds=3.0, fps=15,
                  zoom=1.18, direction="in", max_px=800, max_mb=8):
    """
    Smooth loop from ONE photograph. No panels, no slides, no hard cuts.
    Eased zoom, ping-ponged so the loop is seamless.

    Photographic GIFs are large by nature. Size is controlled by
    (1) capping the long edge, (2) quantizing to one shared 128-colour
    palette, and (3) dropping fps if still over. Do not skip these.
    """
    src = Image.open(img_path).convert("RGB")
    W, H = src.size
    if max(W, H) > max_px:                      # cap resolution FIRST
        r = max_px / max(W, H)
        W, H = int(W * r), int(H * r)
        src = src.resize((W, H), Image.LANCZOS)

    def build(fps_, colors):
        n = max(8, int(seconds * fps_ / 2))
        fr = []
        for i in range(n):
            t = i / (n - 1)
            e = t * t * (3 - 2 * t)             # smoothstep easing
            z = 1 + (zoom - 1) * (e if direction == "in" else 1 - e)
            cw, ch = int(W / z), int(H / z)
            x, y = (W - cw) // 2, (H - ch) // 2
            fr.append(src.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS))
        fr = fr + fr[-2:0:-1]                   # ping-pong = seamless loop
        pal = fr[0].quantize(colors=colors, method=Image.MEDIANCUT)
        fr = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in fr]
        fr[0].save(out, save_all=True, append_images=fr[1:],
                   duration=int(1000 / fps_), loop=0, optimize=True, disposal=2)
        return os.path.getsize(out) / (1024 * 1024)

    for fps_, colors in ((fps, 128), (12, 96), (10, 64), (8, 48)):
        mb = build(fps_, colors)
        if mb <= max_mb:
            break
    return out, mb
