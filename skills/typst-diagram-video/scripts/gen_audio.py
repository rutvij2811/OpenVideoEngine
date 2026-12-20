#!/usr/bin/env python3
"""Generate a deterministic 10.0s 48 kHz stereo PCM beat track for canary verification."""

import math
import struct
import sys
import wave
from pathlib import Path

SR = 48000
DUR = 10.0
BEATS = [0.0, 2.0, 4.5, 7.5]


def generate(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = int(SR * DUR)
    frames = bytearray()
    for i in range(n):
        t = i / SR
        s = 0.0
        for bi, bt in enumerate(BEATS):
            dt = t - bt
            if 0.0 <= dt < 0.45:
                freq = 160.0 + bi * 55.0
                env = math.exp(-dt * 9.5)
                s += 0.36 * env * math.sin(2.0 * math.pi * freq * dt)
                s += 0.14 * env * math.sin(2.0 * math.pi * (freq * 2.0) * dt)
        # Subtle harmonic pad bed
        pad = 0.06 * math.sin(2.0 * math.pi * 110.0 * t) + 0.04 * math.sin(2.0 * math.pi * 165.0 * t)
        fade = min(1.0, t / 0.15) * min(1.0, (DUR - t) / 0.4)
        val = max(-0.98, min(0.98, (s + pad) * fade))
        pcm = int(val * 32767.0)
        frames += struct.pack("<hh", pcm, pcm)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(frames)


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("audio.wav")
    generate(dest)
    print(f"Generated {dest} ({DUR:.1f}s, {SR} Hz, 2ch PCM)")
