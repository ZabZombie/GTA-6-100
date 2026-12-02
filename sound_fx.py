"""
Lightweight offline synthesized WAV audio notifications (Windows winsound).
No external audio files or dependencies required — safe in PyInstaller --onefile.
"""

from __future__ import annotations

import io
import math
import struct
import wave

try:
    import winsound
except Exception:
    winsound = None  # type: ignore[assignment]


def _synth_tones(notes: list[tuple[float, float, float]], sample_rate: int = 22050) -> bytes:
    """Synthesize a clean soft sine-envelope WAV buffer from (freq_hz, duration_sec, volume)."""
    frames = bytearray()
    for freq, dur, vol in notes:
        n_samples = int(sample_rate * dur)
        attack = max(1, int(sample_rate * 0.012))
        release = max(1, int(sample_rate * 0.045))
        for i in range(n_samples):
            env = 1.0
            if i < attack:
                env = i / attack
            elif i > n_samples - release:
                env = max(0.0, (n_samples - i) / release)
            # Soft warm harmonic blend
            t = i / sample_rate
            sample = (
                0.78 * math.sin(2.0 * math.pi * freq * t)
                + 0.22 * math.sin(4.0 * math.pi * freq * t)
            ) * vol * env
            val = int(max(-32767, min(32767, sample * 32767)))
            frames.extend(struct.pack("<h", val))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


class SoundFX:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._wavs = {
            "check": _synth_tones([(660.0, 0.075, 0.20), (880.0, 0.095, 0.22)]),
            "uncheck": _synth_tones([(520.0, 0.07, 0.14)]),
            "missable": _synth_tones([(587.3, 0.085, 0.24), (880.0, 0.095, 0.26), (1174.7, 0.14, 0.28)]),
            "cutoff_clear": _synth_tones([
                (523.25, 0.09, 0.26),
                (659.25, 0.09, 0.26),
                (783.99, 0.10, 0.28),
                (1046.50, 0.22, 0.30),
            ]),
            "save": _synth_tones([(740.0, 0.06, 0.16), (987.8, 0.09, 0.18)]),
        }

    def play(self, cue: str) -> None:
        if not self.enabled or winsound is None:
            return
        data = self._wavs.get(cue)
        if not data:
            return
        try:
            winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_ASYNC)
        except Exception:
            pass
