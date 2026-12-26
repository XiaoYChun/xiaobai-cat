"""Read-only Win32 window surface & user activity sensor (zero keylogging, zero hooks)."""

from __future__ import annotations

import ctypes
import math
import os
import sys
import time
import uuid
from collections import deque
from dataclasses import dataclass, field

from PySide6.QtCore import QRect
from PySide6.QtGui import QCursor, QGuiApplication

# Printable & editing VK codes checked strictly for anonymous rising-edge pulses.
_PULSE_VKS: tuple[int, ...] = (
    tuple(range(0x30, 0x5B))  # 0-9, A-Z
    + (0x20, 0x0D, 0x08, 0x09)  # Space, Enter, Backspace, Tab
    + tuple(range(0xBA, 0xC1))  # ; = , - . / `
    + tuple(range(0xDB, 0xDF))  # [ \ ]
    + (0xDE,)  # '
)

_SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}
_BROWSER_HINTS = ("chrome", "edge", "firefox", "brave", "arc", "opera", "safari", "browser")
_EDITOR_HINTS = (
    "antigravity",
    "visual studio code",
    "vscode",
    "cursor",
    "pycharm",
    "intellij",
    "terminal",
    "powershell",
    "windows terminal",
    "cmd.exe",
)


@dataclass
class WindowInfo:
    hwnd: int
    rect: QRect  # Qt logical pixels
    title: str
    class_name: str
    process_hint: str  # "browser" | "editor" | "desktop" | "other"


@dataclass
class ActivitySnapshot:
    key_pulse: bool = False
    typing_intensity: float = 0.0  # 0.0..1.0
    typing_burst: bool = False
    mouse_speed: float = 0.0  # px/s
    mouse_whirl: float = 0.0  # 0.0..1.0
    mouse_gesture: str = "none"  # "none" | "circle" | "zigzag" | "vertical_bounce"
    idle_seconds: float = 0.0
    active_minutes: float = 0.0
    clipboard_pulse: bool = False
    clipboard_burst: bool = False
    audio_peak: float = 0.0
    music_playing: bool = False
    foreground: WindowInfo | None = None
    visible_windows: list[WindowInfo] = field(default_factory=list)


def _classify_window(title: str, class_name: str) -> str:
    if class_name in ("Progman", "WorkerW"):
        return "desktop"
    low_t = title.lower()
    low_c = class_name.lower()
    if any(k in low_t or k in low_c for k in _BROWSER_HINTS):
        return "browser"
    if any(k in low_t for k in _EDITOR_HINTS):
        return "editor"
    return "other"


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint32)]


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, text: str) -> "_GUID":
        u = uuid.UUID(text)
        return cls(
            u.time_low,
            u.time_mid,
            u.time_hi_version,
            (ctypes.c_ubyte * 8)(*u.bytes[8:]),
        )


class _WasapiPeakMeter:
    """Zero-dependency pure-ctypes WASAPI output peak reader (no recording)."""

    def __init__(self) -> None:
        self._meter = ctypes.c_void_p()
        self._get_peak_fn = None
        self._release_fn = None
        self._com_inited = False
        self._failed = False
        self._retry_at = 0.0

    def _acquire(self) -> bool:
        now = time.perf_counter()
        if self._meter.value:
            return True
        if self._failed and now < self._retry_at:
            return False
        if sys.platform != "win32":
            self._failed = True
            self._retry_at = now + 60.0
            return False

        enum_ptr = ctypes.c_void_p()
        dev_ptr = ctypes.c_void_p()
        meter_ptr = ctypes.c_void_p()
        try:
            ole32 = ctypes.windll.ole32
            hr_init = ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
            # S_OK (0) or S_FALSE (1) means we should CoUninitialize later;
            # RPC_E_CHANGED_MODE (0x80010106) means COM is already initialized on thread.
            if hr_init in (0, 1):
                self._com_inited = True

            clsid_enum = _GUID.from_str("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
            iid_enum = _GUID.from_str("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            iid_meter = _GUID.from_str("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")

            hr = ole32.CoCreateInstance(
                ctypes.byref(clsid_enum),
                None,
                23,
                ctypes.byref(iid_enum),
                ctypes.byref(enum_ptr),
            )
            if hr != 0 or not enum_ptr.value:
                raise OSError("CoCreateInstance failed")

            evt = ctypes.cast(
                ctypes.cast(enum_ptr, ctypes.POINTER(ctypes.c_void_p))[0],
                ctypes.POINTER(ctypes.c_void_p),
            )
            get_default = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.POINTER(ctypes.c_void_p),
            )(evt[4])
            hr = get_default(enum_ptr, 0, 1, ctypes.byref(dev_ptr))  # eRender, eMultimedia
            if hr != 0 or not dev_ptr.value:
                raise OSError("GetDefaultAudioEndpoint failed")

            dvt = ctypes.cast(
                ctypes.cast(dev_ptr, ctypes.POINTER(ctypes.c_void_p))[0],
                ctypes.POINTER(ctypes.c_void_p),
            )
            activate = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.c_void_p,
                ctypes.POINTER(_GUID),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            )(dvt[3])
            hr = activate(dev_ptr, ctypes.byref(iid_meter), 23, None, ctypes.byref(meter_ptr))
            if hr != 0 or not meter_ptr.value:
                raise OSError("Activate IAudioMeterInformation failed")

            mvt = ctypes.cast(
                ctypes.cast(meter_ptr, ctypes.POINTER(ctypes.c_void_p))[0],
                ctypes.POINTER(ctypes.c_void_p),
            )
            self._get_peak_fn = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float)
            )(mvt[3])
            self._release_fn = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(mvt[2])
            self._meter = meter_ptr
            meter_ptr = ctypes.c_void_p()
            self._failed = False
            return True
        except Exception:
            self._failed = True
            self._retry_at = now + 15.0
            return False
        finally:
            for ptr in (meter_ptr, dev_ptr, enum_ptr):
                if ptr.value:
                    try:
                        vt = ctypes.cast(
                            ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0],
                            ctypes.POINTER(ctypes.c_void_p),
                        )
                        rel = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])
                        rel(ptr)
                    except Exception:
                        pass

    def read_peak(self) -> float:
        if not self._acquire() or self._get_peak_fn is None:
            return 0.0
        try:
            peak = ctypes.c_float(0.0)
            hr = self._get_peak_fn(self._meter, ctypes.byref(peak))
            if hr != 0:
                self._release_meter()
                return 0.0
            return max(0.0, min(1.0, float(peak.value)))
        except Exception:
            self._release_meter()
            return 0.0

    def _release_meter(self) -> None:
        if self._meter.value and self._release_fn is not None:
            try:
                self._release_fn(self._meter)
            except Exception:
                pass
        self._meter = ctypes.c_void_p()
        self._get_peak_fn = None
        self._release_fn = None

    def close(self) -> None:
        self._release_meter()
        if self._com_inited:
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                pass
            self._com_inited = False


class DesktopSensor:
    """
    Lightweight, read-only Windows desktop sensor.

    - Never logs, stores, or inspects which key was pressed (only anonymous rising-edge pulses).
    - Never installs global hooks or injects into any process.
    - Converts DWM extended frame bounds from physical pixels to Qt logical pixels via DPR.
    """

    def __init__(self) -> None:
        self._is_win = sys.platform == "win32"
        self._own_pid = os.getpid()
        self._user32 = None
        self._dwmapi = None
        self._kernel32 = None

        if self._is_win:
            try:
                self._user32 = ctypes.windll.user32
                self._dwmapi = ctypes.windll.dwmapi
                self._kernel32 = ctypes.windll.kernel32
            except Exception:
                self._is_win = False

        # Anonymous key state tracking (boolean down/up only, never mapped to characters)
        self._prev_down: list[bool] = [False] * len(_PULSE_VKS)
        self._typing_intensity = 0.0
        self._recent_pulses = 0.0
        if self._is_win and self._user32 is not None:
            # Prime key states and flush stale 0x0001 pressed-since-last-call bits on startup
            try:
                get_state = self._user32.GetAsyncKeyState
                for idx, vk in enumerate(_PULSE_VKS):
                    self._prev_down[idx] = bool(get_state(vk) & 0x8000)
            except Exception:
                pass

        # Mouse whirl & trajectory gesture detection
        self._last_cursor: tuple[int, int] | None = None
        self._last_move_vec: tuple[float, float] = (0.0, 0.0)
        self._mouse_whirl = 0.0
        self._mouse_speed = 0.0
        self._cursor_trail: deque[tuple[float, int, int]] = deque(maxlen=160)
        self._gesture_cooldown = 0.0

        # Anonymous clipboard sequence counter (NEVER reads clipboard content!)
        self._last_clip_seq = 0
        self._clip_times: deque[float] = deque(maxlen=16)
        if self._is_win and self._user32 is not None:
            try:
                self._last_clip_seq = int(self._user32.GetClipboardSequenceNumber())
            except Exception:
                pass

        # Read-only WASAPI output audio peak meter (no recording)
        self._audio_meter = _WasapiPeakMeter()
        self._audio_timer = 0.0
        self._audio_peak = 0.0
        self._audio_active_for = 0.0
        self._audio_quiet_for = 0.0
        self._music_playing = False

        # Continuous active usage timer (for 45-min stretch/hydration break reminder)
        self._active_seconds = 0.0

        # Window cache refreshed every 0.25s
        self._win_timer = 0.0
        self._visible_windows: list[WindowInfo] = []
        self._foreground: WindowInfo | None = None

    def reset_active_timer(self) -> None:
        self._active_seconds = 0.0

    def close(self) -> None:
        self._audio_meter.close()

    def _detect_mouse_gesture(self, now: float) -> str:
        if self._gesture_cooldown > 0.0 or len(self._cursor_trail) < 24:
            return "none"

        # Collect recent 2.0s path
        samples = [(t, x, y) for (t, x, y) in self._cursor_trail if now - t <= 2.0]
        if len(samples) < 24:
            return "none"

        xs = [s[1] for s in samples]
        ys = [s[2] for s in samples]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)
        path_len = 0.0
        for i in range(1, len(samples)):
            path_len += math.hypot(samples[i][1] - samples[i - 1][1], samples[i][2] - samples[i - 1][2])

        # 1. Sustained circle gesture around centroid (~1.75 full continuous loops)
        if path_len >= 420.0 and bw >= 65 and bh >= 65:
            aspect = bw / max(1.0, float(bh))
            if 0.45 <= aspect <= 2.2:
                cx = sum(xs) / len(xs)
                cy = sum(ys) / len(ys)
                total_ang = 0.0
                pos_steps = 0
                neg_steps = 0
                for i in range(1, len(samples)):
                    a1 = math.atan2(samples[i - 1][2] - cy, samples[i - 1][1] - cx)
                    a2 = math.atan2(samples[i][2] - cy, samples[i][1] - cx)
                    da = a2 - a1
                    while da > math.pi:
                        da -= math.tau
                    while da < -math.pi:
                        da += math.tau
                    total_ang += da
                    if da > 0.04:
                        pos_steps += 1
                    elif da < -0.04:
                        neg_steps += 1
                dom = max(pos_steps, neg_steps)
                tot_s = max(1, pos_steps + neg_steps)
                if abs(total_ang) >= 11.0 and (dom / tot_s) >= 0.78:
                    self._gesture_cooldown = 4.0
                    self._cursor_trail.clear()
                    return "circle"

        # 2. Horizontal zig-zag & vertical bounce over recent 1.1s
        recent = [(t, x, y) for (t, x, y) in samples if now - t <= 1.1]
        if len(recent) >= 6:
            h_reversals = 0
            last_h_dir = 0
            acc_dx = 0.0
            acc_dy_for_h = 0.0

            v_reversals = 0
            last_v_dir = 0
            acc_dy = 0.0
            acc_dx_for_v = 0.0

            for i in range(1, len(recent)):
                dx = float(recent[i][1] - recent[i - 1][1])
                dy = float(recent[i][2] - recent[i - 1][2])
                acc_dx += dx
                acc_dy_for_h += abs(dy)
                if abs(acc_dx) >= 38.0:
                    if abs(acc_dx) > 1.65 * acc_dy_for_h:
                        cur_d = 1 if acc_dx > 0 else -1
                        if last_h_dir != 0 and cur_d != last_h_dir:
                            h_reversals += 1
                        last_h_dir = cur_d
                    acc_dx = 0.0
                    acc_dy_for_h = 0.0

                acc_dy += dy
                acc_dx_for_v += abs(dx)
                if abs(acc_dy) >= 32.0:
                    if abs(acc_dy) > 1.55 * acc_dx_for_v:
                        cur_d = 1 if acc_dy > 0 else -1
                        if last_v_dir != 0 and cur_d != last_v_dir:
                            v_reversals += 1
                        last_v_dir = cur_d
                    acc_dy = 0.0
                    acc_dx_for_v = 0.0

            if h_reversals >= 4:
                self._gesture_cooldown = 4.0
                self._cursor_trail.clear()
                return "zigzag"
            if v_reversals >= 4:
                self._gesture_cooldown = 4.0
                self._cursor_trail.clear()
                return "vertical_bounce"

        return "none"

    def _dpr(self) -> float:
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            dpr = screen.devicePixelRatio()
            if dpr > 0.1:
                return float(dpr)
        return 1.0

    def _read_idle_seconds(self) -> float:
        if not self._is_win or self._user32 is None or self._kernel32 is None:
            return 0.0
        try:
            lii = _LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(_LASTINPUTINFO)
            if not self._user32.GetLastInputInfo(ctypes.byref(lii)):
                return 0.0
            now_ms = int(self._kernel32.GetTickCount()) & 0xFFFFFFFF
            last_ms = int(lii.dwTime) & 0xFFFFFFFF
            elapsed_ms = (now_ms - last_ms) & 0xFFFFFFFF
            return elapsed_ms / 1000.0
        except Exception:
            return 0.0

    def _read_key_pulse(self) -> bool:
        if not self._is_win or self._user32 is None:
            return False
        pulsed = False
        try:
            get_state = self._user32.GetAsyncKeyState
            for idx, vk in enumerate(_PULSE_VKS):
                raw = int(get_state(vk))
                down = bool(raw & 0x8000)
                pressed_since = bool(raw & 0x0001)
                if (down and not self._prev_down[idx]) or pressed_since:
                    pulsed = True
                self._prev_down[idx] = down
        except Exception:
            return False
        return pulsed

    def _query_window_info(self, hwnd: int, dpr: float) -> WindowInfo | None:
        if not hwnd or self._user32 is None or self._dwmapi is None:
            return None
        if not self._user32.IsWindowVisible(hwnd) or self._user32.IsIconic(hwnd):
            return None

        pid = ctypes.c_ulong(0)
        self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == self._own_pid:
            return None

        # Skip cloaked (hidden UWP/virtual-desktop) windows
        cloaked = ctypes.c_int(0)
        hr_c = self._dwmapi.DwmGetWindowAttribute(
            hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)
        )
        if hr_c == 0 and cloaked.value != 0:
            return None

        cls_buf = ctypes.create_unicode_buffer(128)
        self._user32.GetClassNameW(hwnd, cls_buf, 128)
        cls_name = cls_buf.value
        if cls_name in _SKIP_CLASSES:
            return None

        title_buf = ctypes.create_unicode_buffer(256)
        self._user32.GetWindowTextW(hwnd, title_buf, 256)
        title = title_buf.value.strip()
        if not title:
            return None

        rect = _RECT()
        hr = self._dwmapi.DwmGetWindowAttribute(
            hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)
        )
        if hr != 0:
            if not self._user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None

        lx = round(rect.left / dpr)
        ly = round(rect.top / dpr)
        lw = round((rect.right - rect.left) / dpr)
        lh = round((rect.bottom - rect.top) / dpr)
        if lw < 140 or lh < 90:
            return None

        return WindowInfo(
            hwnd=int(hwnd),
            rect=QRect(lx, ly, lw, lh),
            title=title,
            class_name=cls_name,
            process_hint=_classify_window(title, cls_name),
        )

    def _refresh_windows(self) -> None:
        if not self._is_win or self._user32 is None:
            self._visible_windows = []
            self._foreground = None
            return
        try:
            dpr = self._dpr()
            fg_hwnd = int(self._user32.GetForegroundWindow())
            fg_info: WindowInfo | None = None
            if fg_hwnd:
                cls_buf = ctypes.create_unicode_buffer(128)
                self._user32.GetClassNameW(fg_hwnd, cls_buf, 128)
                if cls_buf.value in ("Progman", "WorkerW"):
                    fg_info = WindowInfo(
                        hwnd=fg_hwnd,
                        rect=QRect(),
                        title="",
                        class_name=cls_buf.value,
                        process_hint="desktop",
                    )
                else:
                    fg_info = self._query_window_info(fg_hwnd, dpr)

            collected: list[WindowInfo] = []
            enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

            def callback(hwnd, _lparam) -> bool:
                info = self._query_window_info(int(hwnd), dpr)
                if info is not None:
                    collected.append(info)
                return True

            self._user32.EnumWindows(enum_proc(callback), 0)
            self._visible_windows = collected
            self._foreground = fg_info
        except Exception:
            self._visible_windows = []
            self._foreground = None

    def get_window_by_hwnd(self, hwnd: int) -> WindowInfo | None:
        for w in self._visible_windows:
            if w.hwnd == hwnd:
                return w
        return None

    def poll(self, dt: float) -> ActivitySnapshot:
        """Poll anonymous typing pulses, mouse whirl speed, AFK time & visible windows."""
        dt = max(0.001, min(0.1, dt))

        # 1. Anonymous typing pulse
        key_pulse = self._read_key_pulse()
        if key_pulse:
            self._typing_intensity = min(1.0, self._typing_intensity + 0.34)
            self._recent_pulses = min(12.0, self._recent_pulses + 1.0)
        else:
            self._typing_intensity = max(0.0, self._typing_intensity - dt * 0.55)
            self._recent_pulses = max(0.0, self._recent_pulses - dt * 2.2)
        typing_burst = self._recent_pulses >= 3.0

        # 2. Mouse speed, whirl & trajectory gesture detector
        now = time.perf_counter()
        if self._gesture_cooldown > 0.0:
            self._gesture_cooldown = max(0.0, self._gesture_cooldown - dt)
        pos = QCursor.pos()
        cx, cy = pos.x(), pos.y()
        self._cursor_trail.append((now, cx, cy))
        if self._last_cursor is not None:
            dx = float(cx - self._last_cursor[0])
            dy = float(cy - self._last_cursor[1])
            dist = math.hypot(dx, dy)
            inst_speed = dist / dt
            self._mouse_speed = self._mouse_speed * 0.65 + inst_speed * 0.35

            if dist > 6.0:
                nx, ny = dx / dist, dy / dist
                px, py = self._last_move_vec
                if px != 0.0 or py != 0.0:
                    dot = max(-1.0, min(1.0, nx * px + ny * py))
                    # Large turn angle while moving quickly builds whirl energy
                    if inst_speed > 950.0 and dot < 0.20:
                        self._mouse_whirl = min(1.0, self._mouse_whirl + (1.0 - dot) * 0.08)
                self._last_move_vec = (nx, ny)
        self._last_cursor = (cx, cy)
        self._mouse_whirl = max(0.0, self._mouse_whirl - dt * 0.95)
        mouse_gesture = self._detect_mouse_gesture(now)

        # 3. Anonymous clipboard change counter (never reads content!)
        clipboard_pulse = False
        if self._is_win and self._user32 is not None:
            try:
                seq = int(self._user32.GetClipboardSequenceNumber())
                if seq != self._last_clip_seq:
                    self._last_clip_seq = seq
                    clipboard_pulse = True
                    self._clip_times.append(now)
            except Exception:
                pass
        while self._clip_times and (now - self._clip_times[0]) > 6.0:
            self._clip_times.popleft()
        clipboard_burst = clipboard_pulse and len(self._clip_times) >= 2

        # 4. Read-only WASAPI audio peak every 0.20s
        self._audio_timer -= dt
        if self._audio_timer <= 0.0:
            self._audio_timer = 0.20
            raw_peak = self._audio_meter.read_peak()
            self._audio_peak = self._audio_peak * 0.55 + raw_peak * 0.45
        if self._audio_peak > 0.025:
            self._audio_active_for += dt
            self._audio_quiet_for = 0.0
            if self._audio_active_for >= 2.5:
                self._music_playing = True
        else:
            self._audio_quiet_for += dt
            if self._audio_quiet_for >= 2.0:
                self._audio_active_for = 0.0
                self._music_playing = False

        # 5. Idle & continuous active usage timer
        idle_seconds = self._read_idle_seconds()
        if idle_seconds >= 180.0:
            self._active_seconds = 0.0
        elif idle_seconds < 60.0:
            self._active_seconds += dt

        # 6. Cached window enumeration every 0.25s
        self._win_timer -= dt
        if self._win_timer <= 0.0:
            self._win_timer = 0.25
            self._refresh_windows()

        return ActivitySnapshot(
            key_pulse=key_pulse,
            typing_intensity=self._typing_intensity,
            typing_burst=typing_burst,
            mouse_speed=self._mouse_speed,
            mouse_whirl=self._mouse_whirl,
            mouse_gesture=mouse_gesture,
            idle_seconds=idle_seconds,
            active_minutes=self._active_seconds / 60.0,
            clipboard_pulse=clipboard_pulse,
            clipboard_burst=clipboard_burst,
            audio_peak=self._audio_peak,
            music_playing=self._music_playing,
            foreground=self._foreground,
            visible_windows=self._visible_windows,
        )
