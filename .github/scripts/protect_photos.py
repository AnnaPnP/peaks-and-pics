import os, sys, io, subprocess, urllib.request
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
MARK = "Peaks & Pics"
ARTIST = "Anna - Peaks & Pics"
COPY = "Copyright Peaks & Pics. All rights reserved."
FONT = "/tmp/jost.ttf"
REBUILD = os.environ.get("REBUILD") == "1"
try:
    if not os.path.exists(FONT):
        urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/jost/Jost%5Bwght%5D.ttf", FONT)
except Exception as e:
    print("font download failed:", e)
def font(size):
    for p in (FONT, "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            f = ImageFont.truetype(p, size)
            try: f.set_variation_by_axes([300])
            except Exception: pass
            return f
        except Exception:
            continue
    return ImageFont.load_default()
def watermark(im):
    w, h = im.size
    fs = max(12, round(min(w, h) * 0.024))
    f = font(fs)
    text = "© " + MARK
    sp = round(fs * 0.12)
    widths = [f.getlength(ch) for ch in text]
    total = sum(widths) + sp * (len(text) - 1)
    x0 = w - fs - total
    y = h - fs
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for lay, col in ((shadow, (0, 0, 0, 90)), (layer, (255, 255, 255, 153))):
        d = ImageDraw.Draw(lay)
        x = x0
        for ch, cw in zip(text, widths):
            d.text((x, y), ch, font=f, fill=col, anchor="ls")
            x += cw + sp
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, fs * 0.18)))
    out = Image.alpha_composite(im.convert("RGBA"), shadow)
    out = Image.alpha_composite(out, layer)
    return out.convert("RGB")
def exif():
    e = Image.Exif()
    e[0x013B] = ARTIST
    e[0x8298] = COPY
    return e.tobytes()
def original(name):
    # the first version of this photo in the history, if it has no watermark yet
    try:
        shas = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", "images/" + name], capture_output=True, text=True).stdout.split()
        if not shas:
            return None
        data = subprocess.run(["git", "show", shas[-1] + ":images/" + name], capture_output=True).stdout
        im = Image.open(io.BytesIO(data))
        if MARK in str(im.getexif().get(0x8298, "")):
            return None
        im.load()
        return im
    except Exception as e:
        print("no original for", name, e)
        return None
def save_thumb(src, tp):
    t = ImageOps.exif_transpose(src).convert("RGB")
    t.thumbnail((1000, 1000), Image.LANCZOS)
    t.save(tp, "JPEG", quality=78, optimize=True, progressive=True, exif=exif())
changed = thumbs = 0
os.makedirs("images/thumbs", exist_ok=True)
for name in sorted(os.listdir("images")):
    path = os.path.join("images", name)
    if not os.path.isfile(path) or not name.lower().endswith((".jpg", ".jpeg")):
        continue
    try:
        im = Image.open(path)
        cr = str(im.getexif().get(0x8298, ""))
        tp = os.path.join("images/thumbs", name)
        if MARK not in cr:
            raw = ImageOps.exif_transpose(im).convert("RGB")
            raw.thumbnail((1800, 1800), Image.LANCZOS)
            watermark(raw).save(path, "JPEG", quality=80, optimize=True, progressive=True, exif=exif())
            changed += 1
            print("protected", name)
            save_thumb(raw, tp)
            thumbs += 1
        elif REBUILD or not os.path.exists(tp):
            src = original(name)
            if src is not None:
                save_thumb(src, tp)
                thumbs += 1
            elif not os.path.exists(tp):
                save_thumb(im, tp)
                thumbs += 1
    except Exception as e:
        print("skipped", name, e)
print(changed, "photos protected,", thumbs, "previews made")
