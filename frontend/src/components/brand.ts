// The KorouX logo is the brand image itself: frontend/public/koroux-logo.(png|jpg|jpeg|webp), dark
// artwork on a light background. It is loaded once, trimmed to the artwork, and its background made
// transparent, so it can be shown black on the light theme and white (inverted) on the dark one.
const FILES = ["/koroux-logo.png", "/koroux-logo.jpg", "/koroux-logo.jpeg", "/koroux-logo.webp"];

function load(src: string): Promise<HTMLImageElement> {
  return new Promise((ok, fail) => {
    const img = new Image();
    img.onload = () => (img.naturalWidth > 0 ? ok(img) : fail(new Error("empty")));
    img.onerror = () => fail(new Error("missing"));
    img.src = src;
  });
}

/** Trim to the dark artwork and turn the light background transparent (anti-aliased edges kept). */
function prepare(img: HTMLImageElement): string {
  const w = img.naturalWidth, h = img.naturalHeight;
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d", { willReadFrequently: true })!;
  g.drawImage(img, 0, 0);
  const px = g.getImageData(0, 0, w, h), d = px.data;
  let x0 = w, y0 = h, x1 = -1, y1 = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const lum = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
      const ink = Math.max(0, Math.min(1, (235 - lum) / 175)) * (d[i + 3] / 255); // 0 = background, 1 = artwork
      d[i] = d[i + 1] = d[i + 2] = 0;
      d[i + 3] = Math.round(ink * 255);
      if (ink > 0.2) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    }
  }
  if (x1 < 0) throw new Error("no artwork");
  g.putImageData(px, 0, 0);
  const pad = Math.round((y1 - y0) * 0.04);
  x0 = Math.max(0, x0 - pad); y0 = Math.max(0, y0 - pad); x1 = Math.min(w - 1, x1 + pad); y1 = Math.min(h - 1, y1 + pad);
  const out = document.createElement("canvas");
  out.width = x1 - x0 + 1; out.height = y1 - y0 + 1;
  out.getContext("2d")!.drawImage(c, x0, y0, out.width, out.height, 0, 0, out.width, out.height);
  return out.toDataURL("image/png");
}

let cached: Promise<string | null> | null = null;
/** Data URL of the prepared logo, or null when no logo file is installed. */
export function logoImage(): Promise<string | null> {
  cached ??= (async () => {
    for (const f of FILES) {
      try { return prepare(await load(f)); } catch { /* try the next name */ }
    }
    return null;
  })();
  return cached;
}
