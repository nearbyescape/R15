"""Synthesise KorouX's two signature notification sounds (original, generated from code).

assets/sounds/koroux_order.wav   new orders and fills: a rising three-note "sunrise" motif (D5 -> A5 -> D6),
                                 warm bell tones, a soft low thump for presence, shimmer and a short reverb tail.
assets/sounds/koroux_update.wav  stop moves and closes: a calm two-note marimba-style descent (A5 -> E5),
                                 shorter and quieter, so routine updates never sound like a new trade.

44.1 kHz, 16-bit mono PCM; both well under Android/iOS notification length limits.
File names are lowercase with underscores, as Android requires for res/raw resources.
"""
import wave
from pathlib import Path

import shutil

import numpy as np

SR = 44_100
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "sounds"
# copies used by the web dashboard, the app's in-app player and the Android notification channels (res/raw)
COPIES = [ROOT / "web/public/sounds", ROOT / "mobile/assets/sounds", ROOT / "mobile/modules/koroux-live/android/src/main/res/raw"]
rng = np.random.default_rng(15)


def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def bell(freq, dur, bright=1.0):
    """Warm bell: a few inharmonic partials with individual decays and a slow chorus."""
    t = t_axis(dur)
    partials = [(1.0, 1.0, 1.0), (2.0, 0.35 * bright, 1.7), (2.92, 0.16 * bright, 2.4), (4.07, 0.07 * bright, 3.4)]
    out = np.zeros_like(t)
    for ratio, gain, decay in partials:
        for cents in (-3.0, 3.0):                                        # gentle chorus
            f = freq * ratio * 2 ** (cents / 1200)
            out += 0.5 * gain * np.sin(2 * np.pi * f * t) * np.exp(-t * decay * 3.2 / dur)
    attack = np.minimum(t / 0.006, 1.0)
    return out * attack


def marimba(freq, dur):
    t = t_axis(dur)
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t * 7.5) + 0.28 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t * 22)
    click = 0.15 * rng.standard_normal(len(t)) * np.exp(-t * 400)        # soft mallet
    return (tone + click) * np.minimum(t / 0.003, 1.0)


def thump(dur=0.18):
    t = t_axis(dur)
    f = 140 * np.exp(-t * 9) + 60                                        # pitch-dropping sine
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26)


def reverb(x, seconds=0.7, mix=0.2):
    n = int(SR * seconds)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 6, n))
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = np.pad(np.convolve(x, ir), (0, 1))[: len(x) + n]
    dry = np.concatenate([x, np.zeros(n)])
    return (1 - mix) * dry + mix * wet


def place(track, sig, at):
    a = int(SR * at)
    track[a:a + len(sig)] += sig[: len(track) - a]


def finish(x, peak_db, fade=0.08):
    x = x / np.max(np.abs(x)) * 10 ** (peak_db / 20)
    n = int(SR * fade)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def write(name, x):
    OUT.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    for d in COPIES:
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUT / name, d / name)
    print(f"{name}: {len(x) / SR:.2f}s")


def order():
    track = np.zeros(int(SR * 1.15))
    place(track, 0.55 * thump(), 0.0)
    for (f, at, dur, g) in [(587.33, 0.00, 0.55, 0.70), (880.00, 0.11, 0.60, 0.78), (1174.66, 0.22, 0.95, 0.95)]:
        place(track, g * bell(f, dur), at)
    place(track, 0.12 * bell(1760.0, 0.8, bright=0.4), 0.30)             # shimmer: fifth above the top note
    return finish(reverb(track, 0.6, 0.22), -1.0)


def update():
    track = np.zeros(int(SR * 0.55))
    place(track, 0.9 * marimba(880.0, 0.45), 0.0)
    place(track, 0.75 * marimba(659.25, 0.45), 0.12)
    return finish(reverb(track, 0.35, 0.15), -6.0)


if __name__ == "__main__":
    write("koroux_order.wav", order())
    write("koroux_update.wav", update())
