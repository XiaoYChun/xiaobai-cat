"""Soft synthesized sound effects (WAV + Qt QSoundEffect) with safe offscreen fallback."""

from __future__ import annotations

import math
import os
import struct
import time
import wave
from pathlib import Path

_SAMPLE_RATE = 22050
_SFX_DIR = Path(__file__).resolve().parents[2] / "assets" / "sfx"


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(_SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            val = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(val * 32767))
        wf.writeframes(bytes(frames))


def _gen_purr() -> list[float]:
    dur = 0.72
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    for i in range(n):
        t = i / _SAMPLE_RATE
        env = math.sin(math.pi * (t / dur)) ** 0.7
        mod = 0.55 + 0.45 * math.sin(2.0 * math.pi * 25.0 * t)
        tone = 0.65 * math.sin(2.0 * math.pi * 112.0 * t) + 0.35 * math.sin(2.0 * math.pi * 168.0 * t)
        out.append(0.32 * env * mod * tone)
    return out


def _gen_chime() -> list[float]:
    dur = 0.46
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    for i in range(n):
        t = i / _SAMPLE_RATE
        env1 = math.exp(-t * 7.5) * min(1.0, t / 0.008)
        s1 = math.sin(2.0 * math.pi * 1046.5 * t) * env1  # C6
        t2 = max(0.0, t - 0.11)
        env2 = (math.exp(-t2 * 7.0) * min(1.0, t2 / 0.008)) if t >= 0.11 else 0.0
        s2 = math.sin(2.0 * math.pi * 1318.5 * t2) * env2  # E6
        out.append(0.28 * (s1 + s2))
    return out


def _gen_pop() -> list[float]:
    dur = 0.14
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    phase = 0.0
    for i in range(n):
        t = i / _SAMPLE_RATE
        freq = 420.0 + (t / dur) * 290.0
        phase += 2.0 * math.pi * freq / _SAMPLE_RATE
        env = math.sin(math.pi * (t / dur)) ** 0.65
        out.append(0.32 * env * math.sin(phase))
    return out


def _gen_stretch() -> list[float]:
    dur = 0.62
    n = int(_SAMPLE_RATE * dur)
    notes = [(0.0, 523.25), (0.14, 659.25), (0.28, 783.99)]  # C5, E5, G5
    out = [0.0] * n
    for start, freq in notes:
        si = int(start * _SAMPLE_RATE)
        for i in range(si, n):
            lt = (i - si) / _SAMPLE_RATE
            env = math.exp(-lt * 6.5) * min(1.0, lt / 0.01)
            out[i] += 0.22 * env * math.sin(2.0 * math.pi * freq * lt)
    return out


def ensure_sfx_files(sfx_dir: Path | None = None) -> dict[str, Path]:
    target = sfx_dir or _SFX_DIR
    gens = {
        "purr": _gen_purr,
        "chime": _gen_chime,
        "pop": _gen_pop,
        "stretch": _gen_stretch,
    }
    paths: dict[str, Path] = {}
    for name, fn in gens.items():
        p = target / f"{name}.wav"
        if not p.exists():
            _write_wav(p, fn())
        paths[name] = p
    return paths


class SoundBank:
    """Gentle low-volume QSoundEffect wrapper with per-sound debounce and safe fallback."""

    def __init__(self, enabled: bool = True, volume: float = 0.22) -> None:
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self._effects: dict[str, object] = {}
        self._last_played: dict[str, float] = {}
        self._ready = False

        try:
            paths = ensure_sfx_files()
        except Exception:
            return

        # Skip audio hardware initialization when running headless tests
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            return

        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect

            for name, path in paths.items():
                eff = QSoundEffect()
                eff.setSource(QUrl.fromLocalFile(str(path)))
                eff.setVolume(self.volume)
                self._effects[name] = eff
            self._ready = True
        except Exception:
            self._effects.clear()
            self._ready = False

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
        for eff in self._effects.values():
            try:
                eff.setVolume(self.volume)  # type: ignore[attr-defined]
            except Exception:
                pass

    def play(self, name: str, cooldown: float = 0.28) -> bool:
        if not self.enabled or not self._ready:
            return False
        eff = self._effects.get(name)
        if eff is None:
            return False
        now = time.perf_counter()
        if now - self._last_played.get(name, 0.0) < cooldown:
            return False
        self._last_played[name] = now
        try:
            eff.play()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False
