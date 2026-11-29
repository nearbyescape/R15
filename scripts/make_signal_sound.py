"""Synthesise TrendPilot's signature notification sound (assets/sounds/signal.wav).

A rising three-note bell motif (G5 -> D6 -> G6) with inharmonic bell partials, a soft shimmer and a
fast attack, about 1.2 s long: short enough for iOS/Android notification limits, distinctive enough to
recognise without looking. 44.1 kHz, 16-bit mono PCM.
"""
import wave
from pathlib import Path

import numpy as np

SR = 44_100
NOTES = [(783.99, 0.00, 0.55), (1174.66, 0.13, 0.60), (1567.98, 0.26, 0.95)]   # (Hz, start s, ring s)
PARTIALS = [(1.0, 1.0, 1.0), (2.0, 0.42, 1.6), (2.76, 0.22, 2.3), (5.40, 0.08, 3.5)]  # ratio, gain, decay x


def bell(freq: float, dur: float) -> np.ndarray:
    t = np.arange(int(SR * dur)) / SR
    sig = sum(g * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * d * 4.2 / dur) for r, g, d in PARTIALS)
    attack = np.minimum(t / 0.004, 1.0)
    shimmer = 1 + 0.04 * np.sin(2 * np.pi * 6.0 * t)
    return sig * attack * shimmer


def main(out: Path = Path(__file__).resolve().parent.parent / "assets" / "sounds" / "signal.wav") -> Path:
    total = max(s + d for _, s, d in NOTES) + 0.05
    mix = np.zeros(int(SR * total))
    for i, (f, start, dur) in enumerate(NOTES):
        b = bell(f, dur) * (0.75 + 0.12 * i)
        a = int(SR * start)
        mix[a:a + len(b)] += b
    mix /= np.max(np.abs(mix)) * 1.12                      # headroom
    fade = np.ones_like(mix)
    fade[-int(SR * 0.05):] = np.linspace(1, 0, int(SR * 0.05))
    pcm = (mix * fade * 32767).astype("<i2")
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out


if __name__ == "__main__":
    p = main()
    print(p, p.stat().st_size, "bytes")
