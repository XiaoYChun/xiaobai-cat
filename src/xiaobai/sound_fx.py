"""Soft synthesized sound effects & varied multi-variant kitten voice groups."""

from __future__ import annotations

import math
import os
import random
import struct
import time
import wave
from pathlib import Path
from typing import Sequence

_SAMPLE_RATE = 22050
_SFX_DIR = Path(__file__).resolve().parents[2] / "assets" / "sfx"

# Multi-variant voice & SFX groups (every single interaction avoids repeating one clip!)
MEOW_SOFT: tuple[str, ...] = (
    "meow_soft_1",
    "meow_soft_2",
    "meow_soft_3",
    "meow_trill",
)
MEOW_PLAY: tuple[str, ...] = (
    "meow_play_1",
    "meow_play_2",
    "meow_play_3",
)
MEOW_ANNOYED: tuple[str, ...] = (
    "meow_annoyed_1",
    "meow_annoyed_2",
    "meow_annoyed_3",
)
MEOW_TOSS: tuple[str, ...] = (
    "meow_toss_1",
    "meow_toss_2",
    "meow_toss_3",
)
MEOW_BONK: tuple[str, ...] = (
    "meow_bonk_1",
    "meow_bonk_2",
    "meow_bonk_3",
)
MEOW_DIZZY: tuple[str, ...] = (
    "meow_dizzy_1",
    "meow_dizzy_2",
    "meow_dizzy_3",
)
PURR_VOICES: tuple[str, ...] = ("purr_1", "purr_2", "purr_3")
CHIME_SOUNDS: tuple[str, ...] = ("chime_1", "chime_2", "chime_3")
POP_SOUNDS: tuple[str, ...] = ("pop_1", "pop_2", "pop_3")
STRETCH_SOUNDS: tuple[str, ...] = ("stretch_1", "stretch_2")

_ALIAS_GROUPS: dict[str, tuple[str, ...]] = {
    "purr": PURR_VOICES,
    "chime": CHIME_SOUNDS,
    "pop": POP_SOUNDS,
    "stretch": STRETCH_SOUNDS,
}

ALL_GROUPS: dict[str, tuple[str, ...]] = {
    "MEOW_SOFT": MEOW_SOFT,
    "MEOW_PLAY": MEOW_PLAY,
    "MEOW_ANNOYED": MEOW_ANNOYED,
    "MEOW_TOSS": MEOW_TOSS,
    "MEOW_BONK": MEOW_BONK,
    "MEOW_DIZZY": MEOW_DIZZY,
    "PURR_VOICES": PURR_VOICES,
    "CHIME_SOUNDS": CHIME_SOUNDS,
    "POP_SOUNDS": POP_SOUNDS,
    "STRETCH_SOUNDS": STRETCH_SOUNDS,
}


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


def _interp_curve(points: Sequence[tuple[float, float]], u: float) -> float:
    """Smooth cosine-interpolated value along normalized timeline u in [0, 1]."""
    if u <= points[0][0]:
        return points[0][1]
    for i in range(1, len(points)):
        t0, v0 = points[i - 1]
        t1, v1 = points[i]
        if u <= t1:
            span = max(1e-6, t1 - t0)
            k = (u - t0) / span
            smooth = 0.5 - 0.5 * math.cos(math.pi * k)
            return v0 + (v1 - v0) * smooth
    return points[-1][1]


def _gen_meow(
    dur: float,
    f0_pts: Sequence[tuple[float, float]],
    f1_pts: Sequence[tuple[float, float]],
    f2_pts: Sequence[tuple[float, float]],
    *,
    amp: float = 0.36,
    attack: float = 0.045,
    release: float = 0.095,
    trill_hz: float = 0.0,
    trill_depth: float = 0.0,
    rasp_hz: float = 0.0,
    rasp_depth: float = 0.0,
    vibrato_hz: float = 5.5,
    vibrato_depth: float = 0.012,
    bright: float = 0.42,
) -> list[float]:
    """Synthesize a warm harmonic + two-formant kitten 'm-i-a-o-w' vocalization."""
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    phase = 0.0
    max_abs = 0.0

    for i in range(n):
        t = i / _SAMPLE_RATE
        u = t / max(1e-6, dur)

        f0 = _interp_curve(f0_pts, u)
        if vibrato_depth > 0.0:
            f0 *= 1.0 + vibrato_depth * math.sin(2.0 * math.pi * vibrato_hz * t) * min(1.0, u * 3.0)
        if trill_hz > 0.0 and trill_depth > 0.0:
            f0 *= 1.0 + (trill_depth * 0.14) * math.sin(2.0 * math.pi * trill_hz * t)

        phase += 2.0 * math.pi * f0 / _SAMPLE_RATE

        fmt1 = _interp_curve(f1_pts, u)
        fmt2 = _interp_curve(f2_pts, u)

        sig = 0.0
        for h in range(1, 7):
            hf = f0 * h
            if hf > _SAMPLE_RATE * 0.44:
                break
            g1 = math.exp(-((hf - fmt1) / 310.0) ** 2)
            g2 = math.exp(-((hf - fmt2) / 560.0) ** 2)
            weight = (0.30 if h == 1 else 0.0) + 0.85 * g1 + bright * g2
            weight *= 1.0 / (h ** 0.42)
            sig += weight * math.sin(phase * h)

        if t < attack:
            env = math.sin(0.5 * math.pi * (t / max(1e-4, attack)))
        elif t > dur - release:
            rem = max(0.0, (dur - t) / max(1e-4, release))
            env = rem ** 1.35
        else:
            env = 1.0

        if trill_hz > 0.0 and trill_depth > 0.0:
            env *= 1.0 - trill_depth + trill_depth * (0.5 + 0.5 * math.sin(2.0 * math.pi * trill_hz * t))
        if rasp_hz > 0.0 and rasp_depth > 0.0:
            env *= 1.0 - rasp_depth + rasp_depth * (0.5 + 0.5 * math.sin(2.0 * math.pi * rasp_hz * t))
            sig = math.tanh(sig * 1.15) * 0.92

        val = sig * env
        max_abs = max(max_abs, abs(val))
        out.append(val)

    norm = (amp / max_abs) if max_abs > 1e-5 else 0.0
    return [v * norm for v in out]


def _gen_bonk(
    dur: float,
    thump_start: float,
    thump_end: float,
    f0_pts: Sequence[tuple[float, float]],
    f1_pts: Sequence[tuple[float, float]],
    f2_pts: Sequence[tuple[float, float]],
    amp: float = 0.42,
) -> list[float]:
    """Soft rubbery wall-bonk thump + startled kitten 'nya!/oof!' chirp."""
    chirp = _gen_meow(
        dur, f0_pts, f1_pts, f2_pts,
        amp=amp * 0.85, attack=0.012, release=0.065,
        vibrato_hz=9.0, vibrato_depth=0.018, bright=0.52,
    )
    out: list[float] = []
    thump_dur = 0.075
    phase = 0.0
    max_abs = 0.0
    for i, cval in enumerate(chirp):
        t = i / _SAMPLE_RATE
        thump = 0.0
        if t < thump_dur:
            u = t / thump_dur
            freq = thump_start + (thump_end - thump_start) * u
            phase += 2.0 * math.pi * freq / _SAMPLE_RATE
            env = (1.0 - u) ** 1.7 * min(1.0, t / 0.004)
            thump = 0.55 * env * math.sin(phase)
        val = cval + thump
        max_abs = max(max_abs, abs(val))
        out.append(val)
    norm = (amp / max_abs) if max_abs > 1e-5 else 0.0
    return [v * norm for v in out]


def _gen_dizzy(
    dur: float,
    f0_pts: Sequence[tuple[float, float]],
    f1_pts: Sequence[tuple[float, float]],
    f2_pts: Sequence[tuple[float, float]],
    wobble_hz: float,
    wobble_depth: float,
    amp: float = 0.38,
) -> list[float]:
    """Expressive woozy wobbling kitten vocalization ('m-w-o-o-o-a~') for dizzy stars."""
    return _gen_meow(
        dur,
        f0_pts,
        f1_pts,
        f2_pts,
        amp=amp,
        attack=0.032,
        release=0.11,
        vibrato_hz=wobble_hz,
        vibrato_depth=wobble_depth,
        bright=0.38,
    )


def _gen_purr(dur: float = 0.72, base_hz: float = 112.0, mod_hz: float = 25.0) -> list[float]:
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    for i in range(n):
        t = i / _SAMPLE_RATE
        env = math.sin(math.pi * (t / dur)) ** 0.7
        mod = 0.55 + 0.45 * math.sin(2.0 * math.pi * mod_hz * t)
        tone = (
            0.65 * math.sin(2.0 * math.pi * base_hz * t)
            + 0.35 * math.sin(2.0 * math.pi * (base_hz * 1.5) * t)
        )
        out.append(0.32 * env * mod * tone)
    return out


def _gen_chime(f1: float = 1046.5, f2: float = 1318.5, dur: float = 0.46) -> list[float]:
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    for i in range(n):
        t = i / _SAMPLE_RATE
        env1 = math.exp(-t * 7.5) * min(1.0, t / 0.008)
        s1 = math.sin(2.0 * math.pi * f1 * t) * env1
        t2 = max(0.0, t - 0.11)
        env2 = (math.exp(-t2 * 7.0) * min(1.0, t2 / 0.008)) if t >= 0.11 else 0.0
        s2 = math.sin(2.0 * math.pi * f2 * t2) * env2
        out.append(0.28 * (s1 + s2))
    return out


def _gen_pop(f_start: float = 420.0, f_end: float = 710.0, dur: float = 0.14) -> list[float]:
    n = int(_SAMPLE_RATE * dur)
    out: list[float] = []
    phase = 0.0
    for i in range(n):
        t = i / _SAMPLE_RATE
        freq = f_start + (t / dur) * (f_end - f_start)
        phase += 2.0 * math.pi * freq / _SAMPLE_RATE
        env = math.sin(math.pi * (t / dur)) ** 0.65
        out.append(0.32 * env * math.sin(phase))
    return out


def _gen_stretch(notes_hz: Sequence[float] = (523.25, 659.25, 783.99), dur: float = 0.62) -> list[float]:
    n = int(_SAMPLE_RATE * dur)
    notes = [(idx * 0.14, freq) for idx, freq in enumerate(notes_hz)]
    out = [0.0] * n
    for start, freq in notes:
        si = int(start * _SAMPLE_RATE)
        for i in range(si, n):
            lt = (i - si) / _SAMPLE_RATE
            env = math.exp(-lt * 6.5) * min(1.0, lt / 0.01)
            out[i] += 0.22 * env * math.sin(2.0 * math.pi * freq * lt)
    return out


def _build_generators() -> dict[str, object]:
    return {
        # Cozy purr variants
        "purr_1": lambda: _gen_purr(0.72, 112.0, 25.0),
        "purr_2": lambda: _gen_purr(0.78, 102.0, 23.0),
        "purr_3": lambda: _gen_purr(0.68, 124.0, 28.0),
        # Pastel music-box chime variants
        "chime_1": lambda: _gen_chime(1046.5, 1318.5),  # C6-E6
        "chime_2": lambda: _gen_chime(1174.66, 1479.98),  # D6-F#6
        "chime_3": lambda: _gen_chime(1318.5, 1567.98),  # E6-G6
        # Soft bubble pop variants
        "pop_1": lambda: _gen_pop(400.0, 660.0, 0.14),
        "pop_2": lambda: _gen_pop(480.0, 760.0, 0.13),
        "pop_3": lambda: _gen_pop(350.0, 590.0, 0.15),
        # Ascending stretch/reminder variants
        "stretch_1": lambda: _gen_stretch((523.25, 659.25, 783.99)),  # C5-E5-G5
        "stretch_2": lambda: _gen_stretch((587.33, 739.99, 880.0)),  # D5-F#5-A5
        # Gentle, warm, relaxed meows (slow clicks / petting / meal complete)
        "meow_soft_1": lambda: _gen_meow(
            0.42,
            [(0.0, 540), (0.34, 710), (0.72, 610), (1.0, 490)],
            [(0.0, 560), (0.40, 1080), (1.0, 720)],
            [(0.0, 1750), (0.42, 2350), (1.0, 1520)],
            amp=0.35, attack=0.055, release=0.11, bright=0.38,
        ),
        "meow_soft_2": lambda: _gen_meow(
            0.46,
            [(0.0, 590), (0.30, 760), (0.68, 660), (1.0, 520)],
            [(0.0, 600), (0.38, 1140), (1.0, 760)],
            [(0.0, 1850), (0.40, 2450), (1.0, 1600)],
            amp=0.34, attack=0.060, release=0.13, bright=0.36,
        ),
        "meow_soft_3": lambda: _gen_meow(
            0.38,
            [(0.0, 480), (0.38, 620), (0.75, 530), (1.0, 440)],
            [(0.0, 500), (0.42, 950), (1.0, 660)],
            [(0.0, 1580), (0.45, 2050), (1.0, 1380)],
            amp=0.34, attack=0.055, release=0.11, bright=0.32,
        ),
        "meow_trill": lambda: _gen_meow(
            0.36,
            [(0.0, 430), (0.52, 610), (1.0, 680)],
            [(0.0, 460), (0.55, 920), (1.0, 1100)],
            [(0.0, 1500), (0.55, 2000), (1.0, 2280)],
            amp=0.34, attack=0.035, release=0.085, trill_hz=26.0, trill_depth=0.28, bright=0.34,
        ),
        # Playful, bright, curious meows (medium / double clicks / lift / feed)
        "meow_play_1": lambda: _gen_meow(
            0.27,
            [(0.0, 620), (0.42, 870), (1.0, 740)],
            [(0.0, 680), (0.45, 1280), (1.0, 960)],
            [(0.0, 2050), (0.45, 2680), (1.0, 2100)],
            amp=0.38, attack=0.028, release=0.075, bright=0.46,
        ),
        "meow_play_2": lambda: _gen_meow(
            0.24,
            [(0.0, 690), (0.38, 940), (1.0, 770)],
            [(0.0, 720), (0.40, 1360), (1.0, 980)],
            [(0.0, 2150), (0.42, 2780), (1.0, 2150)],
            amp=0.38, attack=0.022, release=0.068, bright=0.50,
        ),
        "meow_play_3": lambda: _gen_meow(
            0.29,
            [(0.0, 580), (0.35, 840), (0.72, 760), (1.0, 660)],
            [(0.0, 640), (0.40, 1220), (1.0, 880)],
            [(0.0, 1950), (0.42, 2550), (1.0, 1900)],
            amp=0.37, attack=0.030, release=0.080, vibrato_hz=6.8, vibrato_depth=0.018, bright=0.44,
        ),
        # Short, urgent, slightly grumpy meows (rapid clicks)
        "meow_annoyed_1": lambda: _gen_meow(
            0.18,
            [(0.0, 860), (0.28, 1080), (1.0, 640)],
            [(0.0, 880), (0.35, 1460), (1.0, 820)],
            [(0.0, 2350), (0.35, 2900), (1.0, 1750)],
            amp=0.42, attack=0.015, release=0.052, rasp_hz=36.0, rasp_depth=0.22, bright=0.58,
        ),
        "meow_annoyed_2": lambda: _gen_meow(
            0.16,
            [(0.0, 920), (0.25, 1140), (1.0, 690)],
            [(0.0, 940), (0.30, 1520), (1.0, 880)],
            [(0.0, 2400), (0.32, 3000), (1.0, 1850)],
            amp=0.42, attack=0.012, release=0.048, rasp_hz=38.0, rasp_depth=0.25, bright=0.62,
        ),
        "meow_annoyed_3": lambda: _gen_meow(
            0.20,
            [(0.0, 810), (0.30, 1020), (0.72, 740), (1.0, 550)],
            [(0.0, 840), (0.32, 1380), (1.0, 740)],
            [(0.0, 2250), (0.36, 2750), (1.0, 1620)],
            amp=0.41, attack=0.016, release=0.058, rasp_hz=34.0, rasp_depth=0.24, bright=0.56,
        ),
        # Surprised rising-swooping meows (tossing / throwing the cat)
        "meow_toss_1": lambda: _gen_meow(
            0.32,
            [(0.0, 660), (0.38, 1080), (0.78, 920), (1.0, 780)],
            [(0.0, 700), (0.40, 1460), (1.0, 960)],
            [(0.0, 2100), (0.42, 2900), (1.0, 2050)],
            amp=0.39, attack=0.022, release=0.085, vibrato_hz=7.5, vibrato_depth=0.022, bright=0.50,
        ),
        "meow_toss_2": lambda: _gen_meow(
            0.28,
            [(0.0, 740), (0.34, 1160), (0.75, 980), (1.0, 820)],
            [(0.0, 760), (0.36, 1540), (1.0, 1020)],
            [(0.0, 2200), (0.38, 3020), (1.0, 2150)],
            amp=0.39, attack=0.018, release=0.075, vibrato_hz=8.2, vibrato_depth=0.020, bright=0.52,
        ),
        "meow_toss_3": lambda: _gen_meow(
            0.34,
            [(0.0, 620), (0.36, 1000), (0.74, 860), (1.0, 720)],
            [(0.0, 650), (0.38, 1360), (1.0, 900)],
            [(0.0, 1980), (0.40, 2720), (1.0, 1950)],
            amp=0.38, attack=0.024, release=0.090, vibrato_hz=7.2, vibrato_depth=0.020, bright=0.48,
        ),
        # Soft rubbery bonk + startled kitten 'nya!/oof!' (hitting screen edge / hard landing)
        "meow_bonk_1": lambda: _gen_bonk(
            0.19, 155.0, 78.0,
            [(0.0, 790), (0.28, 960), (1.0, 560)],
            [(0.0, 780), (0.30, 1300), (1.0, 760)],
            [(0.0, 2150), (0.32, 2600), (1.0, 1650)],
        ),
        "meow_bonk_2": lambda: _gen_bonk(
            0.17, 175.0, 88.0,
            [(0.0, 860), (0.24, 1040), (1.0, 610)],
            [(0.0, 840), (0.28, 1380), (1.0, 800)],
            [(0.0, 2250), (0.30, 2720), (1.0, 1720)],
        ),
        "meow_bonk_3": lambda: _gen_bonk(
            0.21, 140.0, 70.0,
            [(0.0, 720), (0.30, 900), (1.0, 500)],
            [(0.0, 720), (0.32, 1200), (1.0, 700)],
            [(0.0, 2000), (0.34, 2450), (1.0, 1540)],
        ),
        # Woozy wobbling dizzy kitten meows (spun/shaken/circled into DIZZY)
        "meow_dizzy_1": lambda: _gen_dizzy(
            0.46,
            [(0.0, 680), (0.30, 590), (0.65, 500), (1.0, 410)],
            [(0.0, 860), (0.45, 720), (1.0, 560)],
            [(0.0, 1950), (0.50, 1650), (1.0, 1320)],
            wobble_hz=11.0, wobble_depth=0.095,
        ),
        "meow_dizzy_2": lambda: _gen_dizzy(
            0.52,
            [(0.0, 740), (0.32, 640), (0.68, 530), (1.0, 430)],
            [(0.0, 900), (0.48, 760), (1.0, 580)],
            [(0.0, 2050), (0.52, 1740), (1.0, 1380)],
            wobble_hz=12.5, wobble_depth=0.105,
        ),
        "meow_dizzy_3": lambda: _gen_dizzy(
            0.42,
            [(0.0, 620), (0.35, 560), (0.72, 460), (1.0, 380)],
            [(0.0, 800), (0.45, 680), (1.0, 520)],
            [(0.0, 1850), (0.50, 1580), (1.0, 1260)],
            wobble_hz=10.5, wobble_depth=0.090,
        ),
    }


def ensure_sfx_files(sfx_dir: Path | None = None) -> dict[str, Path]:
    target = sfx_dir or _SFX_DIR
    gens = _build_generators()
    paths: dict[str, Path] = {}
    for name, fn in gens.items():
        p = target / f"{name}.wav"
        if not p.exists():
            _write_wav(p, fn())  # type: ignore[operator]
        paths[name] = p
    return paths


class SoundBank:
    """Gentle low-volume QSoundEffect wrapper with varied non-repeating groups & debounce."""

    def __init__(self, enabled: bool = True, volume: float = 0.24) -> None:
        self.enabled = enabled
        self.volume = max(0.0, min(1.0, volume))
        self._effects: dict[str, object] = {}
        self._last_played: dict[str, float] = {}
        self._last_group_pick: dict[tuple[str, ...], str] = {}
        self._rng = random.Random()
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

    def play(self, name: str, cooldown: float = 0.28, volume_scale: float = 1.0) -> bool:
        """Play a sound or auto-rotate through its multi-variant group alias."""
        if not self.enabled:
            return False
        alias_group = _ALIAS_GROUPS.get(name)
        if alias_group is not None:
            return self.play_random(alias_group, cooldown=cooldown, volume_scale=volume_scale) is not None
        if not self._ready:
            return False
        eff = self._effects.get(name)
        if eff is None:
            return False
        now = time.perf_counter()
        if now - self._last_played.get(name, 0.0) < cooldown:
            return False
        self._last_played[name] = now
        try:
            eff.setVolume(max(0.0, min(1.0, self.volume * volume_scale)))  # type: ignore[attr-defined]
            eff.play()  # type: ignore[attr-defined]
            return True
        except Exception:
            return False

    def play_random(
        self,
        names: Sequence[str],
        cooldown: float = 0.14,
        volume_scale: float = 1.0,
    ) -> str | None:
        """Pick a non-repeating clip from names; returns chosen name (even in offscreen mode)."""
        if not names or not self.enabled:
            return None
        group_key = tuple(names)
        now = time.perf_counter()
        cooldown_key = f"group:{group_key[0]}"
        if now - self._last_played.get(cooldown_key, 0.0) < cooldown:
            return None

        last_pick = self._last_group_pick.get(group_key)
        candidates = [n for n in names if n != last_pick] if len(names) > 1 else list(names)
        choice = self._rng.choice(candidates)
        self._last_group_pick[group_key] = choice
        self._last_played[cooldown_key] = now

        if self._ready:
            eff = self._effects.get(choice)
            if eff is not None:
                try:
                    eff.setVolume(max(0.0, min(1.0, self.volume * volume_scale)))  # type: ignore[attr-defined]
                    eff.play()  # type: ignore[attr-defined]
                except Exception:
                    pass
        return choice
