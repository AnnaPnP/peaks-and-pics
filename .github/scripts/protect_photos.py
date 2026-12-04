import os, sys, urllib.request
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
MARK = "Peaks & Pics"
ARTIST = "Anna - Peaks & Pics"
COPY = "Copyright Peaks & Pics. All rights reserved."
FONT = "/tmp/jost.ttf"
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
changed = thumbs = 0
os.makedirs("images/thumbs", exist_ok=True)
for name in sorted(os.listdir("images")):
    path = os.path.join("images", name)
    if not os.path.isfile(path) or not name.lower().endswith((".jpg", ".jpeg")):
        continue
    try:
        im = Image.open(path)
        cr = str(im.getexif().get(0x8298, ""))
        fresh = False
        if MARK not in cr:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1800, 1800), Image.LANCZOS)
            im = watermark(im)
            im.save(path, "JPEG", quality=80, optimize=True, progressive=True, exif=exif())
            changed += 1
            fresh = True
            print("protected", name)
            im = Image.open(path)
        tp = os.path.join("images/thumbs", name)
        if fresh or not os.path.exists(tp):
            t = ImageOps.exif_transpose(im).convert("RGB")
            t.thumbnail((1000, 1000), Image.LANCZOS)
            t.save(tp, "JPEG", quality=78, optimize=True, progressive=True, exif=exif())
            thumbs += 1
    except Exception as e:
        print("skipped", name, e)
print(changed, "photos protected,", thumbs, "previews made")
