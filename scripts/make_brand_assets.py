"""Build KorouX brand assets from the supplied logo (assets/brand/korouX-logo-source.png).

Outputs (assets/brand/): logo-black.png and logo-white.png (transparent, trimmed wordmarks),
emblem-black.png / emblem-white.png (the sun-and-mountain mark from the "O", circular cut-out),
plus app icons for web and mobile.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "brand" / "korouX-logo-source.png"
OUT = ROOT / "assets" / "brand"
INK = (18, 19, 25)


def alpha_from_ink(gray: np.ndarray) -> np.ndarray:
    """Dark pixels -> opaque, light -> transparent, with smooth anti-aliased edges."""
    return np.clip((235 - gray.astype(float)) / (235 - 60) * 255, 0, 255).astype(np.uint8)


def colored(alpha: np.ndarray, rgb) -> Image.Image:
    h, w = alpha.shape
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = rgb
    arr[..., 3] = alpha
    return Image.fromarray(arr, "RGBA")


def main():
    g = np.asarray(Image.open(SRC).convert("L"))
    a = alpha_from_ink(g)
    ys, xs = np.where(a > 20)
    pad = 12
    box = (xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad)
    word = a[box[1]:box[3], box[0]:box[2]]
    colored(word, INK).save(OUT / "logo-black.png")
    colored(word, (255, 255, 255)).save(OUT / "logo-white.png")

    # emblem: circular cut-out of the "O" (sun + mountain)
    cx, cy, r = 663, 392, 170
    em = a[cy - r:cy + r, cx - r:cx + r].copy()
    yy, xx = np.mgrid[-r:r, -r:r]
    em[(xx ** 2 + yy ** 2) > (r - 2) ** 2] = 0
    colored(em, INK).save(OUT / "emblem-black.png")
    white = colored(em, (255, 255, 255))
    white.save(OUT / "emblem-white.png")

    def icon(size: int, bg=INK, scale=0.78, rounded=0) -> Image.Image:
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        tile = Image.new("RGBA", (size, size), bg + (255,))
        if rounded:
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), rounded, fill=255)
            canvas.paste(tile, (0, 0), mask)
        else:
            canvas = tile
        s = int(size * scale)
        canvas.alpha_composite(white.resize((s, s), Image.LANCZOS), ((size - s) // 2, (size - s) // 2))
        return canvas

    icon(1024).save(OUT / "icon-1024.png")
    icon(512, rounded=110).save(OUT / "icon-512-rounded.png")
    icon(192, rounded=44).save(OUT / "icon-192.png")
    icon(48, rounded=10).save(OUT / "favicon-48.png")
    fg = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))                     # Android adaptive foreground
    fg.alpha_composite(white.resize((560, 560), Image.LANCZOS), (232, 232))
    fg.save(OUT / "adaptive-foreground.png")
    note = Image.new("RGBA", (96, 96), (0, 0, 0, 0))                        # Android status-bar icon (white)
    note.alpha_composite(white.resize((84, 84), Image.LANCZOS), (6, 6))
    note.save(OUT / "notification-icon.png")
    splash = Image.new("RGBA", (1200, 400), (0, 0, 0, 0))
    lw = colored(word, INK)
    lw.thumbnail((1100, 360), Image.LANCZOS)
    splash.alpha_composite(lw, ((1200 - lw.width) // 2, (400 - lw.height) // 2))
    splash.save(OUT / "splash-logo.png")
    print("brand assets written to", OUT)


if __name__ == "__main__":
    main()
