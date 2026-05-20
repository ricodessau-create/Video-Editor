"""
Generates assets/icon.ico at build time.
Requires: pillow  (pip install pillow)
Run once locally or let GitHub Actions do it.
"""
import os
from PIL import Image, ImageDraw, ImageFont

SIZES = [16, 32, 48, 64, 128, 256]
OUT   = os.path.join(os.path.dirname(__file__), "..", "assets", "icon.ico")


def make_frame(size: int) -> Image.Image:
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background circle — dark blue-grey
    pad = max(1, size // 16)
    draw.ellipse([pad, pad, size - pad, size - pad],
                 fill=(30, 40, 60, 255))

    # "VC" text — scale font to frame size
    text      = "VC"
    font_size = max(6, int(size * 0.42))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    # Centre the text
    bbox = draw.textbbox((0, 0), text, font=font)
    tw   = bbox[2] - bbox[0]
    th   = bbox[3] - bbox[1]
    x    = (size - tw) // 2 - bbox[0]
    y    = (size - th) // 2 - bbox[1]
    draw.text((x, y), text, fill=(42, 130, 218, 255), font=font)

    # Thin accent ring
    ring_w = max(1, size // 32)
    draw.ellipse([pad, pad, size - pad, size - pad],
                 outline=(42, 130, 218, 180), width=ring_w)
    return img


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    frames = [make_frame(s) for s in SIZES]
    frames[0].save(
        OUT,
        format="ICO",
        sizes=[(s, s) for s in SIZES],
        append_images=frames[1:],
    )
    print(f"Icon written -> {OUT}")


if __name__ == "__main__":
    main()
