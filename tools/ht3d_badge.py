"""Short fancy title at the top of a 3D film (owner 2026-12-14: 'the small 3-4 word title on top is missing; make it fancy').
A rounded pill with a soft shadow, white Fredoka One letters and the last word in warm yellow, with a small gear mark.
Usage: python tools/ht3d_badge.py "Elevator Safety Brake" out.png [width]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = str(Path(__file__).with_name('fonts') / 'FredokaOne-Regular.ttf')


def badge(text, out, W=720):
    # 2026-12-27 (owner, by voice, 11:42 AM CT): "it seems like it's big for me at every video ... sometimes it covers the
    # details ... the place where it is fine, you just need to make it half ... its font size." Letters 54 -> 27 on a 720 wide
    # film (the size follows the film's width), same place at the top. The old size is parked: HT3D_BADGE_SIZE=54.
    import os
    words = text.split(); size = max(12, int(round(float(os.environ.get('HT3D_BADGE_SIZE') or 27) * W / 720.)))
    f = ImageFont.truetype(FONT, size)
    while f.getlength(text) > W - 200 and size > 15:
        size -= 1; f = ImageFont.truetype(FONT, size)
    tw = f.getlength(text); gear = int(size * .9); pad_x, h = max(14, int(size * .56)), int(size * 1.65)
    w = int(tw + gear + 14 + 2 * pad_x)
    img = Image.new('RGBA', (W, h + 40), (0, 0, 0, 0)); x0 = (W - w) // 2; y0 = 14
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x0 + w, y0 + 6 + h), h // 2, fill=(0, 0, 0, 120))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), h // 2, fill=(22, 28, 48, 225), outline=(255, 196, 61, 255), width=max(2, size // 18))
    gx, gy, r = x0 + pad_x + gear // 2, y0 + h // 2, gear // 2   # small gear mark
    for k in range(8):
        import math
        a = k * math.pi / 4; d.ellipse((gx + r * .78 * math.cos(a) - r * .22, gy + r * .78 * math.sin(a) - r * .22, gx + r * .78 * math.cos(a) + r * .22, gy + r * .78 * math.sin(a) + r * .22), fill=(255, 196, 61))
    d.ellipse((gx - r * .7, gy - r * .7, gx + r * .7, gy + r * .7), fill=(255, 196, 61)); d.ellipse((gx - r * .28, gy - r * .28, gx + r * .28, gy + r * .28), fill=(22, 28, 48))
    x = x0 + pad_x + gear + 14; ty = y0 + (h - size) // 2 - int(size * .08)
    head = ' '.join(words[:-1]) + (' ' if len(words) > 1 else '')
    d.text((x, ty), head, font=f, fill=(255, 255, 255)); d.text((x + f.getlength(head), ty), words[-1], font=f, fill=(255, 205, 80))
    img.save(out); return out


if __name__ == '__main__':
    badge(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 720)
