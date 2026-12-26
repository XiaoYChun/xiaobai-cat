"""Interactive transparent 24x24 kawaii kitten (v4): activity sync, window/icon perching & teaser wand."""

from __future__ import annotations

import datetime
import math
import random
import time
from collections import deque
from enum import Enum, auto

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QCursor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QMenu, QWidget

from .desktop_sensor import ActivitySnapshot, DesktopSensor, WindowInfo
from .particles import ParticleSystem
from .sound_fx import MEOW_ANNOYED, MEOW_BONK, MEOW_DIZZY, MEOW_PLAY, MEOW_SOFT, MEOW_TOSS, SoundBank
from .sprites import ACCESSORIES, HEAD_ANCHORS, PIN_PROPS, SKINS, SpriteCache
from .world_props import (
    BellBallWidget,
    ButterflyWidget,
    CanWidget,
    FoodWidget,
    GiftWidget,
    PaperPlaneWidget,
    PlaybarWidget,
    RainCloudWidget,
    SmallGiftWidget,
    SoapBubbleWidget,
    TeaserWandWidget,
    YarnBallWidget,
    _available_geometry,
)


class PetState(Enum):
    IDLE = auto()
    WALK = auto()
    SIT = auto()
    LOAF = auto()
    GROOM = auto()
    STRETCH = auto()
    YAWN = auto()
    SLEEP = auto()
    READING = auto()
    TEA_TIME = auto()
    BOX = auto()
    PERCH = auto()
    TYPING = auto()
    WATCH_WHIRL = auto()
    CHASE = auto()
    POUNCE_PREP = auto()
    POUNCE = auto()
    PLAY_YARN = auto()
    CHASE_BUTTERFLY = auto()
    CHASE_PLANE = auto()
    CHASE_BUBBLE = auto()
    PLAY_WAND = auto()
    CHIN_SCRATCH = auto()
    MUSIC_DANCE = auto()
    KNEAD = auto()
    CATNIP = auto()
    FISHBOWL = auto()
    TAIL_CHASE = auto()
    SKETCH = auto()
    DRAGGED = auto()
    FALLING = auto()
    DIZZY = auto()
    WALK_TO_FOOD = auto()
    EATING = auto()
    WALK_TO_GIFT = auto()
    OFFER_GIFT = auto()
    HIGH_FIVE = auto()
    TOAST_TEA = auto()
    INSPECT_CAN = auto()
    FETCH_BALL = auto()
    RAIN_SHELTER = auto()
    HAPPY = auto()
    TRICK = auto()


_PURSUIT_STATES = (
    PetState.CHASE,
    PetState.WALK_TO_FOOD,
    PetState.WALK_TO_GIFT,
    PetState.PLAY_YARN,
    PetState.PLAY_WAND,
    PetState.CHASE_BUTTERFLY,
    PetState.CHASE_PLANE,
    PetState.CHASE_BUBBLE,
    PetState.FETCH_BALL,
)


# Pure kaomoji / symbol expressions — zero spoken language!
IDLE_EMOTES = [
    "(・ω・)",
    "(｡･ω･｡)",
    "( ˙꒳​˙ )",
    "(=^･ω･^=)",
    "(´・ω・｀)",
    "(｡•̀ᴗ-)✧",
    "(=①ω①=)",
]

PET_EMOTES = [
    "(≧◡≦)",
    "(〃´∀｀〃)",
    "(*^ω^*)",
    "♡( ◡‿◡ )",
    "(๑˃̵ᴗ˂̵)و",
    "(=^･ω･^=) ♡",
]

GRAB_EMOTES = [
    "(;° ロ°)",
    "(O_O;)",
    "(＞﹏＜)",
    "Σ(°△°|||)",
]

TRICK_EMOTES = [
    "ε=ε=(っ≧ω≦)っ",
    "(ﾉ≧∀≦)ﾉ",
    "ヽ(>∀<☆)ノ",
    "(*≧∀≦*) ♪",
]

GIFT_EMOTES = [
    "ヽ(>∀<☆)ノ ★",
    "✧*｡٩(ˊᗜˋ*)و✧*｡",
    "(*≧∀≦*) ♪",
    "(★ω★) ✧",
]

EAT_EMOTES = [
    "(๑´ڡ`๑)",
    "(*¯︶¯*)",
    "(´～｀)",
    "(≧◡≦) ♡",
]

TYPE_EMOTES = [
    "(•̀ᴗ•́)و",
    "φ(．．;)",
    "(｀・ω・´)ﾉ",
]

SOFT_CLICK_EMOTES = [
    "(=^･ω･^=) ♡",
    "(〃´∀｀〃)",
    "( ◡‿◡ ) ♪",
    "(*^ω^*)",
]

PLAY_CLICK_EMOTES = [
    "(=^･ω･^=)!",
    "(・ω・)?",
    "(｡•̀ᴗ-)✧",
    "(★ω★)",
]

ANNOYED_CLICK_EMOTES = [
    "(｀Д´)!!",
    "(╬ Ò﹏Ó)",
    "(=｀ω´=)!",
    "(＞﹏＜)",
]

EVENT_KEYS = [
    "butterfly",
    "yarn",
    "plane",
    "bubble",
    "box",
    "gift",
    "wand",
    "meteor",
    "nap_chain",
    "bring_gift",
    "high_five",
    "toast_tea",
    "can_food",
    "fetch_ball",
    "rain_cloud",
]

MENU_STYLE = """
QMenu {
    background-color: rgba(32, 28, 39, 244);
    color: #f6f2eb;
    border: 1px solid rgba(255, 255, 255, 44);
    border-radius: 10px;
    padding: 6px;
    font-family: "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
}
QMenu::item {
    padding: 6px 24px 6px 12px;
    border-radius: 6px;
}
QMenu::item:selected {
    background-color: rgba(246, 166, 86, 212);
    color: #261b18;
}
QMenu::item:disabled {
    color: #ffd89b;
    font-weight: bold;
    background-color: transparent;
}
QMenu::separator {
    height: 1px;
    background-color: rgba(255, 255, 255, 32);
    margin: 4px 10px;
}
"""


class PetWidget(QWidget):
    """Transparent always-on-top 24x24 kitten synced with typing, mouse & desktop windows."""

    quit_requested = Signal()
    settings_changed = Signal()

    def __init__(self) -> None:
        super().__init__(None)
        self.sprite_cache = SpriteCache()
        self.sensor = DesktopSensor()
        self.rng = random.Random()

        # Configurable options (user defaults: Ragdoll, no accessory, no auto snow)
        self.skin = "ragdoll"
        self.accessory = "none"
        self.pin_style = "cloud"  # "cloud" | "shelf" | "moon" | "balloon"
        self.scale_factor = 4
        self.chase_enabled = True
        self.snow_enabled = False
        self.bubbles_enabled = True
        self.auto_events_enabled = True
        self.manual_wand_enabled = False
        self.play_mode_enabled = False
        self.activity_sync_enabled = True
        self.head_magnet_enabled = True
        self.window_perch_enabled = True
        self.sound_enabled = True
        self.sounds = SoundBank(enabled=self.sound_enabled, volume=0.22)

        # Surface / perching state
        # "taskbar" | "window_top" | "pinned"
        self.surface_mode = "taskbar"
        self.perched_hwnd: int | None = None
        self.pinned_pos: tuple[float, float] | None = None
        self._window_visit_cooldown = self.rng.uniform(120.0, 210.0)

        # Core stats
        self.fullness = 80.0
        self.mood = 90.0
        self._stat_decay_timer = 0.0

        # Motion & physics
        self.state = PetState.IDLE
        self.state_timer = 2.5
        self.state_elapsed = 0.0
        self.facing_left = False
        self.vx = 0.0
        self.vy = 0.0
        self.squash_x = 1.0
        self.squash_y = 1.0
        self.pendulum_angle = 0.0
        self.pendulum_vel = 0.0
        self.spin_angle = 0.0
        self._fall_spin_speed = 0.0
        self._parachute_open = False
        self._parachute_checked = False
        self.acc_lag_x = 0.0
        self.acc_lag_y = 0.0
        self.acc_tilt = 0.0
        self._trick_kind = "flip"
        self._trick_dir = 1.0

        # Activity sync helpers (organic, non-constant typing companion)
        self._type_paw = 0
        self._type_combo = 0
        self._type_emote_cooldown = 0.0
        self._typing_trigger_count = 0
        self._typing_trigger_decay = 0.0
        self._typing_join_cooldown = 2.0
        self._since_last_key = 0.0
        self._type_session_time = 0.0
        self._type_stage = "tap"  # "tap" | "slam" | "think"
        self._think_emoted = False
        self._whirl_sustain = 0.0
        self._last_snapshot = ActivitySnapshot()
        self._injected_snapshot: ActivitySnapshot | None = None

        # Scene props & idle variety
        self._idle_variant = "stand"  # "stand" | "tilt" | "look"
        self._idle_variant_timer = 22.0
        self._use_cushion = False
        self._steam_timer = 0.0
        self._page_sparkle_timer = 0.0

        # Chained state helpers
        self._pounce_target = "none"
        self._pounce_target_x = 0.0
        self._yarn_bats_left = 0
        self._wand_swats = 0
        self._plane_bats_left = 0
        self._chain_nap = False
        self._break_chain_tea = False
        self._post_stretch_state: PetState | None = None
        self._post_stretch_duration = 0.0
        self._fetch_phase = "wait"  # "wait" | "chase" | "return"
        self._fetch_return_x = 0.0
        self._box_wiggle_timer = 0.0
        self._meteor_waves = 0
        self._meteor_timer = 0.0
        self._event_cooldown = self.rng.uniform(35.0, 65.0)
        self._last_event_name = ""
        self._box_hovering = False
        self._tail_flick_cooldown = 0.0
        self._tail_chase_dir = 1.0
        self._tail_chase_leg_time = 0.0

        # v8 companion interaction timers
        self._chin_last_pos: QPoint | None = None
        self._chin_distance = 0.0
        self._chin_cooldown = 0.0
        self._music_dance_cooldown = 0.0
        self._music_note_timer = 0.0
        self._music_stop_timer = 0.0
        self._clip_emote_cooldown = 0.0
        self._break_remind_cooldown = 0.0
        self._gesture_hop_cooldown = 0.0
        self._toy_sound_active = False
        self._thrown_by_user = False
        self._knead_heart_timer = 0.0
        self._tail_chase_flip_timer = 0.0
        self._catnip_sparkle_timer = 0.0

        # Hover-petting snuggle & gentle head-top cursor attraction
        self._pet_lean_x = 0.0
        self._pet_lean_y = 0.0
        self._hover_snuggling = False
        self._hover_rest_time = 0.0
        self._hover_heart_timer = 0.0
        self._hover_pet_dist = 0.0
        self._magnet_cooldown = 0.0
        self._magnet_rem_x = 0.0
        self._magnet_rem_y = 0.0
        self._last_hover_cursor: tuple[int, int] | None = None
        self._cursor_near_time = 0.0
        self._dizzy_cooldown = 0.0
        self._zigzag_cooldown = 0.0

        # Animation & timers
        self._anim_time = 0.0
        self._gait_phase = 0.0
        self._blink_timer = self.rng.uniform(2.5, 5.2)
        self._blinking = False
        self._zzz_timer = 0.0
        self._dust_timer = 0.0
        self._sweat_timer = 0.0
        self._snow_timer = 0.0
        self._eat_bite_timer = 0.0
        self._heart_timer = 0.0
        self._music_timer = 0.0
        self._pounce_cooldown = 0.0

        # Pure kaomoji / emote bubble
        self._bubble_text = ""
        self._bubble_icon: str | None = None
        self._bubble_style = "pill"
        self._bubble_timer = 0.0
        self._bubble_duration = 2.6
        self._bubble_age = 0.0

        # Interaction tracking & shake-to-dizzy
        self._dragging = False
        self._drag_start_global = QPoint()
        self._drag_offset = QPoint()
        self._last_drag_global = QPoint()
        self._last_drag_time = time.perf_counter()
        self._drag_vel_x = 0.0
        self._drag_vel_y = 0.0
        self._last_drag_dir = 0
        self._shake_energy = 0.0
        self._drag_moved = False
        self._press_pending = False
        self._click_times: deque[float] = deque(maxlen=16)
        self._pet_last_pos: QPoint | None = None
        self._pet_distance = 0.0
        self._pet_cooldown = 0.0

        # Active desktop props
        self.active_food: FoodWidget | None = None
        self.active_butterfly: ButterflyWidget | None = None
        self.active_yarn: YarnBallWidget | None = None
        self.active_gift: GiftWidget | None = None
        self.active_wand: TeaserWandWidget | None = None
        self.active_paper_plane: PaperPlaneWidget | None = None
        self.active_bubble: SoapBubbleWidget | None = None
        self.active_small_gift: SmallGiftWidget | None = None
        self.active_can: CanWidget | None = None
        self.active_bell_ball: BellBallWidget | None = None
        self.active_rain_cloud: RainCloudWidget | None = None
        self.playbar: PlaybarWidget | None = None

        # Particles
        self.particles = ParticleSystem(
            self.sprite_cache.get_prop_pixmap("heart", 2),
            self.sprite_cache.get_prop_pixmap("star", 2),
        )

        # Window setup
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self._apply_window_size()
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.move_to_start()

        # 60 FPS loop
        self._last_tick = time.perf_counter()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

        self.emote("(=^･ω･^=) ♡", 3.2, style="pill")
        if self._is_morning():
            QTimer.singleShot(700, self._morning_greeting)

    # ------------------------------------------------------------------
    # Properties & helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _is_late_night() -> bool:
        now = datetime.datetime.now()
        return (now.hour == 23 and now.minute >= 30) or now.hour < 5 or (now.hour == 5 and now.minute <= 30)

    @staticmethod
    def _is_morning() -> bool:
        now = datetime.datetime.now()
        return 6 <= now.hour < 10 or (now.hour == 10 and now.minute <= 30)

    def _morning_greeting(self) -> None:
        if self.state in (PetState.IDLE, PetState.SIT):
            self._chain_nap = False
            self._break_chain_tea = False
            self._enter_state(PetState.STRETCH, 2.5)
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 6)
            self.emote("(*^ω^*) ☀", 2.8)
    @property
    def santa_hat_enabled(self) -> bool:
        return self.accessory == "santa_hat"

    def _enter_state(self, state: PetState, duration: float = 2.0) -> None:
        self.state = state
        self.state_timer = duration
        self.state_elapsed = 0.0

    # ------------------------------------------------------------------
    # Geometry & multi-surface helpers
    # ------------------------------------------------------------------
    def _apply_window_size(self) -> None:
        self._sprite_px = int(24 * self.scale_factor)
        self._canvas_w = max(230, int(64 * self.scale_factor))
        self._canvas_h = max(230, int(68 * self.scale_factor))
        self._sprite_foot_margin = int(max(18, 6 * self.scale_factor))
        self.resize(self._canvas_w, self._canvas_h)
        self.particles.set_heart_pixmap(
            self.sprite_cache.get_prop_pixmap("heart", max(2, self.scale_factor - 2))
        )
        self.particles.set_star_pixmap(
            self.sprite_cache.get_prop_pixmap("star", max(2, self.scale_factor - 2))
        )

    def _feet_offset_from_top(self) -> float:
        # Row 22 of 24x24 sprite sits flush on floor surface.
        return float(self._canvas_h - self._sprite_foot_margin - self.scale_factor)

    def _taskbar_window_y(self) -> float:
        avail = _available_geometry()
        return float(avail.bottom()) - self._feet_offset_from_top()

    def _current_floor_y(self) -> float:
        if self.surface_mode == "window_top" and self.perched_hwnd is not None:
            win = self.sensor.get_window_by_hwnd(self.perched_hwnd)
            if win is not None and win.rect.top() >= 54:
                return float(win.rect.top()) - self._feet_offset_from_top()
        if self.surface_mode == "pinned" and self.pinned_pos is not None:
            return self.pinned_pos[1]
        return self._taskbar_window_y()

    def _current_bounds_x(self) -> tuple[float, float]:
        avail = _available_geometry()
        half_diff = (self._canvas_w - self._sprite_px) / 2.0
        if self.surface_mode == "window_top" and self.perched_hwnd is not None:
            win = self.sensor.get_window_by_hwnd(self.perched_hwnd)
            if win is not None and win.rect.width() >= 140:
                min_x = float(win.rect.left()) - half_diff + 10.0
                max_x = float(win.rect.right()) - (self._canvas_w + self._sprite_px) / 2.0 - 10.0
                if max_x > min_x:
                    return min_x, max_x
        min_x = float(avail.left()) - half_diff
        max_x = float(avail.right()) - (self._canvas_w + self._sprite_px) / 2.0
        return min_x, max_x

    def _current_surface_bottom_y(self) -> int:
        if self.surface_mode == "window_top" and self.perched_hwnd is not None:
            win = self.sensor.get_window_by_hwnd(self.perched_hwnd)
            if win is not None:
                return int(win.rect.top())
        if self.surface_mode == "pinned" and self.pinned_pos is not None:
            return int(self.pinned_pos[1] + self._feet_offset_from_top())
        return int(_available_geometry().bottom())

    def _sprite_rect(self) -> QRect:
        sx = (self._canvas_w - self._sprite_px) // 2
        sy = self._canvas_h - self._sprite_foot_margin - self._sprite_px
        return QRect(sx, sy, self._sprite_px, self._sprite_px)

    def _hit_rect(self) -> QRect:
        r = self._sprite_rect()
        pad = int(self.scale_factor * 2)
        top_pad = pad * 4 if self.accessory != "none" else pad
        return r.adjusted(-pad, -top_pad, pad, pad)

    def _center_screen_x(self) -> float:
        return self.pos_x + self._canvas_w / 2.0

    def _head_crown_screen_pos(self) -> tuple[float, float]:
        """Exact logical screen coordinates of the top-of-head petting spot."""
        srect = self._sprite_rect()
        hx, hy = HEAD_ANCHORS.get(self._current_frame_name(), (12, 6))
        if self.facing_left:
            hx = 23 - hx
        cx = self.pos_x + srect.left() + (hx + 0.5) * self.scale_factor
        cy = self.pos_y + srect.top() + (hy + 1.0) * self.scale_factor
        return float(cx), float(cy)

    def _clamp_x_to_surface(self) -> None:
        min_x, max_x = self._current_bounds_x()
        self.pos_x = max(min_x, min(max_x, self.pos_x))

    def _detach_surface(self) -> None:
        self.surface_mode = "taskbar"
        self.perched_hwnd = None
        self.pinned_pos = None

    def move_to_start(self) -> None:
        avail = _available_geometry()
        self._detach_surface()
        self.pos_x = float(avail.left() + avail.width() * 0.72 - self._canvas_w / 2.0)
        self.pos_y = self._taskbar_window_y()
        self._clamp_x_to_surface()
        self.move(int(self.pos_x), int(self.pos_y))

    def return_to_taskbar(self) -> None:
        self._detach_surface()
        self.vx = 0.0
        self.vy = 0.0
        self.spin_angle = 0.0
        self._enter_state(PetState.FALLING, 1.0)
        self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
        self.emote("(=^･ω･^=)", 1.6)

    def move_to_center(self) -> None:
        avail = _available_geometry()
        self._detach_surface()
        self.pos_x = float(avail.center().x() - self._canvas_w / 2.0)
        self.pos_y = self._taskbar_window_y()
        self.vx = 0.0
        self.vy = 0.0
        self.spin_angle = 0.0
        self._enter_state(PetState.IDLE, 2.0)
        self.move(int(self.pos_x), int(self.pos_y))
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 8)
        self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
        self.emote("✧(｡･ω･｡)✧", 2.0)

    def set_pin_style(self, style: str) -> None:
        if style in PIN_PROPS:
            self.pin_style = style
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 6)
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(｡•̀ᴗ-)✧", 1.8)
            self.settings_changed.emit()
            self.update()

    def pin_current_position(self) -> None:
        """Pin the cat onto the current spot resting on its selected floating perch!"""
        self.surface_mode = "pinned"
        self.perched_hwnd = None
        self.pinned_pos = (self.pos_x, self.pos_y)
        self.vx = 0.0
        self.vy = 0.0
        self._use_cushion = False
        self._enter_state(PetState.PERCH, 9999.0)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 6)
        self.sounds.play("chime")
        self.emote("(=^･ω･^=) ♪", 2.0)

    def attach_to_window(
        self, win: WindowInfo | None = None, user_initiated: bool = False
    ) -> bool:
        """Climb onto a visible window top edge, or gently float-pin near it if maximized."""
        candidates: list[WindowInfo] = []
        if win is not None:
            candidates.append(win)
        else:
            fg = self._last_snapshot.foreground
            if fg is not None and fg.process_hint != "desktop" and fg.rect.width() >= 180:
                candidates.append(fg)
            candidates.extend(
                c for c in self._last_snapshot.visible_windows if c.rect.width() >= 180 and c.rect.height() >= 120
            )
        if not candidates:
            if user_initiated:
                self.emote("(・ω・)?", 1.8, style="thought")
            return False

        # Prefer any window whose top edge has room above it (>= 68 logical px)
        target_top = next((c for c in candidates if c.rect.top() >= 68), None)
        if target_top is not None:
            self.perched_hwnd = target_top.hwnd
            self.pinned_pos = None
            self.vx = 0.0
            self.vy = 0.0
            self.surface_mode = "window_top"
            tx = target_top.rect.left() + min(
                target_top.rect.width() * 0.72, max(80.0, target_top.rect.width() - 95.0)
            )
            self.pos_x = float(tx) - self._canvas_w / 2.0
            self.pos_y = float(target_top.rect.top()) - self._feet_offset_from_top()
            self._clamp_x_to_surface()
            self._enter_state(PetState.PERCH, self.rng.uniform(120.0, 240.0))
            self.move(int(self.pos_x), int(self.pos_y))
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 6)
            if user_initiated:
                self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("|ω･)ﾉ", 2.0)
            return True

        # All windows are maximized: stay quiet passively, or float-pin playfully if requested!
        if not user_initiated:
            return False
        ref = candidates[0]
        avail = _available_geometry()
        self.pos_x = float(max(avail.left() + 40, min(avail.right() - self._canvas_w - 40, ref.rect.right() - self._canvas_w - 24)))
        self.pos_y = float(max(avail.top() + 60, min(self._taskbar_window_y() - 120, ref.rect.top() + 90)))
        self.move(int(self.pos_x), int(self.pos_y))
        self.pin_current_position()
        return True

    # ------------------------------------------------------------------
    # Pure kaomoji / pixel emote API
    # ------------------------------------------------------------------
    def emote(
        self,
        text: str = "",
        duration: float = 2.4,
        style: str = "pill",
        icon_name: str | None = None,
    ) -> None:
        if not self.bubbles_enabled:
            return
        self._bubble_text = text
        self._bubble_icon = icon_name
        self._bubble_style = style
        self._bubble_timer = duration
        self._bubble_duration = max(0.5, duration)
        self._bubble_age = 0.0
        self.update()

    # ------------------------------------------------------------------
    # Public actions (tray & menu)
    # ------------------------------------------------------------------
    def set_skin(self, skin: str) -> None:
        if skin in SKINS:
            self.skin = skin
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 7)
            self.emote("(*°▽°*) ♪", 2.0)
            self.settings_changed.emit()
            self.update()

    def set_accessory(self, acc: str) -> None:
        if acc in ACCESSORIES:
            self.accessory = acc
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 5)
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(｡•̀ᴗ-)✧", 1.9)
            self.settings_changed.emit()
            self.update()

    def toggle_santa_hat(self) -> None:
        self.set_accessory("none" if self.accessory == "santa_hat" else "santa_hat")

    def toggle_manual_wand(self, checked: bool | None = None) -> None:
        target = (not self.manual_wand_enabled) if checked is None else checked
        self.manual_wand_enabled = target
        if target:
            self.clear_wand()
            floor_y = self._current_surface_bottom_y()
            avail = _available_geometry()
            start_x = int(max(avail.left() + 60, min(avail.right() - 60, QCursor.pos().x())))
            self.active_wand = TeaserWandWidget(
                self.sprite_cache,
                start_x,
                floor_y,
                manual_mode=True,
                scale=max(2, self.scale_factor - 1),
            )
            self.pos_y = self._current_floor_y()
            self._wand_swats = 0
            self._pounce_cooldown = 1.0
            self._enter_state(PetState.PLAY_WAND, 9999.0)
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            self.sounds.play("chime")
            self.emote("(★ω★)!", 1.8)
        else:
            if self.active_wand is not None and self.active_wand.manual_mode:
                self.clear_wand()
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.8)
            if self.state == PetState.PLAY_WAND:
                self._enter_state(PetState.IDLE, 45.0)
                self.emote("(・ω・)?", 1.8, style="thought")
        self.settings_changed.emit()

    def toggle_play_mode(self, enabled: bool | None = None) -> None:
        target = (not self.play_mode_enabled) if enabled is None else enabled
        self.play_mode_enabled = target
        if target:
            if self.playbar is None:
                self.playbar = PlaybarWidget()
                self.playbar.toy_selected.connect(self.trigger_play_toy)
                self.playbar.close_requested.connect(lambda: self.toggle_play_mode(False))
            self.playbar.reposition()
            self.playbar.show()
            self.playbar.raise_()
            self.playbar.activateWindow()
            self.sounds.play("chime")
            self.emote("✧(ˊᗜˋ*) ♪", 2.0)
        else:
            if self.playbar is not None:
                self.playbar.hide()
            if self.manual_wand_enabled:
                self.toggle_manual_wand(False)
            self.clear_paper_plane()
            self.clear_bubble()
            self.clear_yarn()
            self.clear_butterfly()
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.8)
            self.emote("(・ω・)", 1.5)
        self.settings_changed.emit()

    def trigger_play_toy(self, toy: str) -> None:
        if toy == "wand":
            self.toggle_manual_wand(True)
        elif toy == "yarn":
            self.trigger_random_event("yarn")
        elif toy == "plane":
            self.spawn_paper_plane()
        elif toy == "butterfly":
            self.trigger_random_event("butterfly")
        elif toy == "fish":
            self.spawn_food("fish")
        elif toy == "box":
            self.trigger_random_event("box")

    def spawn_paper_plane(self, user_initiated: bool = True) -> None:
        self.clear_paper_plane()
        self._toy_sound_active = user_initiated
        floor_y = self._current_surface_bottom_y()
        plane = PaperPlaneWidget(
            self.sprite_cache, floor_y, scale=max(2, self.scale_factor - 1)
        )
        plane.interacted.connect(self._on_prop_interacted)
        self.active_paper_plane = plane
        if self.state not in (PetState.DRAGGED, PetState.FALLING):
            self.pos_y = self._current_floor_y()
            self._plane_bats_left = self.rng.randint(3, 5)
            self._pounce_cooldown = 0.8
            self._enter_state(PetState.CHASE_PLANE, 14.5)
            if user_initiated:
                self.sounds.play("chime")
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            self.emote("(*°▽°*) ✧", 2.0)

    def spawn_bubble(self, user_initiated: bool = True) -> None:
        self.clear_bubble()
        self._toy_sound_active = user_initiated
        floor_y = self._current_surface_bottom_y()
        bubble = SoapBubbleWidget(
            self.sprite_cache, floor_y, scale=max(2, self.scale_factor - 1)
        )
        bubble.popped_by_user.connect(self._on_bubble_popped_by_user)
        self.active_bubble = bubble
        if self.state not in (PetState.DRAGGED, PetState.FALLING):
            self.pos_y = self._current_floor_y()
            self._pounce_cooldown = 0.9
            self._enter_state(PetState.CHASE_BUBBLE, 14.0)
            if user_initiated:
                self.sounds.play("chime")
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() - 6, 4)
            self.emote("(*°▽°*) ○", 2.0)

    def _on_bubble_popped_by_user(self, _sx: float, _sy: float) -> None:
        self.clear_bubble()
        self.sounds.play("pop", cooldown=0.12, volume_scale=1.05)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 7)
        self.mood = min(100.0, self.mood + 4.0)
        if self.state == PetState.CHASE_BUBBLE:
            self._enter_state(PetState.HAPPY, 1.5)
            self.emote("(★ω★) ✧", 1.8)

    def _on_wand_taken_over(self) -> None:
        self.manual_wand_enabled = True
        self._toy_sound_active = True
        self._wand_swats = 0
        self.state_timer = 9999.0
        self._enter_state(PetState.PLAY_WAND, 9999.0)
        self.sounds.play("chime")
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 6)
        self.emote("(★ω★)!", 1.8)
        self.settings_changed.emit()

    def _on_prop_interacted(self) -> None:
        self._toy_sound_active = True
        if self.state in (PetState.PLAY_YARN, PetState.CHASE_PLANE, PetState.FETCH_BALL):
            self.state_timer = max(self.state_timer, 12.0)
        self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)

    def _on_small_gift_collected(self) -> None:
        self.clear_small_gift()
        self.mood = min(100.0, self.mood + 14.0)
        self.sounds.play("chime")
        self.sounds.play_random(MEOW_SOFT, cooldown=0.20, volume_scale=0.95)
        self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 4)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 7)
        self._enter_state(PetState.HAPPY, 2.0)
        self.emote("(≧◡≦) ♡", 2.4)

    def _on_can_tapped(self, remaining: int) -> None:
        self.sounds.play("pop", cooldown=0.14, volume_scale=1.0)
        self.squash_x = 0.92
        self.squash_y = 1.10
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 3)
        self.emote("(★ω★)" if remaining == 1 else "(・ω・)!", 1.2)

    def _on_can_opened(self) -> None:
        self.mood = min(100.0, self.mood + 12.0)
        self.sounds.play("chime")
        self.sounds.play_random(MEOW_PLAY, cooldown=0.18, volume_scale=1.0)
        self.particles.spawn_confetti(self._canvas_w / 2.0, self._sprite_rect().top() + 18, 16)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 6)
        self._enter_state(PetState.EATING, 2.8)
        self._eat_bite_timer = 0.72
        self.emote(self.rng.choice(EAT_EMOTES), 2.5)

    def _on_bell_ball_thrown(self, origin_x: float) -> None:
        self._toy_sound_active = True
        self._fetch_return_x = origin_x
        self._fetch_phase = "chase"
        self.state_timer = 18.0
        self._enter_state(PetState.FETCH_BALL, 18.0)
        self.sounds.play_random(MEOW_PLAY, cooldown=0.20, volume_scale=1.0)
        self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
        self.emote("(★ω★)!", 1.6)

    def _on_rain_cloud_cleared(self) -> None:
        self.mood = min(100.0, self.mood + 16.0)
        self.sounds.play("chime")
        self.sounds.play_random(MEOW_SOFT, cooldown=0.20, volume_scale=0.98)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 9)
        self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 6)
        self._enter_state(PetState.HAPPY, 2.4)
        self.emote("✧(ˊᗜˋ*)✧", 2.6)

    def _wake_from_rest(
        self,
        after_state: PetState = PetState.IDLE,
        after_duration: float = 45.0,
        user_initiated: bool = False,
    ) -> bool:
        """Organic waking transition: ~65% chance to stretch before resuming activity."""
        self._use_cushion = False
        self._chain_nap = False
        if self.rng.random() < 0.65:
            self._post_stretch_state = after_state
            self._post_stretch_duration = after_duration
            self._enter_state(PetState.STRETCH, 2.2)
            if user_initiated:
                self.sounds.play("stretch", cooldown=0.25, volume_scale=0.9)
            self.emote("〜(￣▽￣〜)", 2.0, style="thought")
            return True
        self._post_stretch_state = None
        self._post_stretch_duration = 0.0
        self._enter_state(after_state, after_duration)
        return False

    def _after_meal_transition(self) -> None:
        """Post-meal natural flow: ~50% chance to wash face/groom after eating."""
        if self.rng.random() < 0.50:
            self._enter_state(PetState.GROOM, self.rng.uniform(8.0, 14.0))
            self.emote("(*^ω^*) ♪", 2.1)
        else:
            self._enter_state(PetState.HAPPY, 1.6)
            self.emote("(๑´ڡ`๑) ♡", 2.4)

    def _after_energetic_burst(self) -> None:
        """Cool down naturally after zoomies, tail-chasing, tricks, or fetching."""
        self.vx = 0.0
        roll = self.rng.random()
        if roll < 0.45:
            self._enter_state(PetState.SIT, self.rng.uniform(75.0, 150.0))
            self.emote("(⁄ ⁄•⁄ω⁄•⁄ ⁄)", 2.0, style="thought")
        elif roll < 0.75:
            self._enter_state(PetState.GROOM, self.rng.uniform(8.0, 14.0))
            self.emote("(*^ω^*) ♪", 2.0)
        else:
            self._steam_timer = 0.15
            self._enter_state(PetState.TEA_TIME, self.rng.uniform(60.0, 120.0))
            self.emote("(*¯︶¯*) ☕", 2.2, style="thought")

    def _teacup_hit_rect(self) -> QRect:
        srect = self._sprite_rect()
        ps = max(2, self.scale_factor - 1)
        tpix = self.sprite_cache.get_prop_pixmap("prop_teacup", ps)
        cup_x = (
            srect.right() - self.scale_factor * 2
            if not self.facing_left
            else srect.left() - tpix.width() + self.scale_factor * 2
        )
        return QRect(int(cup_x), int(srect.bottom() - tpix.height()), tpix.width(), tpix.height()).adjusted(-10, -10, 10, 10)

    def trigger_break_reminder(self, user_initiated: bool = False) -> None:
        if self.state in (PetState.DRAGGED, PetState.FALLING):
            return
        self.pos_y = self._current_floor_y()
        self.vx = 0.0
        self.vy = 0.0
        self._break_remind_cooldown = 2700.0
        self._chain_nap = False
        self._break_chain_tea = True
        self._enter_state(PetState.STRETCH, 2.6)
        if user_initiated:
            self.sounds.play("stretch")
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 5)
        self.emote("(´〜｀*) ☕", 3.4, style="thought")

    def set_scale_factor(self, scale: int) -> None:
        if scale == self.scale_factor or scale not in (3, 4, 5):
            return
        old_cx = self._center_screen_x()
        on_floor = abs(self.pos_y - self._current_floor_y()) < 6.0
        self.scale_factor = scale
        self._apply_window_size()
        self.pos_x = old_cx - self._canvas_w / 2.0
        if on_floor:
            self.pos_y = self._current_floor_y()
        self._clamp_x_to_surface()
        self.move(int(self.pos_x), int(self.pos_y))
        self.settings_changed.emit()
        self.update()

    def start_action(self, action: str) -> None:
        if self.state in (PetState.DRAGGED, PetState.FALLING):
            return
        self.pos_y = self._current_floor_y()
        self.vx = 0.0
        self.vy = 0.0
        self.spin_angle = 0.0
        if action == "groom":
            self._enter_state(PetState.GROOM, self.rng.uniform(3.6, 5.2))
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(*^ω^*) ♪", 2.0)
        elif action == "stretch":
            self._chain_nap = False
            self._enter_state(PetState.STRETCH, 2.2)
            self.sounds.play("stretch")
            self.emote("〜(￣▽￣〜)", 2.0)
        elif action == "yawn":
            self._chain_nap = False
            self._enter_state(PetState.YAWN, 1.55)
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(´〜｀*)", 1.9, style="thought")
        elif action == "typing":
            self._start_typing_session()
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
        elif action == "reading":
            self._enter_state(PetState.READING, self.rng.uniform(120.0, 240.0))
            self._page_sparkle_timer = 1.8
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("φ(．．)", 2.2, style="thought")
        elif action == "tea":
            self._enter_state(PetState.TEA_TIME, self.rng.uniform(120.0, 210.0))
            self._steam_timer = 0.1
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(*¯︶¯*)", 2.2, style="thought")
        elif action == "loaf":
            self._use_cushion = True
            self._enter_state(PetState.LOAF, self.rng.uniform(120.0, 240.0))
            self.sounds.play("purr")
            self.emote("(u_u)", 2.0, style="thought")
        elif action == "knead":
            self._use_cushion = True
            self._knead_heart_timer = 1.6
            self._enter_state(PetState.KNEAD, self.rng.uniform(60.0, 120.0))
            self.sounds.play("purr")
            self.emote("(〃´∀｀〃)", 2.2, style="thought")
        elif action == "catnip":
            self._catnip_sparkle_timer = 1.8
            self._enter_state(PetState.CATNIP, self.rng.uniform(90.0, 150.0))
            self.sounds.play_random(MEOW_SOFT, cooldown=0.25, volume_scale=0.92)
            self.emote("(*¯︶¯*)", 2.2, style="thought")
        elif action == "fishbowl":
            self._enter_state(PetState.FISHBOWL, self.rng.uniform(120.0, 210.0))
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(★ω★)", 2.2, style="thought")
        elif action == "tail_chase":
            self.facing_left = False
            self._tail_chase_dir = 1.0
            self._tail_chase_leg_time = 0.48
            self.vx = 0.0
            self._enter_state(PetState.TAIL_CHASE, self.rng.uniform(4.5, 6.5))
            self.sounds.play_random(MEOW_PLAY, cooldown=0.20, volume_scale=0.98)
            self.emote("(ﾉ≧∀≦)ﾉ", 2.0)
        elif action == "sketch":
            self._page_sparkle_timer = 2.2
            self._enter_state(PetState.SKETCH, self.rng.uniform(120.0, 210.0))
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("φ(．．) ✎", 2.2, style="thought")
        elif action == "chin":
            self._enter_state(PetState.CHIN_SCRATCH, 2.8)
            self.sounds.play("purr")
            self._heart_timer = 0.1
            self.emote("(〃´∀｀〃)", 2.2)
        elif action == "dance":
            self._enter_state(PetState.MUSIC_DANCE, 45.0)
            self._music_note_timer = 0.2
            self._music_stop_timer = 0.0
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(ﾉ´ヮ`)ﾉ*:･ﾟ ♪", 2.4)
        elif action == "break":
            self.trigger_break_reminder(user_initiated=True)
        elif action == "perch":
            self._enter_state(PetState.PERCH, 8.0)
            self.sounds.play("pop", cooldown=0.25, volume_scale=0.85)
            self.emote("(=^･ω･^=)", 1.8)
        elif action == "box":
            self._box_hovering = False
            self._enter_state(PetState.BOX, 12.0)
            self.sounds.play_random(MEOW_PLAY, cooldown=0.22, volume_scale=0.95)
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 5)
            self.emote("|ω･)ﾉ", 2.4, style="thought")
        elif action == "trick":
            self.sounds.play_random(MEOW_PLAY, cooldown=0.20, volume_scale=1.0)
            self.trigger_trick()
        elif action == "sleep":
            self._use_cushion = True
            self._enter_state(PetState.SLEEP, self.rng.uniform(180.0, 360.0))
            self.sounds.play("purr")
            self.emote("(－ω－) zzZ", 2.4, style="thought")
        elif action == "parachute":
            self._detach_surface()
            avail = _available_geometry()
            self.pos_y = float(max(avail.top() + 20, self._taskbar_window_y() - 340))
            self.vx = 0.0
            self.vy = 60.0
            self.spin_angle = 0.0
            self._fall_spin_speed = 0.0
            self._parachute_open = True
            self._parachute_checked = True
            self._enter_state(PetState.FALLING, 12.0)
            self.move(int(self.pos_x), int(self.pos_y))
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 6)
            self.sounds.play_random(MEOW_PLAY, cooldown=0.22, volume_scale=0.95)
            self.emote("(=^･ω･^=) ♪", 2.6)

    def _start_typing_session(self) -> None:
        self.vx = 0.0
        self.vy = 0.0
        self._type_combo = 1
        self._since_last_key = 0.0
        self._type_session_time = 0.0
        self._type_stage = "tap"
        self._think_emoted = False
        self._type_paw ^= 1
        self._enter_state(PetState.TYPING, 20.0)
        if self._type_emote_cooldown <= 0.0:
            self._type_emote_cooldown = 10.0
            self.emote(self.rng.choice(TYPE_EMOTES), 1.9)

    def spawn_food(self, food_type: str = "fish") -> None:
        self.clear_food()
        min_x, max_x = self._current_bounds_x()
        surf_y = self._current_surface_bottom_y()
        cx = self._center_screen_x()
        dist = self.rng.randint(100, 195)
        avail_left = int(min_x + self._canvas_w / 2.0)
        avail_right = int(max_x + self._canvas_w / 2.0)
        if cx + dist < avail_right - 30 and (cx - dist < avail_left + 30 or self.rng.random() < 0.55):
            target_x = int(cx + dist)
        else:
            target_x = int(cx - dist)
        target_x = max(avail_left + 20, min(avail_right - 20, target_x))

        self.active_food = FoodWidget(
            self.sprite_cache,
            food_type,
            target_x,
            surf_y,
            scale=max(2, self.scale_factor - 1),
        )
        if self.state not in (PetState.DRAGGED, PetState.FALLING):
            self.pos_y = self._current_floor_y()
            self._enter_state(PetState.WALK_TO_FOOD, 8.0)
            self.facing_left = target_x < cx
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            self.sounds.play_random(MEOW_PLAY, cooldown=0.22, volume_scale=1.0)
            self.emote("(★ω★)!", 1.8)

    def trigger_random_event(
        self, event_name: str | None = None, user_initiated: bool = True
    ) -> None:
        if self.state in (PetState.DRAGGED, PetState.FALLING):
            return
        if event_name is None:
            candidates = [e for e in EVENT_KEYS if e != self._last_event_name]
            event_name = self.rng.choice(candidates)
        self._last_event_name = event_name
        self._event_cooldown = self.rng.uniform(75.0, 135.0)
        self._toy_sound_active = user_initiated

        avail = _available_geometry()
        floor_y = self._current_surface_bottom_y()
        cx = self._center_screen_x()

        if event_name == "butterfly":
            self.clear_butterfly()
            self.active_butterfly = ButterflyWidget(
                self.sprite_cache, floor_y, scale=max(2, self.scale_factor - 1)
            )
            self.pos_y = self._current_floor_y()
            self._enter_state(PetState.CHASE_BUTTERFLY, 12.0)
            self._pounce_cooldown = 1.1
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("(★ω★)", 2.2)

        elif event_name == "yarn":
            self.clear_yarn()
            offset = 170 if cx < avail.center().x() else -170
            start_x = int(max(avail.left() + 80, min(avail.right() - 80, cx + offset)))
            yarn = YarnBallWidget(
                self.sprite_cache, start_x, floor_y, scale=max(2, self.scale_factor - 1)
            )
            yarn.interacted.connect(self._on_prop_interacted)
            self.active_yarn = yarn
            self.pos_y = self._current_floor_y()
            self._yarn_bats_left = self.rng.randint(3, 5)
            self._enter_state(PetState.PLAY_YARN, 14.0)
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("✧(ˊᗜˋ*)!", 2.0)

        elif event_name == "plane":
            self.spawn_paper_plane(user_initiated=user_initiated)

        elif event_name == "bubble":
            self.spawn_bubble(user_initiated=user_initiated)

        elif event_name == "box":
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self.vy = 0.0
            self._box_hovering = False
            self._box_wiggle_timer = 2.0
            self._enter_state(PetState.BOX, self.rng.uniform(14.0, 20.0))
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 7)
            if user_initiated:
                self.sounds.play_random(MEOW_PLAY, cooldown=0.22, volume_scale=0.95)
            self.emote("|ω･)ﾉ", 2.6, style="thought")

        elif event_name == "gift":
            self.clear_gift()
            offset = self.rng.randint(120, 210) * (1 if cx < avail.center().x() else -1)
            target_x = int(max(avail.left() + 85, min(avail.right() - 85, cx + offset)))
            self.active_gift = GiftWidget(
                self.sprite_cache, target_x, floor_y, scale=max(2, self.scale_factor - 1)
            )
            self.pos_y = self._current_floor_y()
            self._enter_state(PetState.WALK_TO_GIFT, 14.0)
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 6)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("(★ω★) ✧", 2.4)

        elif event_name == "wand":
            self.manual_wand_enabled = False
            self.clear_wand()
            offset = 140 if cx < avail.center().x() else -140
            start_x = int(max(avail.left() + 100, min(avail.right() - 100, cx + offset)))
            wand = TeaserWandWidget(
                self.sprite_cache,
                start_x,
                floor_y,
                manual_mode=False,
                scale=max(2, self.scale_factor - 1),
            )
            wand.taken_over.connect(self._on_wand_taken_over)
            self.active_wand = wand
            self.pos_y = self._current_floor_y()
            self._wand_swats = 0
            self._pounce_cooldown = 1.0
            self._enter_state(PetState.PLAY_WAND, 12.0)
            self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 8)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("(ΦωΦ)", 2.0)

        elif event_name == "meteor":
            self.vx = 0.0
            self.vy = 0.0
            self._meteor_waves = 5
            self._meteor_timer = 0.05
            self._enter_state(PetState.SIT, 5.2)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("(*°▽°*) ✧", 3.0)

        elif event_name == "nap_chain":
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self.vy = 0.0
            self._chain_nap = True
            self._enter_state(PetState.STRETCH, 2.2)
            self.emote("〜(￣▽￣〜)", 2.0, style="thought")

        elif event_name == "bring_gift":
            self.clear_small_gift()
            offset = 78 if cx < avail.center().x() else -78
            target_x = int(max(avail.left() + 60, min(avail.right() - 60, cx + offset)))
            self.facing_left = offset < 0
            kind = self.rng.choice(["gift_flower", "gift_shell", "gift_acorn", "gift_feather"])
            gift = SmallGiftWidget(
                self.sprite_cache, kind, target_x, floor_y, scale=max(2, self.scale_factor - 1)
            )
            gift.collected.connect(self._on_small_gift_collected)
            self.active_small_gift = gift
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self._enter_state(PetState.OFFER_GIFT, 20.0)
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 8, 4)
            if user_initiated:
                self.sounds.play_random(MEOW_SOFT, cooldown=0.22, volume_scale=0.92)
            self.emote("(｡･ω･｡) ✧", 3.0)

        elif event_name == "high_five":
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self.vy = 0.0
            self._enter_state(PetState.HIGH_FIVE, self.rng.uniform(16.0, 20.0))
            self.particles.spawn_sparkle(self._canvas_w / 2.0 + 20, self._sprite_rect().top() + 12, 4)
            if user_initiated:
                self.sounds.play_random(MEOW_PLAY, cooldown=0.22, volume_scale=0.95)
            self.emote("(・ω・)ﾉ", 3.2)

        elif event_name == "toast_tea":
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self.vy = 0.0
            self._steam_timer = 0.1
            self._enter_state(PetState.TOAST_TEA, self.rng.uniform(18.0, 24.0))
            if user_initiated:
                self.sounds.play_random(MEOW_SOFT, cooldown=0.22, volume_scale=0.92)
            self.emote("(*¯︶¯*) ☕", 3.2)

        elif event_name == "can_food":
            self.clear_can()
            offset = 76 if cx < avail.center().x() else -76
            target_x = int(max(avail.left() + 60, min(avail.right() - 60, cx + offset)))
            self.facing_left = offset < 0
            can = CanWidget(
                self.sprite_cache, target_x, floor_y, scale=max(2, self.scale_factor - 1)
            )
            can.tapped.connect(self._on_can_tapped)
            can.opened_signal.connect(self._on_can_opened)
            self.active_can = can
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self._enter_state(PetState.INSPECT_CAN, 22.0)
            if user_initiated:
                self.sounds.play("pop", cooldown=0.20, volume_scale=0.9)
            self.emote("(・ω・)?", 2.8, style="thought")

        elif event_name == "fetch_ball":
            self.clear_bell_ball()
            offset = 88 if cx < avail.center().x() else -88
            start_x = int(max(avail.left() + 70, min(avail.right() - 70, cx + offset)))
            self.facing_left = offset < 0
            ball = BellBallWidget(
                self.sprite_cache, start_x, floor_y, scale=max(2, self.scale_factor - 1)
            )
            ball.interacted.connect(self._on_prop_interacted)
            ball.thrown_by_user.connect(self._on_bell_ball_thrown)
            self.active_bell_ball = ball
            self._fetch_phase = "wait"
            self._fetch_return_x = cx
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self._enter_state(PetState.FETCH_BALL, 22.0)
            if user_initiated:
                self.sounds.play("chime")
            self.emote("(*°▽°*) ♪", 2.6)

        elif event_name == "rain_cloud":
            self.clear_rain_cloud()
            cloud = RainCloudWidget(self.sprite_cache, scale=max(2, self.scale_factor - 1))
            cloud.cleared.connect(self._on_rain_cloud_cleared)
            cloud.follow_anchor(cx, self.pos_y + self._sprite_rect().top())
            self.active_rain_cloud = cloud
            self.pos_y = self._current_floor_y()
            self.vx = 0.0
            self._enter_state(PetState.RAIN_SHELTER, 20.0)
            if user_initiated:
                self.sounds.play_random(MEOW_SOFT, cooldown=0.25, volume_scale=0.88)
            self.emote("(´・ω・｀)", 3.0, style="thought")

    def trigger_trick(self) -> None:
        if self.state in (PetState.DRAGGED, PetState.FALLING):
            return
        self.pos_y = self._current_floor_y()
        self._trick_kind = self.rng.choice(["flip", "zoomies"])
        self._trick_dir = -1.0 if self.facing_left else 1.0
        if self._trick_kind == "flip":
            self.vy = -520.0
            self.vx = self._trick_dir * 125.0
            self.squash_x = 0.85
            self.squash_y = 1.18
            self._enter_state(PetState.TRICK, 1.2)
        else:
            self.vx = self._trick_dir * 370.0
            self.vy = 0.0
            self._enter_state(PetState.TRICK, 1.6)
        self.spin_angle = 0.0
        self.mood = min(100.0, self.mood + 6.0)
        self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 8)
        self.emote(self.rng.choice(TRICK_EMOTES), 2.1)

    # ------------------------------------------------------------------
    # Prop cleanup
    # ------------------------------------------------------------------
    def _delete_prop(self, widget: QWidget | None) -> None:
        if widget is not None:
            widget.hide()
            widget.deleteLater()

    def clear_food(self) -> None:
        self._delete_prop(self.active_food)
        self.active_food = None

    def clear_butterfly(self) -> None:
        self._delete_prop(self.active_butterfly)
        self.active_butterfly = None

    def clear_yarn(self) -> None:
        self._delete_prop(self.active_yarn)
        self.active_yarn = None

    def clear_gift(self) -> None:
        self._delete_prop(self.active_gift)
        self.active_gift = None

    def clear_wand(self) -> None:
        self._delete_prop(self.active_wand)
        self.active_wand = None

    def clear_paper_plane(self) -> None:
        self._delete_prop(self.active_paper_plane)
        self.active_paper_plane = None

    def clear_bubble(self) -> None:
        self._delete_prop(self.active_bubble)
        self.active_bubble = None

    def clear_small_gift(self) -> None:
        self._delete_prop(self.active_small_gift)
        self.active_small_gift = None

    def clear_can(self) -> None:
        self._delete_prop(self.active_can)
        self.active_can = None

    def clear_bell_ball(self) -> None:
        self._delete_prop(self.active_bell_ball)
        self.active_bell_ball = None

    def clear_rain_cloud(self) -> None:
        self._delete_prop(self.active_rain_cloud)
        self.active_rain_cloud = None

    def shutdown(self) -> None:
        self._timer.stop()
        self.clear_food()
        self.clear_butterfly()
        self.clear_yarn()
        self.clear_gift()
        self.clear_wand()
        self.clear_paper_plane()
        self.clear_bubble()
        self.clear_small_gift()
        self.clear_can()
        self.clear_bell_ball()
        self.clear_rain_cloud()
        if self.playbar is not None:
            self.playbar.hide()
            self.playbar.deleteLater()
            self.playbar = None
        self.sensor.close()

    # ------------------------------------------------------------------
    # Main 60 FPS loop
    # ------------------------------------------------------------------
    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now

        self._anim_time += dt
        self.state_elapsed += dt
        if self._pet_cooldown > 0.0:
            self._pet_cooldown = max(0.0, self._pet_cooldown - dt)
        if self._pounce_cooldown > 0.0:
            self._pounce_cooldown = max(0.0, self._pounce_cooldown - dt)
        if self._type_emote_cooldown > 0.0:
            self._type_emote_cooldown = max(0.0, self._type_emote_cooldown - dt)
        if self._typing_join_cooldown > 0.0:
            self._typing_join_cooldown = max(0.0, self._typing_join_cooldown - dt)
        if self._tail_flick_cooldown > 0.0:
            self._tail_flick_cooldown = max(0.0, self._tail_flick_cooldown - dt)
        if self._chin_cooldown > 0.0:
            self._chin_cooldown = max(0.0, self._chin_cooldown - dt)
        if self._music_dance_cooldown > 0.0:
            self._music_dance_cooldown = max(0.0, self._music_dance_cooldown - dt)
        if self._clip_emote_cooldown > 0.0:
            self._clip_emote_cooldown = max(0.0, self._clip_emote_cooldown - dt)
        if self._break_remind_cooldown > 0.0:
            self._break_remind_cooldown = max(0.0, self._break_remind_cooldown - dt)
        if self._gesture_hop_cooldown > 0.0:
            self._gesture_hop_cooldown = max(0.0, self._gesture_hop_cooldown - dt)
        if self._dizzy_cooldown > 0.0:
            self._dizzy_cooldown = max(0.0, self._dizzy_cooldown - dt)
        if self._zigzag_cooldown > 0.0:
            self._zigzag_cooldown = max(0.0, self._zigzag_cooldown - dt)

        # Track how long the cursor has dwelled near the cat (avoids accidental gestures)
        cursor_pos = QCursor.pos()
        cursor_dist = math.hypot(
            cursor_pos.x() - self._center_screen_x(),
            cursor_pos.y() - (self.pos_y + self._sprite_rect().center().y()),
        )
        if cursor_dist <= 230.0:
            self._cursor_near_time = min(10.0, self._cursor_near_time + dt)
        else:
            self._cursor_near_time = max(0.0, self._cursor_near_time - dt * 2.5)
        if self._typing_trigger_count > 0:
            self._typing_trigger_decay += dt
            if self._typing_trigger_decay >= 2.5:
                self._typing_trigger_count = 0
                self._typing_trigger_decay = 0.0

        # Read-only desktop & activity snapshot (or injected test snapshot)
        if self._injected_snapshot is not None:
            snap = self._injected_snapshot
            self._injected_snapshot = None
        else:
            snap = self.sensor.poll(dt)
        self._last_snapshot = snap

        # Gentle stat decay
        self._stat_decay_timer += dt
        if self._stat_decay_timer >= 52.0:
            self._stat_decay_timer = 0.0
            self.fullness = max(10.0, self.fullness - 1.0)
            self.mood = max(15.0, self.mood - 1.0)

        # Emote bubble timers
        if self._bubble_timer > 0.0:
            self._bubble_age += dt
            self._bubble_timer = max(0.0, self._bubble_timer - dt)
            if self._bubble_timer == 0.0:
                self._bubble_text = ""
                self._bubble_icon = None

        # Meteor shower spawning
        if self._meteor_waves > 0:
            self._meteor_timer -= dt
            if self._meteor_timer <= 0.0:
                self._meteor_waves -= 1
                self._meteor_timer = self.rng.uniform(0.55, 0.95)
                self.particles.spawn_shooting_star(self._canvas_w, self._canvas_h)

        # Track perched window smoothly
        if self.state != PetState.DRAGGED and self.surface_mode == "window_top":
            self._sync_to_perched_window()

        # Real-time user activity sync (typing / mouse whirl / AFK)
        if self.activity_sync_enabled:
            self._handle_activity_sync(snap, dt)

        # Hover-petting snuggle & subtle head-top cursor attraction (never fights user!)
        self._update_hover_petting(dt, snap)

        # Occasional auto climb on active/visible window with room above its top edge
        passive_eligible_states = (
            PetState.IDLE,
            PetState.WALK,
            PetState.SIT,
            PetState.LOAF,
            PetState.GROOM,
            PetState.PERCH,
            PetState.READING,
            PetState.TEA_TIME,
            PetState.KNEAD,
            PetState.CATNIP,
            PetState.FISHBOWL,
            PetState.SKETCH,
        )
        if (
            self.window_perch_enabled
            and self.surface_mode == "taskbar"
            and self.active_food is None
            and self.active_wand is None
            and self.active_yarn is None
            and self.active_butterfly is None
            and self.active_gift is None
            and self.active_paper_plane is None
            and self.active_bubble is None
            and self.active_small_gift is None
            and self.active_can is None
            and self.active_bell_ball is None
            and self.active_rain_cloud is None
            and self.state in passive_eligible_states
            and snap.foreground is not None
            and snap.foreground.process_hint != "desktop"
            and snap.foreground.rect.width() >= 220
        ):
            self._window_visit_cooldown -= dt
            if self._window_visit_cooldown <= 0.0:
                self._window_visit_cooldown = self.rng.uniform(120.0, 210.0)
                self.attach_to_window(snap.foreground, user_initiated=False)

        # Auto random event director (ticks during ALL cozy non-busy states!)
        if (
            self.auto_events_enabled
            and not self.manual_wand_enabled
            and not self.play_mode_enabled
            and self.active_food is None
            and self.active_butterfly is None
            and self.active_yarn is None
            and self.active_gift is None
            and self.active_wand is None
            and self.active_paper_plane is None
            and self.active_bubble is None
            and self.active_small_gift is None
            and self.active_can is None
            and self.active_bell_ball is None
            and self.active_rain_cloud is None
            and self.state in passive_eligible_states
        ):
            self._event_cooldown -= dt
            if self._event_cooldown <= 0.0:
                self.trigger_random_event(None, user_initiated=False)

        # Blinking
        if self.state in (PetState.IDLE, PetState.SIT):
            self._blink_timer -= dt
            if self._blink_timer <= 0.0:
                if self._blinking:
                    self._blinking = False
                    self._blink_timer = self.rng.uniform(2.4, 5.2)
                else:
                    self._blinking = True
                    self._blink_timer = 0.14
        else:
            self._blinking = False

        # Cursor curiosity
        if self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH):
            cursor = QCursor.pos()
            dx = cursor.x() - self._center_screen_x()
            dy = cursor.y() - (self.pos_y + self._sprite_rect().center().y())
            if 48 < abs(dx) < 260 and abs(dy) < 280:
                if dx < -28:
                    self.facing_left = True
                elif dx > 28:
                    self.facing_left = False

        # Snowflakes
        if self.snow_enabled:
            self._snow_timer -= dt
            if self._snow_timer <= 0.0:
                self._snow_timer = self.rng.uniform(0.24, 0.44)
                self.particles.spawn_snow(self._canvas_w)

        # Step props
        if self.active_food is not None:
            self.active_food.step(dt)
        if self.active_butterfly is not None:
            self.active_butterfly.step(dt)
            if self.active_butterfly.finished:
                self.clear_butterfly()
        if self.active_yarn is not None:
            self.active_yarn.step(dt)
            if self.active_yarn.finished:
                self.clear_yarn()
        if self.active_gift is not None:
            self.active_gift.step(dt)
        if self.active_wand is not None:
            self.active_wand.step(dt)
            if self.active_wand.finished:
                self.clear_wand()
        if self.active_paper_plane is not None:
            self.active_paper_plane.step(dt)
            if self.active_paper_plane.finished:
                self.clear_paper_plane()
        if self.active_bubble is not None:
            self.active_bubble.step(dt)
            if self.active_bubble.finished:
                self.clear_bubble()
        if self.active_small_gift is not None:
            self.active_small_gift.step(dt)
            if self.active_small_gift.finished:
                self.clear_small_gift()
        if self.active_can is not None:
            self.active_can.step(dt)
            if self.active_can.finished:
                self.clear_can()
        if self.active_bell_ball is not None:
            self.active_bell_ball.step(dt)
            if self.active_bell_ball.finished:
                self.clear_bell_ball()
        if self.active_rain_cloud is not None:
            self.active_rain_cloud.follow_anchor(
                self._center_screen_x(), self.pos_y + self._sprite_rect().top()
            )
            self.active_rain_cloud.step(dt)
            if self.active_rain_cloud.finished:
                self.clear_rain_cloud()

        # Count only movement along the surface, after clamping at its edges.
        previous_x = self.pos_x
        self._update_state(dt)
        self._advance_gait(abs(self.pos_x - previous_x))

        # Squash & stretch spring
        spring = min(1.0, dt * 11.5)
        self.squash_x += (1.0 - self.squash_x) * spring
        self.squash_y += (1.0 - self.squash_y) * spring

        # Drag pendulum
        if self.state == PetState.DRAGGED:
            target_angle = max(-32.0, min(32.0, self._drag_vel_x * 0.032))
            self.pendulum_vel += (target_angle - self.pendulum_angle) * 44.0 * dt
            self.pendulum_vel *= max(0.0, 1.0 - 7.5 * dt)
            self.pendulum_angle += self.pendulum_vel * dt
            self._drag_vel_x *= max(0.0, 1.0 - 8.0 * dt)
            self._drag_vel_y *= max(0.0, 1.0 - 8.0 * dt)
            self._shake_energy = max(0.0, self._shake_energy - dt * 1.4)
        else:
            self.pendulum_angle *= max(0.0, 1.0 - 12.0 * dt)
            self.pendulum_vel = 0.0
            self._shake_energy = max(0.0, self._shake_energy - dt * 3.0)

        # Secondary lag & tilt for accessory
        target_lag_x = max(-5.0, min(5.0, -self.vx * 0.012))
        target_lag_y = max(-4.0, min(4.0, -self.vy * 0.008))
        target_acc_tilt = max(-8.0, min(8.0, -self.vx * 0.015))
        lag_spring = min(1.0, dt * 10.0)
        self.acc_lag_x += (target_lag_x - self.acc_lag_x) * lag_spring
        self.acc_lag_y += (target_lag_y - self.acc_lag_y) * lag_spring
        self.acc_tilt += (target_acc_tilt - self.acc_tilt) * lag_spring

        self.particles.update(dt)
        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def _update_hover_petting(self, dt: float, snap: ActivitySnapshot) -> None:
        if self._magnet_cooldown > 0.0:
            self._magnet_cooldown = max(0.0, self._magnet_cooldown - dt)

        def _relax_lean() -> None:
            spring = min(1.0, dt * 8.0)
            self._pet_lean_x += (0.0 - self._pet_lean_x) * spring
            self._pet_lean_y += (0.0 - self._pet_lean_y) * spring
            self._hover_snuggling = False
            self._hover_rest_time = 0.0
            self._hover_pet_dist = 0.0
            self._magnet_rem_x = 0.0
            self._magnet_rem_y = 0.0

        eligible_states = (
            PetState.IDLE,
            PetState.SIT,
            PetState.LOAF,
            PetState.PERCH,
            PetState.READING,
            PetState.TEA_TIME,
            PetState.KNEAD,
            PetState.CATNIP,
            PetState.FISHBOWL,
            PetState.SKETCH,
            PetState.HAPPY,
            PetState.CHIN_SCRATCH,
            PetState.SLEEP,
        )
        cur = QCursor.pos()
        cx, cy = int(cur.x()), int(cur.y())
        if (
            QGuiApplication.mouseButtons() != Qt.NoButton
            or self._dragging
            or self._press_pending
            or self.manual_wand_enabled
            or self.play_mode_enabled
            or self.state not in eligible_states
        ):
            self._last_hover_cursor = (cx, cy)
            _relax_lean()
            return

        if self._last_hover_cursor is None:
            self._last_hover_cursor = (cx, cy)
            mdx, mdy = 0.0, 0.0
        else:
            mdx = float(cx - self._last_hover_cursor[0])
            mdy = float(cy - self._last_hover_cursor[1])
        move_dist = math.hypot(mdx, mdy)

        head_x, head_y = self._head_crown_screen_pos()
        to_x = head_x - cx
        to_y = head_y - cy
        dist = math.hypot(to_x, to_y)

        # Anti-trap escape: pulling away or moving fast immediately releases attraction
        pulling_away = (
            move_dist > 3.0
            and dist > 4.0
            and ((mdx * to_x + mdy * to_y) / (move_dist * dist)) < -0.20
        )
        if snap.mouse_speed > 420.0 or pulling_away:
            self._magnet_cooldown = 1.6
            self._magnet_rem_x = 0.0
            self._magnet_rem_y = 0.0
            if dist > 56.0:
                self._last_hover_cursor = (cx, cy)
                _relax_lean()
                return
            # Inside crown zone: release magnet immediately, but allow cozy back-and-forth petting!
            magnet_blocked = True
        else:
            magnet_blocked = False

        # Subtle magnetic head-top attraction (free horizontal petting once on crown!)
        new_cx, new_cy = cx, cy
        if (
            self.head_magnet_enabled
            and not magnet_blocked
            and self._magnet_cooldown <= 0.0
            and snap.mouse_speed < 340.0
            and 12.0 < dist <= 62.0
        ):
            dot_to_head = (
                (mdx * to_x + mdy * to_y) / (move_dist * dist)
                if move_dist > 0.01 and dist > 0.01
                else 0.0
            )
            approaching = move_dist > 0.5 and dot_to_head > 0.1
            lingering = dist <= 48.0 and 0.3 < move_dist < 16.0
            if approaching or lingering:
                pull = min(1.0, dt * 8.0) * 0.22
                on_crown_band = abs(to_x) <= 26.0 and abs(to_y) <= 14.0
                if on_crown_band:
                    step_x = 0.0
                    step_y = to_y * pull if abs(to_y) > 5.0 else 0.0
                else:
                    step_x = to_x * pull
                    step_y = to_y * pull
                step_mag = math.hypot(step_x, step_y)
                if step_mag > 1.6:
                    scale_s = 1.6 / step_mag
                    step_x *= scale_s
                    step_y *= scale_s
                self._magnet_rem_x += step_x
                self._magnet_rem_y += step_y
                ix = int(self._magnet_rem_x)
                iy = int(self._magnet_rem_y)
                if ix != 0 or iy != 0:
                    self._magnet_rem_x -= ix
                    self._magnet_rem_y -= iy
                    new_cx = cx + ix
                    new_cy = cy + iy
                    QCursor.setPos(new_cx, new_cy)
                    # Recompute distance after gentle nudge
                    to_x = head_x - new_cx
                    to_y = head_y - new_cy
                    dist = math.hypot(to_x, to_y)

        self._last_hover_cursor = (new_cx, new_cy)

        # Cozy hover-petting snuggle & purring reactions
        if dist <= 56.0 and snap.mouse_speed < 420.0:
            spring = min(1.0, dt * 9.0)
            target_lx = max(-2.8, min(2.8, -to_x * 0.06))
            target_ly = -1.8
            self._pet_lean_x += (target_lx - self._pet_lean_x) * spring
            self._pet_lean_y += (target_ly - self._pet_lean_y) * spring

            if dist <= 38.0:
                self._hover_rest_time += dt
                if self._hover_rest_time >= 0.45:
                    self._hover_snuggling = True
                if self._hover_rest_time >= 1.2:
                    self._hover_heart_timer -= dt
                    if self._hover_heart_timer <= 0.0:
                        self._hover_heart_timer = 2.6
                        self.particles.spawn_heart(
                            self._canvas_w / 2.0, self._sprite_rect().top() + 4
                        )
            else:
                self._hover_snuggling = False
                self._hover_rest_time = max(0.0, self._hover_rest_time - dt * 1.5)

            if 0.5 < move_dist < 24.0:
                self._hover_pet_dist += move_dist
                if self._hover_pet_dist >= 115.0 and self._pet_cooldown <= 0.0:
                    self._hover_pet_dist = 0.0
                    self._pet_cooldown = 2.6
                    self.mood = min(100.0, self.mood + 8.0)
                    self.particles.spawn_heart(
                        self._canvas_w / 2.0, self._sprite_rect().top() + 4
                    )
                    if self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH):
                        self._enter_state(PetState.HAPPY, 1.9)
                        self._heart_timer = 0.5
                        if self.rng.random() < 0.55:
                            self.sounds.play("purr")
                        else:
                            self.sounds.play_random(MEOW_SOFT, cooldown=0.30, volume_scale=0.92)
                        self.emote(self.rng.choice(PET_EMOTES), 2.1)
                    elif self.state in (PetState.SLEEP, PetState.LOAF) and self.rng.random() < 0.35:
                        self._wake_from_rest(PetState.HAPPY, 1.8, user_initiated=True)
                    else:
                        # Gently purr in place without waking/interrupting READING/TEA_TIME/etc.
                        self.squash_x = 1.06
                        self.squash_y = 0.95
                        self.sounds.play("purr", cooldown=0.5, volume_scale=0.80)
        else:
            _relax_lean()

    def _sync_to_perched_window(self) -> None:
        if self.perched_hwnd is None:
            self._detach_surface()
            return
        win = self.sensor.get_window_by_hwnd(self.perched_hwnd)
        if win is None:
            self._detach_surface()
            if self.state not in (PetState.FALLING, PetState.POUNCE, PetState.TRICK):
                self._enter_state(PetState.FALLING, 1.0)
            return

        if self.surface_mode == "window_top":
            if win.rect.top() < 54:
                self._detach_surface()
                self._enter_state(PetState.FALLING, 1.0)
                return
            if self.state not in (PetState.POUNCE, PetState.FALLING, PetState.TRICK):
                self.pos_y = float(win.rect.top()) - self._feet_offset_from_top()
                self._clamp_x_to_surface()

    def _handle_activity_sync(self, snap: ActivitySnapshot, dt: float) -> None:
        calm_states = (
            PetState.IDLE,
            PetState.SIT,
            PetState.LOAF,
            PetState.PERCH,
            PetState.GROOM,
            PetState.WATCH_WHIRL,
            PetState.WALK,
            PetState.READING,
            PetState.TEA_TIME,
            PetState.KNEAD,
            PetState.CATNIP,
            PetState.FISHBOWL,
            PetState.SKETCH,
        )
        # 1. Responsive yet independent typing companion:
        #    Requires >= 2 key pulses within 2.5s, respects cooldown, ~72% chance to join!
        if snap.key_pulse:
            if self.state == PetState.TYPING:
                self._since_last_key = 0.0
                self._think_emoted = False
                self._type_paw ^= 1
                self._type_combo += 1
                self._type_stage = "slam" if (snap.typing_burst or self._type_combo >= 12) else "tap"
                if self._type_combo % 6 == 0:
                    if self._type_stage == "slam":
                        self.particles.spawn_music(
                            self._canvas_w / 2.0 + 18, self._sprite_rect().top() + 8
                        )
                    else:
                        self.particles.spawn_sparkle(
                            self._canvas_w / 2.0, self._sprite_rect().bottom() - 18, 3
                        )
            elif self.state in calm_states:
                self._typing_trigger_count += 1
                self._typing_trigger_decay = 0.0
                if self._typing_trigger_count >= 2 and self._typing_join_cooldown <= 0.0:
                    self._typing_trigger_count = 0
                    if self.rng.random() < 0.72:
                        self._start_typing_session()
                    else:
                        self._typing_join_cooldown = self.rng.uniform(7.0, 12.0)
                        if self.rng.random() < 0.35:
                            self.emote("(・ω・)", 1.5, style="thought")

        # 2. Mouse trajectory gesture reactions (require proximity + dwell time!)
        cursor = QCursor.pos()
        cursor_dist = math.hypot(
            cursor.x() - self._center_screen_x(),
            cursor.y() - (self.pos_y + self._sprite_rect().center().y()),
        )
        near_ready = (cursor_dist <= 230.0) and (self._cursor_near_time >= 0.8)

        if near_ready and self.state not in (
            PetState.DRAGGED,
            PetState.FALLING,
            PetState.TRICK,
            PetState.DIZZY,
            PetState.EATING,
        ):
            if snap.mouse_gesture == "circle" and self._dizzy_cooldown <= 0.0:
                self._dizzy_cooldown = 18.0
                self._enter_state(PetState.DIZZY, 2.6)
                self.sounds.play_random(MEOW_DIZZY, cooldown=0.25, volume_scale=1.08)
                self.emote("(@_@)", 2.3)
                return
            if (
                snap.mouse_gesture == "zigzag"
                and self._zigzag_cooldown <= 0.0
                and self.state in calm_states
            ):
                self._zigzag_cooldown = 10.0
                self._pounce_target = "none"
                self._pounce_target_x = float(cursor.x())
                self.facing_left = cursor.x() < self._center_screen_x()
                self._enter_state(PetState.CHASE, 2.8)
                self.sounds.play_random(MEOW_PLAY, cooldown=0.25, volume_scale=1.0)
                self.emote("(ΦωΦ)", 1.6)
                return
            if (
                snap.mouse_gesture == "vertical_bounce"
                and self._gesture_hop_cooldown <= 0.0
                and self.state in calm_states
            ):
                self._gesture_hop_cooldown = 8.0
                self.vx = 0.0
                self.vy = -245.0
                self.squash_x = 0.86
                self.squash_y = 1.16
                self._enter_state(PetState.FALLING, 0.8)
                self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 4)
                self.sounds.play("pop", cooldown=0.25)
                self.emote("(*^ω^*)", 1.6)
                return

        # 3. Anonymous clipboard copy/paste burst reaction (passive background -> silent!)
        if (
            snap.clipboard_burst
            and self._clip_emote_cooldown <= 0.0
            and self.state not in (PetState.DRAGGED, PetState.FALLING, PetState.SLEEP)
        ):
            self._clip_emote_cooldown = 18.0
            self.particles.spawn_emote_icon(
                self._canvas_w / 2.0 + 22,
                self._sprite_rect().top() + 8,
                self.sprite_cache.get_prop_pixmap("emote_scissors", 3),
            )
            self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 10, 4)
            self.emote("(=^･ω･^=)ﾉ", 2.0, style="thought")

        # 4. System audio / music vibe dancing (peak level only, no recording!)
        if (
            snap.music_playing
            and self._music_dance_cooldown <= 0.0
            and not self._is_late_night()
            and self.state in (PetState.IDLE, PetState.SIT, PetState.LOAF, PetState.PERCH)
            and self.active_food is None
            and self.active_wand is None
        ):
            self.vx = 0.0
            self._music_note_timer = 0.25
            self._music_stop_timer = 0.0
            self._music_dance_cooldown = 120.0
            self._enter_state(PetState.MUSIC_DANCE, self.rng.uniform(45.0, 90.0))
            self.emote("(ﾉ´ヮ`)ﾉ*:･ﾟ ♪", 2.6)
        elif self.state == PetState.MUSIC_DANCE:
            if snap.music_playing:
                self._music_stop_timer = 0.0
            else:
                self._music_stop_timer += dt
                if self._music_stop_timer > 3.5:
                    self._pick_next_idle_state()

        # 5. 45-minute continuous active usage stretch / hydration break reminder
        if (
            snap.active_minutes >= 45.0
            and self._break_remind_cooldown <= 0.0
            and self.state in calm_states
            and self.active_food is None
            and self.active_wand is None
            and self.active_paper_plane is None
        ):
            self.trigger_break_reminder()
            return

        # 6. Frantic mouse whirl near cat -> fascinated watch -> dizzy!
        if (
            near_ready
            and self._dizzy_cooldown <= 0.0
            and snap.mouse_whirl > 0.82
        ):
            if self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH, PetState.GROOM, PetState.WATCH_WHIRL):
                self._whirl_sustain += dt
                if self.state != PetState.WATCH_WHIRL:
                    self.vx = 0.0
                    self._enter_state(PetState.WATCH_WHIRL, 1.5)
                    self.emote("(°◇°;)", 1.5)
                else:
                    self.state_timer = 1.1
                self.facing_left = cursor.x() < self._center_screen_x()
                if self._whirl_sustain > 2.2:
                    self._whirl_sustain = 0.0
                    self._dizzy_cooldown = 18.0
                    self._enter_state(PetState.DIZZY, 2.6)
                    self.sounds.play_random(MEOW_DIZZY, cooldown=0.25, volume_scale=1.08)
                    self.emote("(@_@)", 2.3)
        else:
            self._whirl_sustain = max(0.0, self._whirl_sustain - dt * 1.1)

        # 7. AFK idle nap sync (> 55s idle)
        if (
            snap.idle_seconds > 55.0
            and self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH, PetState.GROOM)
        ):
            self._chain_nap = True
            self._enter_state(PetState.YAWN, 1.55)
            self.emote("(u_u)", 2.2, style="thought")

    def _update_state(self, dt: float) -> None:
        floor_y = self._current_floor_y()
        min_x, max_x = self._current_bounds_x()
        avail = _available_geometry()

        if self.active_food is not None and self.state in (
            PetState.IDLE,
            PetState.WALK,
            PetState.SIT,
            PetState.GROOM,
            PetState.PERCH,
            PetState.TYPING,
            PetState.CHASE,
            PetState.BOX,
        ):
            self._enter_state(PetState.WALK_TO_FOOD, 8.0)

        if self.state == PetState.DRAGGED:
            self._sweat_timer -= dt
            if self._sweat_timer <= 0.0:
                self._sweat_timer = 0.52
                self.particles.spawn_sweat(
                    self._canvas_w / 2.0 + self.rng.choice([-24, 24]),
                    self._sprite_rect().top() + 18,
                )
            return

        if self.state == PetState.FALLING:
            prev_feet_y = self.pos_y + self._feet_offset_from_top()
            floor_now = self._taskbar_window_y()

            # Occasional parachute deployment when falling from high without wild spin
            if (
                not self._parachute_open
                and not self._parachute_checked
                and self.vy > 140.0
                and abs(self._fall_spin_speed) < 120.0
                and (floor_now - self.pos_y) > 210.0
            ):
                self._parachute_checked = True
                if self.rng.random() < 0.38:
                    self._parachute_open = True
                    self._fall_spin_speed = 0.0
                    self.spin_angle = 0.0
                    self.emote("(=^･ω･^=) ♪", 2.4)

            if self._parachute_open:
                # Gentle swaying parachute float-down
                self.vy += (82.0 - self.vy) * min(1.0, dt * 6.0)
                target_vx = math.sin(self._anim_time * 2.6) * 42.0
                self.vx += (target_vx - self.vx) * min(1.0, dt * 3.5)
                self.pendulum_angle = math.sin(self._anim_time * 2.6) * 12.0
                self.pos_x += self.vx * dt
                self.pos_y += self.vy * dt
            else:
                self.vy += 1650.0 * dt
                self.pos_x += self.vx * dt
                self.pos_y += self.vy * dt
                if abs(self._fall_spin_speed) > 10.0:
                    self.spin_angle += self._fall_spin_speed * dt
                    self._fall_spin_speed *= max(0.0, 1.0 - 0.55 * dt)

            new_feet_y = self.pos_y + self._feet_offset_from_top()

            # Check landing on any visible window top edge!
            if self.vy > 0.0 and self.window_perch_enabled:
                cx = self._center_screen_x()
                for win in self._last_snapshot.visible_windows:
                    wy = float(win.rect.top())
                    if wy >= 58.0 and prev_feet_y <= wy + 8.0 and new_feet_y >= wy:
                        if win.rect.left() + 18 <= cx <= win.rect.right() - 18:
                            was_chute = self._parachute_open
                            self._parachute_open = False
                            self._parachute_checked = False
                            self._fall_spin_speed = 0.0
                            self.spin_angle = 0.0
                            self.pendulum_angle = 0.0
                            self._thrown_by_user = False
                            self.surface_mode = "window_top"
                            self.perched_hwnd = win.hwnd
                            self.pinned_pos = None
                            self.pos_y = wy - self._feet_offset_from_top()
                            self.vy = 0.0
                            self.vx = 0.0
                            self.squash_x = 1.12 if was_chute else 1.24
                            self.squash_y = 0.90 if was_chute else 0.78
                            if was_chute:
                                self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 6)
                            else:
                                self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -1, 2)
                                self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, 1, 2)
                            self._enter_state(PetState.PERCH, self.rng.uniform(7.0, 14.0))
                            self.emote("|ω･)ﾉ", 1.8)
                            return

            # Bounce off screen left/right walls
            half_diff = (self._canvas_w - self._sprite_px) / 2.0
            scr_min_x = float(avail.left()) - half_diff
            scr_max_x = float(avail.right()) - (self._canvas_w + self._sprite_px) / 2.0
            wall_hit = False
            bounced_wall = False
            if self.pos_x < scr_min_x:
                self.pos_x = scr_min_x
                wall_hit = abs(self.vx) > 900.0
                bounced_wall = abs(self.vx) > 80.0
                self.vx = abs(self.vx) * 0.65
                self.facing_left = False
                self.squash_x = 0.78
                self.squash_y = 1.24
                if abs(self._fall_spin_speed) > 10.0:
                    self._fall_spin_speed = -self._fall_spin_speed * 0.85
            elif self.pos_x > scr_max_x:
                self.pos_x = scr_max_x
                wall_hit = abs(self.vx) > 900.0
                bounced_wall = abs(self.vx) > 80.0
                self.vx = -abs(self.vx) * 0.65
                self.facing_left = True
                self.squash_x = 0.78
                self.squash_y = 1.24
                if abs(self._fall_spin_speed) > 10.0:
                    self._fall_spin_speed = -self._fall_spin_speed * 0.85
            if bounced_wall and self._thrown_by_user:
                self.sounds.play_random(MEOW_BONK, cooldown=0.16, volume_scale=1.08)
            if wall_hit:
                self._shake_energy = max(self._shake_energy, 3.6)

            if self.pos_y < avail.top() - 20:
                self.pos_y = float(avail.top() - 20)
                if abs(self.vy) > 100.0 and self._thrown_by_user:
                    self.sounds.play_random(MEOW_BONK, cooldown=0.16, volume_scale=1.05)
                self.vy = abs(self.vy) * 0.4

            taskbar_y = self._taskbar_window_y()
            if self.pos_y >= taskbar_y:
                was_chute = self._parachute_open
                was_thrown = self._thrown_by_user
                self._thrown_by_user = False
                spun_hard = abs(self._fall_spin_speed) > 420.0
                self._parachute_open = False
                self._parachute_checked = False
                self._fall_spin_speed = 0.0
                self.spin_angle = 0.0
                self.pendulum_angle = 0.0
                self._detach_surface()
                self.pos_y = taskbar_y
                impact = abs(self.vy)
                self.vy = 0.0
                self.vx = 0.0
                self.squash_x = 1.12 if was_chute else 1.24
                self.squash_y = 0.90 if was_chute else 0.78
                if spun_hard:
                    self._shake_energy = max(self._shake_energy, 3.4)
                if was_chute:
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().center().y(), 7)
                else:
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -1, 3)
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, 1, 3)
                if self._shake_energy >= 3.2 and not was_chute:
                    self._shake_energy = 0.0
                    self.particles.spawn_emote_icon(
                        self._canvas_w / 2.0 + 24,
                        self._sprite_rect().top() + 8,
                        self.sprite_cache.get_prop_pixmap("emote_anger", 3),
                    )
                    if was_thrown:
                        self.sounds.play_random(MEOW_DIZZY, cooldown=0.25, volume_scale=1.08)
                    self._enter_state(PetState.DIZZY, 2.7)
                    self.emote("(@_@)", 2.5)
                else:
                    if impact > 900.0 and not was_chute:
                        if was_thrown:
                            self.sounds.play_random(MEOW_BONK, cooldown=0.18, volume_scale=1.0)
                        self.emote("(;° ロ°)", 1.8)
                    self._enter_state(PetState.IDLE, 1.6)
            return

        if self.state == PetState.TYPING:
            self._since_last_key += dt
            self._type_session_time += dt
            if 0.65 < self._since_last_key < 2.6:
                self._type_stage = "think"
                if not self._think_emoted:
                    self._think_emoted = True
                    self.emote("...", 1.6, style="thought")
            if self._since_last_key >= 2.6 or self._type_session_time >= 20.0:
                combo = self._type_combo
                self._type_combo = 0
                self._typing_join_cooldown = self.rng.uniform(14.0, 24.0)
                if combo >= 14:
                    self.mood = min(100.0, self.mood + 8.0)
                    self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top())
                    self._enter_state(PetState.HAPPY, 1.8)
                    self.emote("(๑˃̵ᴗ˂̵)و", 2.0)
                elif self.surface_mode in ("window_top", "pinned"):
                    self._enter_state(PetState.PERCH, self.rng.uniform(5.0, 10.0))
                else:
                    self._pick_next_idle_state()
            return

        if self.state == PetState.LOAF:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._wake_from_rest(PetState.IDLE, 45.0, user_initiated=False)
            return

        if self.state == PetState.READING:
            self.state_timer -= dt
            self._page_sparkle_timer -= dt
            if self._page_sparkle_timer <= 0.0:
                self._page_sparkle_timer = self.rng.uniform(2.0, 3.4)
                self.particles.spawn_sparkle(
                    self._canvas_w / 2.0 + (16 if not self.facing_left else -16),
                    self._sprite_rect().bottom() - 16,
                    2,
                )
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.TEA_TIME:
            self.state_timer -= dt
            self._steam_timer -= dt
            if self._steam_timer <= 0.0:
                self._steam_timer = 0.38
                cup_dx = 34 if not self.facing_left else -34
                self.particles.spawn_steam(
                    self._canvas_w / 2.0 + cup_dx,
                    self._sprite_rect().bottom() - 28,
                )
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.WATCH_WHIRL:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._enter_state(PetState.IDLE, 2.0)
            return

        if self.state == PetState.PERCH:
            if self.surface_mode == "pinned":
                return  # Stay happily perched on the desktop icon until dragged or moved!
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.DIZZY:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._enter_state(PetState.IDLE, 2.0)
                self.emote("(・ω・)", 1.6)
            return

        if self.state == PetState.POUNCE_PREP:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                dx = self._pounce_target_x - self._center_screen_x()
                dir_sign = -1.0 if dx < 0 else 1.0
                self.facing_left = dir_sign < 0
                if self._pounce_target == "butterfly":
                    self.vx = max(-240.0, min(240.0, dx * 2.1))
                    self.vy = -460.0
                else:
                    self.vx = max(-260.0, min(260.0, dx * 2.0))
                    self.vy = -370.0
                self.squash_x = 0.84
                self.squash_y = 1.2
                self.particles.spawn_dust(
                    self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -dir_sign, 3
                )
                self._enter_state(PetState.POUNCE, 1.4)
            return

        if self.state == PetState.POUNCE:
            self.vy += 1550.0 * dt
            self.pos_x += self.vx * dt
            self.pos_y += self.vy * dt
            self._clamp_x_to_surface()

            if self.active_butterfly is not None and self._pounce_target == "butterfly":
                cat_cy = self.pos_y + self._sprite_rect().center().y()
                if math.hypot(
                    self.active_butterfly.screen_x - self._center_screen_x(),
                    self.active_butterfly.screen_y - cat_cy,
                ) < 68.0:
                    self.active_butterfly.startle()
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 8)
                    self.mood = min(100.0, self.mood + 10.0)
                    self.emote("(*≧∀≦*)!", 2.0)

            if self.active_wand is not None and self._pounce_target == "wand":
                cat_cy = self.pos_y + self._sprite_rect().center().y()
                if math.hypot(
                    self.active_wand.feather_screen_x - self._center_screen_x(),
                    self.active_wand.feather_screen_y - cat_cy,
                ) < 72.0:
                    dir_s = -1.0 if self.facing_left else 1.0
                    self.active_wand.bat_feather(dir_s)
                    self._wand_swats += 1
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 7)
                    self.mood = min(100.0, self.mood + 6.0)
                    if self.manual_wand_enabled or self._toy_sound_active:
                        self.sounds.play("pop")
                    self.emote("(≧◡≦) ♪", 1.5)

            if self.active_paper_plane is not None and self._pounce_target == "plane":
                cat_cy = self.pos_y + self._sprite_rect().center().y()
                if math.hypot(
                    self.active_paper_plane.screen_x - self._center_screen_x(),
                    self.active_paper_plane.screen_y - cat_cy,
                ) < 88.0:
                    dir_s = -1.0 if self.facing_left else 1.0
                    self.active_paper_plane.bat(dir_s * self.rng.uniform(250, 340), self.rng.uniform(-210, -135))
                    self._plane_bats_left -= 1
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 7)
                    self.mood = min(100.0, self.mood + 5.0)
                    if self._toy_sound_active:
                        self.sounds.play("pop")
                    self.emote("ヽ(>∀<☆)ノ", 1.5)

            if self.active_bubble is not None and self._pounce_target == "bubble":
                cat_cy = self.pos_y + self._sprite_rect().center().y()
                if math.hypot(
                    self.active_bubble.screen_x - self._center_screen_x(),
                    self.active_bubble.screen_y - cat_cy,
                ) < 76.0:
                    self.active_bubble.pop()
                    self.clear_bubble()
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 9)
                    self.mood = min(100.0, self.mood + 8.0)
                    if self._toy_sound_active:
                        self.sounds.play("pop")
                    self.emote("(*≧∀≦*) ✧", 2.0)

            if self.pos_y >= floor_y and self.vy >= 0.0:
                self.pos_y = floor_y
                self.vy = 0.0
                self.vx = 0.0
                self.squash_x = 1.24
                self.squash_y = 0.78
                self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -1, 2)
                self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, 1, 2)
                if self._pounce_target == "butterfly" and self.active_butterfly is not None:
                    self._enter_state(PetState.CHASE_BUTTERFLY, 8.0)
                elif self._pounce_target == "wand" and self.active_wand is not None:
                    self._enter_state(PetState.PLAY_WAND, 9999.0 if self.manual_wand_enabled else 8.0)
                elif self._pounce_target == "plane" and self.active_paper_plane is not None and self._plane_bats_left > 0:
                    self._enter_state(PetState.CHASE_PLANE, 10.0)
                elif self._pounce_target == "bubble" and self.active_bubble is not None:
                    self._enter_state(PetState.CHASE_BUBBLE, 10.0)
                else:
                    self._enter_state(PetState.IDLE, 45.0)
            return

        if self.state == PetState.TRICK:
            if self._trick_kind == "flip":
                self.vy += 1550.0 * dt
                self.pos_x += self.vx * dt
                self.pos_y += self.vy * dt
                self.spin_angle += self._trick_dir * 640.0 * dt
                if self.pos_x <= min_x or self.pos_x >= max_x:
                    self.vx = -self.vx
                    self._clamp_x_to_surface()
                if self.pos_y >= floor_y and self.vy >= 0:
                    self.pos_y = floor_y
                    self.vy = 0.0
                    self.vx = 0.0
                    self.spin_angle = 0.0
                    self.squash_x = 1.24
                    self.squash_y = 0.78
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -1, 3)
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, 1, 3)
                    self._enter_state(PetState.HAPPY, 1.3)
            else:
                self.state_timer -= dt
                self.pos_x += self.vx * dt
                if self.pos_x <= min_x:
                    self.pos_x = min_x
                    self.vx = abs(self.vx)
                    self.facing_left = False
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, 1, 3)
                elif self.pos_x >= max_x:
                    self.pos_x = max_x
                    self.vx = -abs(self.vx)
                    self.facing_left = True
                    self.particles.spawn_dust(self._canvas_w / 2.0, self._sprite_rect().bottom() - 2, -1, 3)
                self._dust_timer -= dt
                if self._dust_timer <= 0.0:
                    self._dust_timer = 0.08
                    self.particles.spawn_dust(
                        self._canvas_w / 2.0,
                        self._sprite_rect().bottom() - 2,
                        1.0 if self.facing_left else -1.0,
                        1,
                    )
                if self.state_timer <= 0.0:
                    self._after_energetic_burst()
            return

        if self.state == PetState.PLAY_YARN:
            if self.active_yarn is None:
                self._enter_state(PetState.IDLE, 1.8)
                return
            dx = self.active_yarn.screen_x - self._center_screen_x()
            if abs(dx) > 42.0:
                speed = 230.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
                self._dust_timer -= dt
                if self._dust_timer <= 0.0:
                    self._dust_timer = 0.13
                    self.particles.spawn_dust(
                        self._canvas_w / 2.0,
                        self._sprite_rect().bottom() - 2,
                        1.0 if self.facing_left else -1.0,
                        1,
                    )
            else:
                bat_dir = -1.0 if self.facing_left else 1.0
                if self.pos_x < min_x + 120:
                    bat_dir = 1.0
                elif self.pos_x > max_x - 120:
                    bat_dir = -1.0
                self.active_yarn.bat(
                    bat_dir * self.rng.uniform(320, 460),
                    self.rng.uniform(-320, -220),
                )
                self.particles.spawn_sparkle(
                    self._canvas_w / 2.0 + bat_dir * 26,
                    self._sprite_rect().bottom() - 20,
                    4,
                )
                self.mood = min(100.0, self.mood + 3.0)
                self._yarn_bats_left -= 1
                if self._yarn_bats_left <= 0:
                    self.emote("(≧◡≦) ♪", 2.2)
                    self._enter_state(PetState.HAPPY, 1.6)
                else:
                    self.emote("(ﾉ≧∀≦)ﾉ", 1.1)
            return

        if self.state == PetState.CHASE_BUTTERFLY:
            if self.active_butterfly is None:
                self._enter_state(PetState.IDLE, 1.8)
                return
            dx = self.active_butterfly.screen_x - self._center_screen_x()
            if abs(dx) > 52.0:
                speed = 195.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
            else:
                self.vx = 0.0
                if self._pounce_cooldown <= 0.0:
                    self._pounce_cooldown = 2.4
                    self._pounce_target = "butterfly"
                    self._pounce_target_x = self.active_butterfly.screen_x
                    self._enter_state(PetState.POUNCE_PREP, 0.54)
            return

        if self.state == PetState.CHASE_PLANE:
            if self.active_paper_plane is None:
                self._enter_state(PetState.IDLE, 45.0)
                return
            dx = self.active_paper_plane.screen_x - self._center_screen_x()
            if abs(dx) > 58.0:
                speed = 235.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
            else:
                self.vx = 0.0
                self.facing_left = dx < 0
                if self._pounce_cooldown <= 0.0:
                    self._pounce_cooldown = 1.8
                    self._pounce_target = "plane"
                    self._pounce_target_x = self.active_paper_plane.screen_x
                    self._enter_state(PetState.POUNCE_PREP, 0.36)
            return

        if self.state == PetState.CHASE_BUBBLE:
            if self.active_bubble is None:
                self._enter_state(PetState.IDLE, 45.0)
                return
            dx = self.active_bubble.screen_x - self._center_screen_x()
            if abs(dx) > 48.0:
                speed = 180.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
            else:
                self.vx = 0.0
                self.facing_left = dx < 0
                if self._pounce_cooldown <= 0.0:
                    self._pounce_cooldown = 1.9
                    self._pounce_target = "bubble"
                    self._pounce_target_x = self.active_bubble.screen_x
                    self._enter_state(PetState.POUNCE_PREP, 0.36)
            return

        if self.state == PetState.KNEAD:
            self.state_timer -= dt
            self._knead_heart_timer -= dt
            if self._knead_heart_timer <= 0.0:
                self._knead_heart_timer = 3.2
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 8)
            if self.state_timer <= 0.0:
                if self.rng.random() < 0.40:
                    self._use_cushion = True
                    if self.rng.random() < 0.55:
                        self._enter_state(PetState.LOAF, self.rng.uniform(90.0, 180.0))
                        self.emote("(u_u)", 2.0, style="thought")
                    else:
                        self._enter_state(PetState.SLEEP, self.rng.uniform(150.0, 260.0))
                        self.emote("(－ω－) zzZ", 2.2, style="thought")
                else:
                    self._use_cushion = False
                    self._pick_next_idle_state()
            return

        if self.state == PetState.CATNIP:
            self.state_timer -= dt
            self._catnip_sparkle_timer -= dt
            if self._catnip_sparkle_timer <= 0.0:
                self._catnip_sparkle_timer = self.rng.uniform(3.2, 5.2)
                self.particles.spawn_sparkle(
                    self._canvas_w / 2.0 + (32 if not self.facing_left else -32),
                    self._sprite_rect().bottom() - 22,
                    2,
                )
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.FISHBOWL:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.SKETCH:
            self.state_timer -= dt
            self._page_sparkle_timer -= dt
            if self._page_sparkle_timer <= 0.0:
                self._page_sparkle_timer = self.rng.uniform(2.8, 4.4)
                self.particles.spawn_sparkle(
                    self._canvas_w / 2.0 + (12 if not self.facing_left else -12),
                    self._sprite_rect().bottom() - 16,
                    2,
                )
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.TAIL_CHASE:
            self.state_timer -= dt
            # True 4-frame 360° spin (never mirror horizontally so 0°->90°->180°->270° is crisp!)
            self.facing_left = False
            self.vx = math.cos(self.state_elapsed * 5.2) * 95.0
            self.pos_x += self.vx * dt
            self._clamp_x_to_surface()

            self._dust_timer -= dt
            if self._dust_timer <= 0.0:
                self._dust_timer = 0.35
                self.particles.spawn_dust(
                    self._canvas_w / 2.0,
                    self._sprite_rect().bottom() - 2,
                    -1.0 if self.vx >= 0 else 1.0,
                    1,
                )

            if self.state_timer <= 0.0:
                self._after_energetic_burst()
            return

        if self.state == PetState.OFFER_GIFT:
            self.state_timer -= dt
            if self.active_small_gift is None or self.state_timer <= 0.0:
                self.clear_small_gift()
                self._pick_next_idle_state()
            return

        if self.state == PetState.HIGH_FIVE:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.emote("(・ω・)", 1.6, style="thought")
                self._pick_next_idle_state()
            return

        if self.state == PetState.TOAST_TEA:
            self.state_timer -= dt
            self._steam_timer -= dt
            if self._steam_timer <= 0.0:
                self._steam_timer = 0.36
                cup_dx = 34 if not self.facing_left else -34
                self.particles.spawn_steam(
                    self._canvas_w / 2.0 + cup_dx,
                    self._sprite_rect().bottom() - 28,
                )
            if self.state_timer <= 0.0:
                self._enter_state(PetState.TEA_TIME, self.rng.uniform(60.0, 120.0))
            return

        if self.state == PetState.INSPECT_CAN:
            self.state_timer -= dt
            if self.active_can is None or self.state_timer <= 0.0:
                self.clear_can()
                self._pick_next_idle_state()
            return

        if self.state == PetState.FETCH_BALL:
            self.state_timer -= dt
            if self.active_bell_ball is None:
                self._after_energetic_burst()
                return
            if self._fetch_phase == "chase":
                dx = self.active_bell_ball.screen_x - self._center_screen_x()
                if abs(dx) > 38.0:
                    speed = 255.0
                    self.facing_left = dx < 0
                    self.vx = -speed if self.facing_left else speed
                    self.pos_x += self.vx * dt
                    self._clamp_x_to_surface()
                    self._dust_timer -= dt
                    if self._dust_timer <= 0.0:
                        self._dust_timer = 0.12
                        self.particles.spawn_dust(
                            self._canvas_w / 2.0,
                            self._sprite_rect().bottom() - 2,
                            1.0 if self.facing_left else -1.0,
                            1,
                        )
                else:
                    self.vx = 0.0
                    self._fetch_phase = "return"
                    if self._toy_sound_active:
                        self.sounds.play("pop", cooldown=0.18, volume_scale=0.92)
                    self.emote("(๑˃̵ᴗ˂̵)و", 1.2)
            elif self._fetch_phase == "return":
                dx = self._fetch_return_x - self._center_screen_x()
                mouth_x = self._center_screen_x() + (-26 if self.facing_left else 26)
                mouth_y = self.pos_y + self._sprite_rect().bottom() - 24
                self.active_bell_ball.follow_cat_mouth(mouth_x, mouth_y)
                if abs(dx) > 32.0:
                    speed = 215.0
                    self.facing_left = dx < 0
                    self.vx = -speed if self.facing_left else speed
                    self.pos_x += self.vx * dt
                    self._clamp_x_to_surface()
                else:
                    self.vx = 0.0
                    self.active_bell_ball.drop_at(self._fetch_return_x)
                    self._fetch_phase = "wait"
                    self.mood = min(100.0, self.mood + 15.0)
                    self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 4)
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top() + 12, 6)
                    if self._toy_sound_active:
                        self.sounds.play("chime")
                        self.sounds.play_random(MEOW_SOFT, cooldown=0.22, volume_scale=0.95)
                    self.emote("(≧◡≦) ♪", 2.2)
            else:
                self.vx = 0.0
                if self.state_timer <= 0.0:
                    self.clear_bell_ball()
                    self._after_energetic_burst()
                    return
            if self.state_timer <= 0.0 and self._fetch_phase != "return":
                self.clear_bell_ball()
                self._after_energetic_burst()
            return

        if self.state == PetState.RAIN_SHELTER:
            self.state_timer -= dt
            if self.active_rain_cloud is None or self.state_timer <= 0.0:
                self.clear_rain_cloud()
                self.squash_x = 1.08
                self.squash_y = 0.93
                self._pick_next_idle_state()
            return

        if self.state == PetState.CHIN_SCRATCH:
            self.state_timer -= dt
            self._heart_timer -= dt
            if self._heart_timer <= 0.0:
                self._heart_timer = 0.52
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 6)
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.MUSIC_DANCE:
            self.state_timer -= dt
            self._music_note_timer -= dt
            if self._music_note_timer <= 0.0:
                self._music_note_timer = 1.05
                self.particles.spawn_music(
                    self._canvas_w / 2.0 + self.rng.choice([-18, 18]),
                    self._sprite_rect().top() + 6,
                )
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        if self.state == PetState.PLAY_WAND:
            if self.active_wand is None:
                self._enter_state(PetState.IDLE, 1.8)
                self.emote("(・ω・)?", 1.8, style="thought")
                return
            dx = self.active_wand.feather_screen_x - self._center_screen_x()
            if abs(dx) > 54.0:
                speed = 250.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
                self._dust_timer -= dt
                if self._dust_timer <= 0.0:
                    self._dust_timer = 0.12
                    self.particles.spawn_dust(
                        self._canvas_w / 2.0,
                        self._sprite_rect().bottom() - 2,
                        1.0 if self.facing_left else -1.0,
                        1,
                    )
            else:
                self.vx = 0.0
                self.facing_left = dx < 0
                if self._pounce_cooldown <= 0.0:
                    self._pounce_cooldown = 1.9
                    self._pounce_target = "wand"
                    self._pounce_target_x = self.active_wand.feather_screen_x
                    self._enter_state(PetState.POUNCE_PREP, 0.44)
            return

        if self.state == PetState.WALK_TO_GIFT:
            if self.active_gift is None:
                self._enter_state(PetState.IDLE, 1.5)
                return
            dx = self.active_gift.screen_x - self._center_screen_x()
            if abs(dx) > 38.0:
                speed = 220.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
            else:
                self.vx = 0.0
                if self.active_gift.landed:
                    self.active_gift.open_gift()
                    self.clear_gift()
                    self.fullness = min(100.0, self.fullness + 20.0)
                    self.mood = min(100.0, self.mood + 22.0)
                    self.particles.spawn_confetti(self._canvas_w / 2.0, self._sprite_rect().top() + 20, 22)
                    self.particles.spawn_sparkle(self._canvas_w / 2.0, self._sprite_rect().top(), 8)
                    self.emote(self.rng.choice(GIFT_EMOTES), 3.0)
                    self._enter_state(PetState.HAPPY, 2.2)
            return

        if self.state == PetState.WALK_TO_FOOD:
            if self.active_food is None:
                self._enter_state(PetState.IDLE, 1.5)
                return
            dx = self.active_food.screen_x - self._center_screen_x()
            if abs(dx) > 32.0:
                speed = 215.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
                self._dust_timer -= dt
                if self._dust_timer <= 0.0:
                    self._dust_timer = 0.14
                    self.particles.spawn_dust(
                        self._canvas_w / 2.0,
                        self._sprite_rect().bottom() - 2,
                        1.0 if self.facing_left else -1.0,
                        1,
                    )
            else:
                self.vx = 0.0
                if self.active_food.landed:
                    self._enter_state(PetState.EATING, 2.7)
                    self._eat_bite_timer = 0.6
                    self.emote(self.rng.choice(EAT_EMOTES), 2.4)
            return

        if self.state == PetState.EATING:
            self.state_timer -= dt
            self._eat_bite_timer -= dt
            if self._eat_bite_timer <= 0.0:
                self._eat_bite_timer = 0.78
                food_type = self.active_food.food_type if self.active_food else "fish"
                mouth_x = self._canvas_w / 2.0 + (-22 if self.facing_left else 22)
                mouth_y = self._sprite_rect().bottom() - 20
                self.particles.spawn_crumb(mouth_x, mouth_y, food_type, 5)
                if self.active_food is not None and self.active_food.take_bite():
                    self.clear_food()
                    self.fullness = min(100.0, self.fullness + 25.0)
                    self.mood = min(100.0, self.mood + 15.0)
                    self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top())
                    self.sounds.play_random(MEOW_SOFT, cooldown=0.30, volume_scale=0.92)
                    self._after_meal_transition()
                    return
            if self.state_timer <= 0.0:
                self.clear_food()
                self.clear_can()
                self.fullness = min(100.0, self.fullness + 25.0)
                self.mood = min(100.0, self.mood + 15.0)
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top())
                self.sounds.play_random(MEOW_SOFT, cooldown=0.30, volume_scale=0.92)
                self._after_meal_transition()
            return

        if self.state == PetState.GROOM:
            self.state_timer -= dt
            self._music_timer -= dt
            if self._music_timer <= 0.0:
                self._music_timer = 1.4
                self.particles.spawn_music(self._canvas_w / 2.0 + 14, self._sprite_rect().top() + 10)
            if self.state_timer <= 0.0:
                self.mood = min(100.0, self.mood + 3.0)
                self._pick_next_idle_state()
            return

        if self.state == PetState.STRETCH:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                if self._post_stretch_state is not None:
                    next_st = self._post_stretch_state
                    next_dur = self._post_stretch_duration
                    self._post_stretch_state = None
                    self._post_stretch_duration = 0.0
                    self._enter_state(next_st, next_dur)
                elif self._break_chain_tea:
                    self._break_chain_tea = False
                    self._steam_timer = 0.15
                    self._enter_state(PetState.TEA_TIME, 120.0)
                    self.emote("(*¯︶¯*) ☕", 3.0, style="thought")
                elif self._chain_nap or self.rng.random() < 0.55:
                    self._enter_state(PetState.YAWN, 1.55)
                    self.emote("(´〜｀*)", 1.8, style="thought")
                else:
                    self._pick_next_idle_state()
            return

        if self.state == PetState.YAWN:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                if self._chain_nap or self.rng.random() < 0.6:
                    self._chain_nap = False
                    self._enter_state(PetState.SLEEP, self.rng.uniform(180.0, 360.0))
                    self.emote("(－ω－) zzZ", 2.2, style="thought")
                else:
                    self._pick_next_idle_state()
            return

        if self.state == PetState.BOX:
            self.state_timer -= dt
            self._box_wiggle_timer -= dt
            if self._box_wiggle_timer <= 0.0:
                self._box_wiggle_timer = self.rng.uniform(2.2, 3.6)
                self.squash_x = 1.07
                self.squash_y = 0.94
            if self.state_timer <= 0.0:
                self._box_hovering = False
                self.vy = -260.0
                self.vx = 0.0
                self._enter_state(PetState.FALLING, 1.0)
                self.emote("(=^･ω･^=)", 1.8)
            return

        if self.state == PetState.HAPPY:
            self.state_timer -= dt
            self._heart_timer -= dt
            if self._heart_timer <= 0.0:
                self._heart_timer = 0.45
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 8)
            if self.state_timer <= 0.0:
                self._enter_state(PetState.IDLE, self.rng.uniform(2.0, 3.8))
            return

        if self.state == PetState.SLEEP:
            self._zzz_timer -= dt
            if self._zzz_timer <= 0.0:
                self._zzz_timer = 1.15
                self.particles.spawn_zzz(
                    self._canvas_w / 2.0 + (12 if not self.facing_left else -22),
                    self._sprite_rect().top() + 30,
                    big=self.rng.random() < 0.45,
                )
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._wake_from_rest(PetState.IDLE, 45.0, user_initiated=False)
            return

        if self.state == PetState.CHASE:
            if not self.chase_enabled:
                self._enter_state(PetState.IDLE, 1.5)
                return
            cursor = QCursor.pos()
            dx = cursor.x() - self._center_screen_x()
            if abs(dx) > 580:
                self.vx = 0.0
                self._enter_state(PetState.IDLE, 2.0)
                return
            if abs(dx) > 44:
                speed = 200.0
                self.facing_left = dx < 0
                self.vx = -speed if self.facing_left else speed
                self.pos_x += self.vx * dt
                self._clamp_x_to_surface()
                self._dust_timer -= dt
                if self._dust_timer <= 0.0:
                    self._dust_timer = 0.16
                    self.particles.spawn_dust(
                        self._canvas_w / 2.0,
                        self._sprite_rect().bottom() - 2,
                        1.0 if self.facing_left else -1.0,
                        1,
                    )
            else:
                self.vx = 0.0
                self._enter_state(PetState.SIT, 1.5)
            return

        if self.state == PetState.WALK:
            self.state_timer -= dt
            self.pos_x += self.vx * dt
            if self.pos_x <= min_x:
                self.pos_x = min_x
                self.vx = abs(self.vx)
                self.facing_left = False
            elif self.pos_x >= max_x:
                self.pos_x = max_x
                self.vx = -abs(self.vx)
                self.facing_left = True
            if self.state_timer <= 0.0:
                self.vx = 0.0
                self._pick_next_idle_state()
            return

        if self.state == PetState.SIT:
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._pick_next_idle_state()
            return

        # IDLE (slow gentle variant rotation inside long peaceful idle)
        self._idle_variant_timer -= dt
        if self._idle_variant_timer <= 0.0:
            self._idle_variant_timer = self.rng.uniform(18.0, 28.0)
            self._idle_variant = self.rng.choice(["stand", "tilt", "look"])
        self.state_timer -= dt
        if self.state_timer <= 0.0:
            self._pick_next_idle_state()

    def _pick_next_idle_state(self) -> None:
        cursor = QCursor.pos()
        dx = cursor.x() - self._center_screen_x()
        dy = cursor.y() - (self.pos_y + self._sprite_rect().center().y())
        if (
            self.chase_enabled
            and not self._is_late_night()
            and 130 < abs(dx) < 500
            and abs(dy) < 420
            and self.rng.random() < 0.12
        ):
            self._enter_state(PetState.CHASE, 3.6)
            return

        fg = self._last_snapshot.foreground
        is_browser = fg is not None and fg.process_hint == "browser"
        is_editor = fg is not None and fg.process_hint == "editor"
        late_night = self._is_late_night()
        roll = self.rng.random()
        if late_night and roll < 0.58:
            self.vx = 0.0
            self._use_cushion = True
            self._chain_nap = True
            self._enter_state(PetState.YAWN, 1.65)
            self.emote("(u_u) ☽", 2.6, style="thought")
        elif is_browser and roll < 0.24:
            self.vx = 0.0
            self._page_sparkle_timer = 3.2
            self._enter_state(PetState.READING, self.rng.uniform(120.0, 240.0))
            self.emote("φ(．．)", 2.2, style="thought")
        elif is_editor and roll < 0.22:
            self.vx = 0.0
            self._page_sparkle_timer = 3.2
            self._enter_state(PetState.SKETCH, self.rng.uniform(120.0, 210.0))
            self.emote("φ(．．) ✎", 2.2, style="thought")
        elif roll < 0.11:
            self.facing_left = self.rng.random() < 0.5
            self.vx = -56.0 if self.facing_left else 56.0
            self._enter_state(PetState.WALK, self.rng.uniform(5.0, 9.0))
        elif roll < 0.22:
            self.vx = 0.0
            self._enter_state(PetState.SIT, self.rng.uniform(90.0, 180.0))
        elif roll < 0.34:
            self.vx = 0.0
            self._use_cushion = self.rng.random() < 0.65
            self._enter_state(PetState.LOAF, self.rng.uniform(120.0, 240.0))
        elif roll < 0.43:
            self.vx = 0.0
            self._use_cushion = True
            self._knead_heart_timer = 2.0
            self._enter_state(PetState.KNEAD, self.rng.uniform(60.0, 120.0))
        elif roll < 0.52:
            self.vx = 0.0
            self._enter_state(PetState.READING, self.rng.uniform(120.0, 240.0))
            self._page_sparkle_timer = 3.2
        elif roll < 0.60:
            self.vx = 0.0
            self._page_sparkle_timer = 3.2
            self._enter_state(PetState.SKETCH, self.rng.uniform(120.0, 210.0))
        elif roll < 0.68:
            self.vx = 0.0
            self._steam_timer = 0.15
            self._enter_state(PetState.TEA_TIME, self.rng.uniform(120.0, 210.0))
            self.emote("(*¯︶¯*)", 2.2, style="thought")
        elif roll < 0.76:
            self.vx = 0.0
            self._enter_state(PetState.FISHBOWL, self.rng.uniform(120.0, 210.0))
        elif roll < 0.83:
            self.vx = 0.0
            self._catnip_sparkle_timer = 2.4
            self._enter_state(PetState.CATNIP, self.rng.uniform(90.0, 150.0))
        elif roll < 0.88:
            self.vx = 0.0
            self._enter_state(PetState.GROOM, self.rng.uniform(12.0, 22.0))
        elif roll < 0.91:
            self.facing_left = False
            self._tail_chase_dir = 1.0
            self._tail_chase_leg_time = 0.48
            self.vx = 0.0
            self._enter_state(PetState.TAIL_CHASE, self.rng.uniform(4.5, 6.5))
        elif roll < 0.94:
            self.vx = 0.0
            self._chain_nap = False
            self._enter_state(PetState.STRETCH, 2.5)
        elif roll < 0.97:
            self.vx = 0.0
            self._use_cushion = self.rng.random() < 0.65
            self._enter_state(PetState.SLEEP, self.rng.uniform(180.0, 360.0))
        else:
            self.vx = 0.0
            self._idle_variant = self.rng.choice(["stand", "tilt", "look"])
            self._idle_variant_timer = self.rng.uniform(18.0, 28.0)
            self._enter_state(PetState.IDLE, self.rng.uniform(45.0, 90.0))
            if self.fullness < 55 and self.rng.random() < 0.55:
                self.emote("", 3.0, style="thought", icon_name="emote_fish")
            elif self.rng.random() < 0.35:
                self.emote(self.rng.choice(IDLE_EMOTES), 2.4)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _is_running(self) -> bool:
        if self.state == PetState.TRICK:
            return self._trick_kind == "zoomies"
        return self.state in _PURSUIT_STATES and abs(self.vx) > 150.0

    def _advance_gait(self, distance: float) -> None:
        running = self._is_running()
        if not running and self.state != PetState.WALK and self.state not in _PURSUIT_STATES:
            self._gait_phase = 0.0
            return
        if not distance:
            # A blocked chase must not freeze on the airborne run_1 pose.
            self._gait_phase = 1.0 if running else 0.0
            return
        # In sprite pixels the stance paw travels 5 columns over two walk
        # frames, or about 6.5 columns from gather to push-off at a gallop.
        frame_distance = (6.5 if running else 2.5) * self.scale_factor
        self._gait_phase = (self._gait_phase + distance / frame_distance) % 4

    def _current_frame_name(self) -> str:
        t = self._anim_time
        if self.state == PetState.IDLE:
            if self._blinking or self._hover_snuggling:
                return "blink"
            if self._idle_variant == "tilt":
                return "idle_tilt_1" if int(t * 1.1) % 2 == 0 else "idle_tilt_2"
            if self._idle_variant == "look":
                return "idle_look_1" if int(t * 1.2) % 2 == 0 else "idle_look_2"
            return f"idle_{(int(t * 1.4) % 3) + 1}"
        if self.state == PetState.WALK:
            return f"walk_{int(self._gait_phase) + 1}"
        if self.state in _PURSUIT_STATES:
            if self.state in (PetState.CHASE_BUTTERFLY, PetState.WALK_TO_GIFT, PetState.CHASE_PLANE, PetState.CHASE_BUBBLE) and self.state_elapsed < 0.5:
                return "star_eyes"
            if self._is_running():
                return f"run_{int(self._gait_phase) + 1}"
            if self.state == PetState.FETCH_BALL:
                return "star_eyes" if int(t * 1.4) % 3 == 0 else "sit_1"
            return "star_eyes" if self.state == PetState.CHASE_BUTTERFLY else f"walk_{int(self._gait_phase) + 1}"
        if self.state == PetState.KNEAD:
            return "knead_1" if int(t * 2.6) % 2 == 0 else "knead_2"
        if self.state == PetState.CATNIP:
            return "catnip_1" if int(t * 1.8) % 2 == 0 else "catnip_2"
        if self.state == PetState.FISHBOWL:
            return "fishbowl_1" if int(t * 1.4) % 3 != 0 else "fishbowl_2"
        if self.state == PetState.TAIL_CHASE:
            return f"tail_chase_{(int(t * 7.5) % 4) + 1}"
        if self.state == PetState.OFFER_GIFT:
            return "happy_1" if int(t * 1.5) % 3 == 0 else "sit_1"
        if self.state == PetState.HIGH_FIVE:
            return "high_five_1" if int(t * 2.2) % 2 == 0 else "high_five_2"
        if self.state == PetState.TOAST_TEA:
            return "happy_1" if int(t * 1.8) % 3 == 0 else "sit_1"
        if self.state == PetState.INSPECT_CAN:
            return "watch_1" if int(t * 2.4) % 2 == 0 else "watch_2"
        if self.state == PetState.RAIN_SHELTER:
            return "shelter_1" if int(t * 2.0) % 2 == 0 else "shelter_2"
        if self.state == PetState.SKETCH:
            return "sketch_1" if int(t * 2.8) % 2 == 0 else "sketch_2"
        if self.state == PetState.CHIN_SCRATCH:
            return "chin_1" if int(t * 2.4) % 2 == 0 else "chin_2"
        if self.state == PetState.MUSIC_DANCE:
            return "dance_1" if int(t * 3.4) % 2 == 0 else "dance_2"
        if self.state == PetState.TYPING:
            if self._type_stage == "think":
                return "type_think"
            if self._type_stage == "slam":
                return "type_slam_1" if self._type_paw == 0 else "type_slam_2"
            return "type_1" if self._type_paw == 0 else "type_2"
        if self.state == PetState.LOAF:
            return "loaf_1" if int(t * 1.1) % 2 == 0 else "loaf_2"
        if self.state == PetState.READING:
            step_idx = int(self._anim_time * 1.1) % 6
            return "read_3" if step_idx == 5 else ("read_1" if step_idx % 2 == 0 else "read_2")
        if self.state == PetState.TEA_TIME:
            if self._blinking:
                return "blink"
            return "sit_1" if int(t * 1.2) % 2 == 0 else "sit_2"
        if self.state == PetState.PERCH:
            return "perch_1" if int(t * 1.4) % 2 == 0 else "perch_2"
        if self.state == PetState.WATCH_WHIRL:
            return "watch_1" if int(t * 4.0) % 2 == 0 else "watch_2"
        if self.state == PetState.SIT:
            if self._meteor_waves > 0:
                return "star_eyes"
            if self._blinking or self._hover_snuggling:
                return "blink"
            return "sit_1" if int(t * 1.6) % 2 == 0 else "sit_2"
        if self.state == PetState.GROOM:
            return f"groom_{(int(t * 4.5) % 3) + 1}"
        if self.state == PetState.STRETCH:
            return "stretch_2" if 0.35 < self.state_elapsed < 1.65 else "stretch_1"
        if self.state == PetState.YAWN:
            return "yawn_2" if 0.25 < self.state_elapsed < 1.15 else "yawn_1"
        if self.state == PetState.SLEEP:
            return "sleep_1" if int(t * 1.1) % 2 == 0 else "sleep_2"
        if self.state == PetState.BOX:
            if self._box_hovering:
                return "box_2"
            return ["box_1", "box_3", "box_1", "box_1"][int(t * 0.85) % 4]
        if self.state == PetState.POUNCE_PREP:
            return "pounce_prep_1" if int(t * 12.0) % 2 == 0 else "pounce_prep_2"
        if self.state in (PetState.POUNCE, PetState.FALLING):
            if self.state == PetState.FALLING and self._parachute_open:
                return "happy_1" if int(t * 2.2) % 2 == 0 else "grab_1"
            return "jump_up" if self.vy < 0.0 else "fall_down"
        if self.state == PetState.DRAGGED:
            return "grab_1" if int(t * 9.5) % 2 == 0 else "grab_2"
        if self.state == PetState.DIZZY:
            return "dizzy_1" if int(t * 6.5) % 2 == 0 else "dizzy_2"
        if self.state == PetState.EATING:
            return "eat_1" if int(t * 6.0) % 2 == 0 else "eat_2"
        if self.state == PetState.HAPPY:
            return "happy_1" if int(t * 5.2) % 2 == 0 else "happy_2"
        if self.state == PetState.TRICK:
            if self._trick_kind == "flip":
                return "jump_up"
            return f"run_{int(self._gait_phase) + 1}"
        return "idle_1"

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        srect = self._sprite_rect()
        floor_y = self._current_floor_y()
        height_above = max(0.0, floor_y - self.pos_y)

        purr_dx = (
            math.sin(self._anim_time * 42.0) * 0.9
            if self.state == PetState.HAPPY
            else (math.sin(self._anim_time * 36.0) * 0.45 if self._hover_snuggling else 0.0)
        )
        hop_dy = 0.0
        # Walk and run already animate lift and foot contact in the pixel art.
        if self.state == PetState.TAIL_CHASE and abs(self.vx) > 20.0:
            freq = 12.0 if abs(self.vx) > 150.0 else 7.5
            hop_dy = -abs(math.sin(self._anim_time * freq)) * 2.5

        # Gentle floating bob for mid-air Alt-pin perches
        pin_float_dy = 0.0
        if self.surface_mode == "pinned" and self.pin_style in ("cloud", "moon", "balloon"):
            pin_float_dy = math.sin(self._anim_time * 2.2) * 3.0

        # 1. Soft ground shadow (skip during mid-air pinned perches)
        if self.surface_mode != "pinned":
            shadow_scale = max(0.28, 1.0 - (height_above + abs(hop_dy)) / 340.0)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(18, 14, 24, int(72 * shadow_scale)))
            shadow_w = (self._sprite_px * 0.56) * shadow_scale * self.squash_x
            shadow_h = max(4.0, self.scale_factor * 2.0 * shadow_scale)
            shadow_cy = srect.bottom() - self.scale_factor + 2
            if self.state in (PetState.FALLING, PetState.DRAGGED):
                shadow_cy = min(self._canvas_h - 6, srect.bottom() + 6)
            painter.drawEllipse(QPointF(srect.center().x(), shadow_cy), shadow_w / 2.0, shadow_h / 2.0)

        # 1.5 Under-cat scene props: floating pin perches & cozy cushion
        ps = max(2, self.scale_factor - 1)
        if self.surface_mode == "pinned":
            painter.save()
            painter.translate(0.0, pin_float_dy)
            if self.pin_style == "cloud":
                pix = self.sprite_cache.get_prop_pixmap("pin_cloud", self.scale_factor)
                painter.drawPixmap(
                    int(srect.center().x() - pix.width() / 2.0),
                    int(srect.bottom() - self.scale_factor * 4),
                    pix,
                )
            elif self.pin_style == "shelf":
                pix = self.sprite_cache.get_prop_pixmap("pin_shelf", self.scale_factor)
                painter.drawPixmap(
                    int(srect.center().x() - pix.width() / 2.0),
                    int(srect.bottom() - self.scale_factor * 3),
                    pix,
                )
            elif self.pin_style == "moon":
                pix = self.sprite_cache.get_prop_pixmap("pin_moon", self.scale_factor)
                painter.drawPixmap(
                    int(srect.center().x() - pix.width() / 2.0),
                    int(srect.bottom() - self.scale_factor * 10),
                    pix,
                )
            elif self.pin_style == "balloon":
                pix = self.sprite_cache.get_prop_pixmap("pin_balloon", self.scale_factor)
                bx = srect.center().x() - pix.width() / 2.0
                by = srect.top() - pix.height() + self.scale_factor * 3
                painter.setPen(QPen(QColor("#fff5e6"), 1.6))
                painter.drawLine(
                    QPointF(srect.center().x(), by + pix.height() - 2),
                    QPointF(srect.center().x(), srect.top() + self.scale_factor * 11),
                )
                painter.drawPixmap(int(bx), int(by), pix)
            painter.restore()
        elif self._use_cushion and self.state in (PetState.SLEEP, PetState.LOAF, PetState.KNEAD):
            cpix = self.sprite_cache.get_prop_pixmap("prop_cushion", self.scale_factor)
            painter.drawPixmap(
                int(srect.center().x() - cpix.width() / 2.0),
                int(srect.bottom() - cpix.height() + self.scale_factor),
                cpix,
            )

        # 2. Cat sprite + head accessory
        frame_name = self._current_frame_name()
        pet_pix = self.sprite_cache.get_pet_pixmap(
            self.skin, frame_name, self.scale_factor, self.facing_left
        )

        painter.save()
        if (
            purr_dx != 0.0
            or hop_dy != 0.0
            or pin_float_dy != 0.0
            or self._pet_lean_x != 0.0
            or self._pet_lean_y != 0.0
        ):
            painter.translate(
                purr_dx + self._pet_lean_x,
                hop_dy + pin_float_dy + self._pet_lean_y,
            )

        if self.state == PetState.DRAGGED:
            pivot = QPointF(srect.center().x(), srect.top() + self.scale_factor * 5)
            painter.translate(pivot)
            painter.rotate(self.pendulum_angle)
            painter.scale(self.squash_x, self.squash_y)
            painter.translate(-pivot)
        elif self.state == PetState.FALLING and self._parachute_open:
            pivot = QPointF(srect.center().x(), srect.top() - self.scale_factor * 6)
            painter.translate(pivot)
            painter.rotate(self.pendulum_angle)
            painter.translate(-pivot)
            chute_pix = self.sprite_cache.get_prop_pixmap("parachute", self.scale_factor)
            chute_x = srect.center().x() - chute_pix.width() / 2.0
            chute_y = srect.top() - chute_pix.height() - self.scale_factor * 1
            painter.setPen(QPen(QColor("#fff5e6"), 1.6))
            painter.drawLine(
                QPointF(chute_x + self.scale_factor * 2, chute_y + chute_pix.height() - self.scale_factor * 2),
                QPointF(srect.left() + self.scale_factor * 7, srect.top() + self.scale_factor * 12),
            )
            painter.drawLine(
                QPointF(chute_x + chute_pix.width() - self.scale_factor * 2, chute_y + chute_pix.height() - self.scale_factor * 2),
                QPointF(srect.right() - self.scale_factor * 7, srect.top() + self.scale_factor * 12),
            )
            painter.drawPixmap(int(chute_x), int(chute_y), chute_pix)
        elif (self.state == PetState.TRICK and self._trick_kind == "flip") or (
            self.state == PetState.FALLING and abs(self._fall_spin_speed) > 10.0
        ):
            pivot = QPointF(srect.center())
            painter.translate(pivot)
            painter.rotate(self.spin_angle)
            painter.scale(self.squash_x, self.squash_y)
            painter.translate(-pivot)
        else:
            pivot = QPointF(srect.center().x(), srect.bottom() - self.scale_factor)
            painter.translate(pivot)
            painter.scale(self.squash_x, self.squash_y)
            painter.translate(-pivot)

        painter.drawPixmap(srect.topLeft(), pet_pix)

        effective_acc = self.accessory
        if (
            effective_acc == "none"
            and self._is_late_night()
            and self.state in (PetState.SLEEP, PetState.YAWN)
        ):
            effective_acc = "sleep_cap"

        if effective_acc != "none":
            acc_pix = self.sprite_cache.get_prop_pixmap(
                effective_acc, self.scale_factor, self.facing_left
            )
            ax, ay = self.sprite_cache.get_accessory_anchor(
                frame_name, effective_acc, self.facing_left
            )
            draw_ax = srect.left() + ax * self.scale_factor + self.acc_lag_x
            draw_ay = srect.top() + ay * self.scale_factor + self.acc_lag_y
            painter.save()
            acx = draw_ax + acc_pix.width() / 2.0
            acy = draw_ay + acc_pix.height()
            painter.translate(acx, acy)
            painter.rotate(self.acc_tilt)
            painter.drawPixmap(int(-acc_pix.width() / 2.0), int(-acc_pix.height()), acc_pix)
            painter.restore()

        painter.restore()

        # 2.5 Foreground cozy scene props: keyboard, teacup (book is now held directly in paws!)
        if self.state == PetState.TYPING:
            kpix = self.sprite_cache.get_prop_pixmap("prop_keyboard", ps)
            painter.drawPixmap(
                int(srect.center().x() - kpix.width() / 2.0),
                int(srect.bottom() - kpix.height() + self.scale_factor),
                kpix,
            )
        elif self.state == PetState.SKETCH:
            spix = self.sprite_cache.get_prop_pixmap("prop_sketchpad", ps)
            painter.drawPixmap(
                int(srect.center().x() - spix.width() / 2.0),
                int(srect.bottom() - spix.height() + self.scale_factor),
                spix,
            )
        elif self.state in (PetState.TEA_TIME, PetState.TOAST_TEA):
            tpix = self.sprite_cache.get_prop_pixmap("prop_teacup", ps)
            cup_x = (
                srect.right() - self.scale_factor * 2
                if not self.facing_left
                else srect.left() - tpix.width() + self.scale_factor * 2
            )
            painter.drawPixmap(
                int(cup_x),
                int(srect.bottom() - tpix.height()),
                tpix,
            )
        elif self.state == PetState.CATNIP:
            npix = self.sprite_cache.get_prop_pixmap("prop_catnip", ps)
            nx = (
                srect.right() - self.scale_factor * 2
                if not self.facing_left
                else srect.left() - npix.width() + self.scale_factor * 2
            )
            painter.drawPixmap(int(nx), int(srect.bottom() - npix.height()), npix)
        elif self.state == PetState.FISHBOWL:
            fb_name = "prop_fishbowl_1" if int(self._anim_time * 1.3) % 2 == 0 else "prop_fishbowl_2"
            fpix = self.sprite_cache.get_prop_pixmap(fb_name, ps)
            fx = (
                srect.right() - self.scale_factor * 2
                if not self.facing_left
                else srect.left() - fpix.width() + self.scale_factor * 2
            )
            painter.drawPixmap(int(fx), int(srect.bottom() - fpix.height()), fpix)

        # 3. Orbiting golden dizzy stars
        if self.state == PetState.DIZZY:
            star_pix = self.sprite_cache.get_prop_pixmap("star", max(2, self.scale_factor - 1))
            orbit_cx = srect.center().x()
            orbit_cy = srect.top() + self.scale_factor * 3
            for i in range(3):
                ang = self._anim_time * 4.5 + i * (math.tau / 3.0)
                sx = orbit_cx + math.cos(ang) * (self.scale_factor * 8.5)
                sy = orbit_cy + math.sin(ang) * (self.scale_factor * 2.8)
                painter.drawPixmap(
                    int(sx - star_pix.width() / 2.0),
                    int(sy - star_pix.height() / 2.0),
                    star_pix,
                )

        # 4. Particles
        self.particles.draw(painter)

        # 5. Pure kaomoji / icon emote bubble
        if (self._bubble_text or self._bubble_icon) and self._bubble_timer > 0.0 and self.bubbles_enabled:
            self._draw_emote_bubble(painter, srect)

    def _draw_emote_bubble(self, painter: QPainter, srect: QRect) -> None:
        alpha = 1.0
        if self._bubble_timer < 0.4:
            alpha = max(0.0, self._bubble_timer / 0.4)

        if self._bubble_age < 0.18:
            t = self._bubble_age / 0.18
            pop_scale = 0.65 + 0.41 * math.sin(t * math.pi * 0.72)
        else:
            pop_scale = 1.0

        painter.save()
        painter.setOpacity(alpha)

        icon_pix = (
            self.sprite_cache.get_prop_pixmap(self._bubble_icon, 3)
            if self._bubble_icon
            else None
        )
        font = QFont("Microsoft YaHei UI", 11, QFont.Bold)
        painter.setFont(font)
        fm = QFontMetrics(font)

        if icon_pix is not None and not self._bubble_text:
            content_w = icon_pix.width()
            content_h = icon_pix.height()
        else:
            trect = fm.boundingRect(self._bubble_text)
            content_w = trect.width() + (icon_pix.width() + 6 if icon_pix else 0)
            content_h = max(trect.height(), icon_pix.height() if icon_pix else 0)

        pad_x = 12
        pad_y = 6
        bw = min(self._canvas_w - 10, content_w + pad_x * 2)
        bh = content_h + pad_y * 2

        bx = max(5.0, min(self._canvas_w - bw - 5.0, srect.center().x() - bw / 2.0))
        acc_clearance = self.scale_factor * 9 if self.accessory != "none" else 4
        by = max(4.0, srect.top() - acc_clearance - bh - 10)

        pivot = QPointF(bx + bw / 2.0, by + bh + 6)
        painter.translate(pivot)
        painter.scale(pop_scale, pop_scale)
        painter.translate(-pivot)

        rect = QRectF(bx, by, bw, bh)
        painter.setPen(QPen(QColor("#3d2822"), 2.0))
        painter.setBrush(QColor(255, 251, 244, 248))

        if self._bubble_style == "thought":
            painter.drawRoundedRect(rect, 12, 12)
            tail_cx = max(bx + 14, min(bx + bw - 14, srect.center().x()))
            painter.drawEllipse(QPointF(tail_cx, by + bh + 5), 4.0, 3.2)
            painter.drawEllipse(QPointF(tail_cx + 4, by + bh + 11), 2.3, 2.0)
        else:
            path = QPainterPath()
            path.addRoundedRect(rect, 10, 10)
            tail_cx = max(bx + 14, min(bx + bw - 14, srect.center().x()))
            tail = QPainterPath()
            tail.moveTo(tail_cx - 5, by + bh - 1)
            tail.lineTo(tail_cx, by + bh + 6)
            tail.lineTo(tail_cx + 5, by + bh - 1)
            painter.drawPath(path.united(tail))

        if icon_pix is not None and not self._bubble_text:
            painter.drawPixmap(
                int(bx + (bw - icon_pix.width()) / 2.0),
                int(by + (bh - icon_pix.height()) / 2.0),
                icon_pix,
            )
        else:
            painter.setPen(QColor("#3d2822"))
            painter.drawText(rect, Qt.AlignCenter, self._bubble_text)
        painter.restore()

    # ------------------------------------------------------------------
    # Mouse interaction
    # ------------------------------------------------------------------
    def _handle_pet_tap(self, is_double_click: bool = False) -> str:
        """Respond to clicks with cadence-aware kitten meow voices & pure kaomoji."""
        now = time.perf_counter()
        self._click_times.append(now)
        while self._click_times and (now - self._click_times[0]) > 3.2:
            self._click_times.popleft()

        recent_3s = len(self._click_times)
        rapid_1s = sum(1 for t in self._click_times if now - t <= 1.05)

        if recent_3s >= 5 or rapid_1s >= 3:
            self.sounds.play_random(MEOW_ANNOYED, cooldown=0.14, volume_scale=1.22)
            self.squash_x = 1.18
            self.squash_y = 0.84
            if (
                self.surface_mode in ("taskbar", "window_top")
                and abs(self.pos_y - self._current_floor_y()) < 8.0
                and self.state not in (PetState.FALLING, PetState.DRAGGED)
            ):
                self.vy = -170.0
                self.vx = 0.0
                self._enter_state(PetState.FALLING, 0.65)
            self.particles.spawn_emote_icon(
                self._canvas_w / 2.0 + 22,
                self._sprite_rect().top() + 8,
                self.sprite_cache.get_prop_pixmap("emote_anger", 3),
            )
            self.particles.spawn_sweat(
                self._canvas_w / 2.0 - 20,
                self._sprite_rect().top() + 16,
            )
            self.mood = max(15.0, self.mood - 2.0)
            self.emote(self.rng.choice(ANNOYED_CLICK_EMOTES), 1.6)
            return "annoyed"

        if is_double_click or recent_3s >= 3 or rapid_1s >= 2:
            self.sounds.play_random(MEOW_PLAY, cooldown=0.18, volume_scale=1.05)
            if is_double_click and recent_3s <= 2:
                self.trigger_trick()
            else:
                self.squash_x = 0.88
                self.squash_y = 1.15
                self.particles.spawn_sparkle(
                    self._canvas_w / 2.0, self._sprite_rect().top() + 6, 4
                )
                self.mood = min(100.0, self.mood + 3.0)
                self.emote(self.rng.choice(PLAY_CLICK_EMOTES), 1.8)
            return "play"

        # Slow gentle click: relaxed soft meow + cozy squash + floating heart
        if self.state in (PetState.SLEEP, PetState.LOAF) and self.rng.random() < 0.45:
            self.mood = min(100.0, self.mood + 6.0)
            self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 6)
            self._wake_from_rest(PetState.HAPPY, 1.8, user_initiated=True)
            return "soft"
        self.sounds.play_random(MEOW_SOFT, cooldown=0.28, volume_scale=0.92)
        self.squash_x = 1.08
        self.squash_y = 0.93
        self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 6)
        self.mood = min(100.0, self.mood + 5.0)
        self.emote(self.rng.choice(SOFT_CLICK_EMOTES), 2.1)
        return "soft"

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MiddleButton and self._hit_rect().contains(event.pos()):
            self.spawn_food(self.rng.choice(["fish", "gingerbread", "milk"]))
            event.accept()
            return

        if event.button() == Qt.LeftButton and self.state == PetState.TOAST_TEA:
            if self._teacup_hit_rect().contains(event.pos()) or self._hit_rect().contains(event.pos()):
                self.mood = min(100.0, self.mood + 12.0)
                self.sounds.play("chime")
                self.sounds.play_random(MEOW_SOFT, cooldown=0.20, volume_scale=0.95)
                cup_rect = self._teacup_hit_rect()
                self.particles.spawn_sparkle(cup_rect.center().x(), cup_rect.top() + 4, 7)
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 4)
                self._enter_state(PetState.TEA_TIME, self.rng.uniform(70.0, 140.0))
                self.emote("(≧◡≦) ☕", 2.4)
                event.accept()
                return

        if event.button() == Qt.LeftButton and self._hit_rect().contains(event.pos()):
            if self.state == PetState.HIGH_FIVE:
                self.mood = min(100.0, self.mood + 14.0)
                self.squash_x = 0.86
                self.squash_y = 1.18
                self.sounds.play("pop", cooldown=0.14, volume_scale=1.05)
                self.sounds.play_random(MEOW_PLAY, cooldown=0.18, volume_scale=1.0)
                self.particles.spawn_sparkle(self._canvas_w / 2.0 + 18, self._sprite_rect().top() + 6, 8)
                self.particles.spawn_heart(self._canvas_w / 2.0, self._sprite_rect().top() + 4)
                self._enter_state(PetState.HAPPY, 2.0)
                self.emote("ヽ(>∀<☆)ノ", 2.3)
                event.accept()
                return

            if self.state == PetState.BOX:
                self._box_hovering = False
                self.mood = min(100.0, self.mood + 10.0)
                self.vy = -380.0
                self.vx = 0.0
                self.squash_x = 0.85
                self.squash_y = 1.2
                self._enter_state(PetState.FALLING, 1.0)
                self.sounds.play_random(MEOW_PLAY, cooldown=0.18, volume_scale=1.05)
                self.particles.spawn_confetti(self._canvas_w / 2.0, self._sprite_rect().top() + 18, 18)
                self.particles.spawn_exclaim(self._canvas_w / 2.0, self._sprite_rect().top() - 6)
                self.emote("ヽ(>∀<☆)ノ", 2.0)
                event.accept()
                return

            # Defer drag/detach until pointer actually moves > 6px so clean taps stay grounded!
            self._press_pending = True
            self._dragging = False
            self._drag_moved = False
            self._drag_start_global = event.globalPosition().toPoint()
            self._last_drag_global = self._drag_start_global
            self._last_drag_time = time.perf_counter()
            self._drag_offset = self._drag_start_global - self.pos()
            self._drag_vel_x = 0.0
            self._drag_vel_y = 0.0
            self._last_drag_dir = 0
            self._shake_energy = 0.0
            event.accept()
            return

        if event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()
            return
        event.ignore()

    def mouseMoveEvent(self, event) -> None:
        pos = event.pos()
        if self._press_pending and not self._dragging:
            gpos = event.globalPosition().toPoint()
            if (gpos - self._drag_start_global).manhattanLength() > 6:
                self._dragging = True
                self._drag_moved = True
                self._thrown_by_user = False
                self._detach_surface()
                self.vx = 0.0
                self.vy = 0.0
                self.spin_angle = 0.0
                self._enter_state(PetState.DRAGGED, 1.0)
                self.sounds.play_random(MEOW_PLAY, cooldown=0.25, volume_scale=0.95)
                self.emote(self.rng.choice(GRAB_EMOTES), 1.8)
            else:
                event.accept()
                return

        if self._dragging:
            gpos = event.globalPosition().toPoint()
            now = time.perf_counter()
            dt = max(0.004, now - self._last_drag_time)
            dx = gpos.x() - self._last_drag_global.x()
            self._drag_vel_x = self._drag_vel_x * 0.45 + (dx / dt) * 0.55
            self._drag_vel_y = self._drag_vel_y * 0.45 + ((gpos.y() - self._last_drag_global.y()) / dt) * 0.55
            self._last_drag_global = gpos
            self._last_drag_time = now

            if abs(dx) > 10:
                cur_dir = 1 if dx > 0 else -1
                if self._last_drag_dir != 0 and cur_dir != self._last_drag_dir:
                    self._shake_energy += 1.0
                self._last_drag_dir = cur_dir

            if (gpos - self._drag_start_global).manhattanLength() > 6:
                self._drag_moved = True

            new_pos = gpos - self._drag_offset
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(new_pos)
            event.accept()
            return

        inside = self._hit_rect().contains(pos)

        if self.state == PetState.BOX:
            if inside and not self._box_hovering:
                self._box_hovering = True
                self.emote("|･ω･｀)", 1.8, style="thought")
            elif not inside and self._box_hovering:
                self._box_hovering = False
                self.emote("|ω･)ﾉ", 1.8, style="thought")
            self.setCursor(Qt.PointingHandCursor if inside else Qt.ArrowCursor)
            return

        if inside and self.state not in (
            PetState.DRAGGED,
            PetState.FALLING,
            PetState.TRICK,
            PetState.DIZZY,
        ):
            # Chin-scratch sweet spot (lower-middle face / collar region)
            srect = self._sprite_rect()
            in_chin_y = (srect.top() + self._sprite_px * 0.40) <= pos.y() <= (srect.top() + self._sprite_px * 0.66)
            in_chin_x = (srect.left() + self._sprite_px * 0.26) <= pos.x() <= (srect.left() + self._sprite_px * 0.74)
            if in_chin_x and in_chin_y and self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH, PetState.CHIN_SCRATCH):
                if self._chin_last_pos is not None:
                    self._chin_distance += (pos - self._chin_last_pos).manhattanLength()
                self._chin_last_pos = pos
                if self._chin_distance >= 110 and self._chin_cooldown <= 0.0:
                    self._chin_distance = 0.0
                    self._chin_cooldown = 3.2
                    self.mood = min(100.0, self.mood + 12.0)
                    self._heart_timer = 0.06
                    self._enter_state(PetState.CHIN_SCRATCH, 2.6)
                    self.sounds.play("purr")
                    self.emote(self.rng.choice(["(〃´∀｀〃)", "♡( ◡‿◡ )"]), 2.3)
                    return
            else:
                self._chin_last_pos = None
                self._chin_distance = 0.0

            # Subtle tail-hover flick interaction on the rear/tail side!
            srect = self._sprite_rect()
            on_tail_side = (
                (not self.facing_left and pos.x() < srect.left() + self._sprite_px * 0.34)
                or (self.facing_left and pos.x() > srect.right() - self._sprite_px * 0.34)
            )
            if (
                on_tail_side
                and self.state in (PetState.IDLE, PetState.SIT, PetState.PERCH)
                and self._tail_flick_cooldown <= 0.0
            ):
                self._tail_flick_cooldown = 3.2
                self._idle_variant = "look"
                self.particles.spawn_sparkle(pos.x(), pos.y(), 2)
                self.sounds.play("pop", cooldown=0.4, volume_scale=0.75)
                self.emote("(・ω・)?", 1.3, style="thought")
            self.setCursor(Qt.OpenHandCursor)
            if self._pet_last_pos is not None:
                self._pet_distance += (pos - self._pet_last_pos).manhattanLength()
            self._pet_last_pos = pos
            if self._pet_distance >= 175 and self._pet_cooldown <= 0.0:
                self._pet_distance = 0.0
                self._pet_cooldown = 2.5
                self.mood = min(100.0, self.mood + 10.0)
                self._enter_state(PetState.HAPPY, 1.9)
                self._heart_timer = 0.05
                if self.rng.random() < 0.55:
                    self.sounds.play("purr")
                else:
                    self.sounds.play_random(MEOW_SOFT, cooldown=0.30, volume_scale=0.92)
                self.emote(self.rng.choice(PET_EMOTES), 2.1)
        else:
            self.unsetCursor()
            self._pet_last_pos = None
            self._pet_distance = 0.0
            self._chin_last_pos = None
            self._chin_distance = 0.0

    def keyPressEvent(self, event) -> None:
        if self.play_mode_enabled:
            mapping = {
                Qt.Key_1: "wand",
                Qt.Key_2: "yarn",
                Qt.Key_3: "plane",
                Qt.Key_4: "butterfly",
                Qt.Key_5: "fish",
                Qt.Key_6: "box",
            }
            if event.key() in mapping:
                self.trigger_play_toy(mapping[event.key()])
                event.accept()
                return
            if event.key() in (Qt.Key_0, Qt.Key_Escape):
                self.toggle_play_mode(False)
                event.accept()
                return
        super().keyPressEvent(event)

    def leaveEvent(self, _event) -> None:
        if self.state == PetState.BOX and self._box_hovering:
            self._box_hovering = False
            self.emote("|ω･)ﾉ", 1.8, style="thought")

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and (self._press_pending or self._dragging):
            was_dragging = self._dragging
            self._press_pending = False
            self._dragging = False
            # Hold Alt while releasing to pin onto ANY desktop icon!
            if event.modifiers() & Qt.AltModifier:
                self.pin_current_position()
                event.accept()
                return

            if not was_dragging:
                self._handle_pet_tap(is_double_click=False)
                event.accept()
                return

            if not self._drag_moved:
                self._parachute_open = False
                self._parachute_checked = False
                self._fall_spin_speed = 0.0
                if self.pos_y < self._taskbar_window_y() - 6:
                    self.vx = 0.0
                    self.vy = 0.0
                    self._enter_state(PetState.FALLING, 1.0)
                else:
                    self._handle_pet_tap(is_double_click=False)
            else:
                self.vx = max(-1400.0, min(1400.0, self._drag_vel_x))
                self.vy = max(-1100.0, min(900.0, self._drag_vel_y))
                speed = math.hypot(self.vx, self.vy)
                self._parachute_open = False
                self._parachute_checked = False
                if speed > 680.0:
                    self._fall_spin_speed = 740.0 if self.vx >= 0 else -740.0
                else:
                    self._fall_spin_speed = 0.0
                if abs(self.vx) > 40:
                    self.facing_left = self.vx < 0
                if self.pos_y < self._taskbar_window_y() - 4 or abs(self.vy) > 120:
                    self._thrown_by_user = True
                    if speed > 420.0 or self.vy < -180.0:
                        self.sounds.play_random(MEOW_TOSS, cooldown=0.20, volume_scale=1.08)
                    elif self.pos_y < self._taskbar_window_y() - 25:
                        self.sounds.play_random(MEOW_SOFT, cooldown=0.25, volume_scale=0.90)
                    self._enter_state(PetState.FALLING, 1.0)
                elif self._shake_energy >= 3.2:
                    self._shake_energy = 0.0
                    self.pos_y = self._taskbar_window_y()
                    self.vx = 0.0
                    self.vy = 0.0
                    self.particles.spawn_emote_icon(
                        self._canvas_w / 2.0 + 24,
                        self._sprite_rect().top() + 8,
                        self.sprite_cache.get_prop_pixmap("emote_anger", 3),
                    )
                    self.sounds.play_random(MEOW_DIZZY, cooldown=0.25, volume_scale=1.08)
                    self._enter_state(PetState.DIZZY, 2.7)
                    self.emote("(@_@)", 2.5)
                else:
                    self.pos_y = self._taskbar_window_y()
                    self.vx = 0.0
                    self.vy = 0.0
                    self._enter_state(PetState.IDLE, 1.8)
            event.accept()

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._hit_rect().contains(event.pos()):
            self._press_pending = False
            self._dragging = False
            self._handle_pet_tap(is_double_click=True)
            event.accept()

    # ------------------------------------------------------------------
    # Context menu
    # ------------------------------------------------------------------
    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)

        status = QAction(
            f"🐱 小白  |  饱食 {int(self.fullness)}%  心情 {int(self.mood)}%", menu
        )
        status.setEnabled(False)
        menu.addAction(status)
        menu.addSeparator()

        food_menu = menu.addMenu("🍱 投喂零食")
        food_menu.setStyleSheet(MENU_STYLE)
        food_menu.addAction("🐟 小鱼干").triggered.connect(lambda: self.spawn_food("fish"))
        food_menu.addAction("🍪 圣诞姜饼").triggered.connect(lambda: self.spawn_food("gingerbread"))
        food_menu.addAction("🥛 热牛奶").triggered.connect(lambda: self.spawn_food("milk"))

        event_menu = menu.addMenu("✨ 触发随机事件")
        event_menu.setStyleSheet(MENU_STYLE)
        event_menu.addAction("🎲 随机抽一个").triggered.connect(
            lambda: self.trigger_random_event(None, user_initiated=True)
        )
        event_menu.addSeparator()
        event_menu.addAction("🦋 蝴蝶飞过").triggered.connect(
            lambda: self.trigger_random_event("butterfly", user_initiated=True)
        )
        event_menu.addAction("🧶 毛线球滚过").triggered.connect(
            lambda: self.trigger_random_event("yarn", user_initiated=True)
        )
        event_menu.addAction("✈️ 放飞纸飞机").triggered.connect(
            lambda: self.spawn_paper_plane(user_initiated=True)
        )
        event_menu.addAction("🫧 吹肥皂泡泡").triggered.connect(
            lambda: self.spawn_bubble(user_initiated=True)
        )
        event_menu.addAction("📦 神秘快递纸箱").triggered.connect(
            lambda: self.trigger_random_event("box", user_initiated=True)
        )
        event_menu.addAction("🎁 圣诞空投礼盒").triggered.connect(
            lambda: self.trigger_random_event("gift", user_initiated=True)
        )
        event_menu.addAction("🪶 神秘逗猫棒").triggered.connect(
            lambda: self.trigger_random_event("wand", user_initiated=True)
        )
        event_menu.addAction("🌠 流星许愿时刻").triggered.connect(
            lambda: self.trigger_random_event("meteor", user_initiated=True)
        )
        event_menu.addSeparator()
        event_menu.addAction("🎁 叼来小礼物").triggered.connect(
            lambda: self.trigger_random_event("bring_gift", user_initiated=True)
        )
        event_menu.addAction("✋ 伸爪求击掌").triggered.connect(
            lambda: self.trigger_random_event("high_five", user_initiated=True)
        )
        event_menu.addAction("☕ 举杯求碰杯").triggered.connect(
            lambda: self.trigger_random_event("toast_tea", user_initiated=True)
        )
        event_menu.addAction("🥫 神秘小罐头").triggered.connect(
            lambda: self.trigger_random_event("can_food", user_initiated=True)
        )
        event_menu.addAction("🔔 弹力铃铛球").triggered.connect(
            lambda: self.trigger_random_event("fetch_ball", user_initiated=True)
        )
        event_menu.addAction("🌧️ 小乌云与彩虹").triggered.connect(
            lambda: self.trigger_random_event("rain_cloud", user_initiated=True)
        )

        act_menu = menu.addMenu("🎭 指定动作")
        act_menu.setStyleSheet(MENU_STYLE)
        act_menu.addAction("🤸 翻跟头 / 疯跑").triggered.connect(lambda: self.start_action("trick"))
        act_menu.addAction("🪂 乘降落伞飘落").triggered.connect(lambda: self.start_action("parachute"))
        act_menu.addAction("⌨️ 陪打字拍爪").triggered.connect(lambda: self.start_action("typing"))
        act_menu.addAction("📖 拿出小书看").triggered.connect(lambda: self.start_action("reading"))
        act_menu.addAction("☕ 喝热茶发呆").triggered.connect(lambda: self.start_action("tea"))
        act_menu.addAction("🍞 揣手猫猫面包").triggered.connect(lambda: self.start_action("loaf"))
        act_menu.addAction("🐾 垫子上踩奶").triggered.connect(lambda: self.start_action("knead"))
        act_menu.addAction("🪴 嗅嗅小猫草").triggered.connect(lambda: self.start_action("catnip"))
        act_menu.addAction("🐟 鱼缸捞小鱼").triggered.connect(lambda: self.start_action("fishbowl"))
        act_menu.addAction("🌀 扑尾巴转圈").triggered.connect(lambda: self.start_action("tail_chase"))
        act_menu.addAction("✏️ 写手账涂鸦").triggered.connect(lambda: self.start_action("sketch"))
        act_menu.addAction("💕 挠下巴享受").triggered.connect(lambda: self.start_action("chin"))
        act_menu.addAction("🎵 听歌摇摆").triggered.connect(lambda: self.start_action("dance"))
        act_menu.addAction("⏰ 护眼伸懒腰提醒").triggered.connect(lambda: self.start_action("break"))
        act_menu.addAction("🧼 舔毛洗脸").triggered.connect(lambda: self.start_action("groom"))
        act_menu.addAction("🙆 伸大懒腰").triggered.connect(lambda: self.start_action("stretch"))
        act_menu.addAction("🥱 打大哈欠").triggered.connect(lambda: self.start_action("yawn"))
        act_menu.addAction("📦 躲进纸箱").triggered.connect(lambda: self.start_action("box"))
        act_menu.addAction("💤 垫子上午睡").triggered.connect(lambda: self.start_action("sleep"))

        pos_menu = menu.addMenu("🪟 位置与停靠")
        pos_menu.setStyleSheet(MENU_STYLE)
        pos_menu.addAction("🪟 爬到活跃窗口").triggered.connect(
            lambda: self.attach_to_window(None, user_initiated=True)
        )
        pos_menu.addAction("📌 停靠在当前位置").triggered.connect(self.pin_current_position)
        pin_menu = pos_menu.addMenu("☁️ 悬空停靠道具")
        pin_menu.setStyleSheet(MENU_STYLE)
        pin_group = QActionGroup(pin_menu)
        for pkey, plabel in PIN_PROPS.items():
            pa = pin_menu.addAction(plabel)
            pa.setCheckable(True)
            pa.setChecked(self.pin_style == pkey)
            pa.triggered.connect(lambda _c, k=pkey: self.set_pin_style(k))
            pin_group.addAction(pa)
        pos_menu.addAction("⬇️ 回到桌面底部").triggered.connect(self.return_to_taskbar)
        pos_menu.addAction("📍 回到屏幕中央").triggered.connect(self.move_to_center)

        menu.addSeparator()

        act_play = menu.addAction("🎮 游乐场模式 (Ctrl+Alt+P)")
        act_play.setCheckable(True)
        act_play.setChecked(self.play_mode_enabled)
        act_play.toggled.connect(self.toggle_play_mode)

        act_wand = menu.addAction("🪶 手动逗猫棒 (Ctrl+Alt+W)")
        act_wand.setCheckable(True)
        act_wand.setChecked(self.manual_wand_enabled)
        act_wand.toggled.connect(self.toggle_manual_wand)

        act_sound = menu.addAction("🔊 轻柔音效")
        act_sound.setCheckable(True)
        act_sound.setChecked(self.sound_enabled)
        act_sound.toggled.connect(self._set_sound_enabled)

        act_sync = menu.addAction("⌨️ 同步键鼠互动")
        act_sync.setCheckable(True)
        act_sync.setChecked(self.activity_sync_enabled)
        act_sync.toggled.connect(self._set_activity_sync_enabled)

        act_magnet = menu.addAction("🧲 头顶轻吸附抚摸")
        act_magnet.setCheckable(True)
        act_magnet.setChecked(self.head_magnet_enabled)
        act_magnet.toggled.connect(self._set_head_magnet_enabled)

        act_perch = menu.addAction("🪟 窗口贴边互动")
        act_perch.setCheckable(True)
        act_perch.setChecked(self.window_perch_enabled)
        act_perch.toggled.connect(self._set_window_perch_enabled)

        act_chase = menu.addAction("🖱️ 追鼠标模式")
        act_chase.setCheckable(True)
        act_chase.setChecked(self.chase_enabled)
        act_chase.toggled.connect(self._set_chase_enabled)

        act_auto_ev = menu.addAction("🎲 自动随机事件")
        act_auto_ev.setCheckable(True)
        act_auto_ev.setChecked(self.auto_events_enabled)
        act_auto_ev.toggled.connect(self._set_auto_events_enabled)

        act_snow = menu.addAction("❄️ 圣诞小雪花")
        act_snow.setCheckable(True)
        act_snow.setChecked(self.snow_enabled)
        act_snow.toggled.connect(self._set_snow_enabled)

        act_bubble = menu.addAction("💬 颜文字气泡")
        act_bubble.setCheckable(True)
        act_bubble.setChecked(self.bubbles_enabled)
        act_bubble.toggled.connect(self._set_bubbles_enabled)

        menu.addSeparator()

        acc_menu = menu.addMenu("🎩 头部配饰")
        acc_menu.setStyleSheet(MENU_STYLE)
        acc_group = QActionGroup(acc_menu)
        for key, label in ACCESSORIES.items():
            a = acc_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.accessory == key)
            a.triggered.connect(lambda _c, k=key: self.set_accessory(k))
            acc_group.addAction(a)

        size_menu = menu.addMenu("📏 调整大小")
        size_menu.setStyleSheet(MENU_STYLE)
        size_group = QActionGroup(size_menu)
        for scale, label in [(3, "小 (3x)"), (4, "中 (4x)"), (5, "大 (5x)")]:
            a = size_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.scale_factor == scale)
            a.triggered.connect(lambda _c, s=scale: self.set_scale_factor(s))
            size_group.addAction(a)

        menu.addSeparator()

        act_quit = menu.addAction("❌ 退出桌宠")
        act_quit.triggered.connect(self.quit_requested.emit)

        menu.exec(global_pos)

    def _set_activity_sync_enabled(self, checked: bool) -> None:
        self.activity_sync_enabled = checked
        self.emote("(•̀ᴗ•́)و" if checked else "(・ω・)", 1.6)
        self.settings_changed.emit()

    def _set_head_magnet_enabled(self, checked: bool) -> None:
        self.head_magnet_enabled = checked
        self.sounds.play("pop", cooldown=0.25, volume_scale=0.80)
        self.emote("(〃´∀｀〃)" if checked else "(・ω・)", 1.6)
        self.settings_changed.emit()

    def _set_window_perch_enabled(self, checked: bool) -> None:
        self.window_perch_enabled = checked
        if not checked and self.surface_mode == "window_top":
            self.return_to_taskbar()
        self.settings_changed.emit()

    def _set_chase_enabled(self, checked: bool) -> None:
        self.chase_enabled = checked
        self.emote("(ΦωΦ)" if checked else "(・ω・)", 1.6)
        self.settings_changed.emit()

    def _set_auto_events_enabled(self, checked: bool) -> None:
        self.auto_events_enabled = checked
        if checked:
            self._event_cooldown = self.rng.uniform(35.0, 65.0)
            self.emote("(*°▽°*) ✧", 1.8)
        else:
            self.emote("(－ω－)", 1.6, style="thought")
        self.settings_changed.emit()

    def _set_snow_enabled(self, checked: bool) -> None:
        self.snow_enabled = checked
        if not checked:
            self.particles.particles = [
                p for p in self.particles.particles if p.kind != "snow"
            ]
        self.settings_changed.emit()
        self.update()

    def _set_sound_enabled(self, checked: bool) -> None:
        self.sound_enabled = checked
        self.sounds.set_enabled(checked)
        if checked:
            self.sounds.play("chime")
        self.settings_changed.emit()

    def _set_bubbles_enabled(self, checked: bool) -> None:
        self.bubbles_enabled = checked
        if not checked:
            self._bubble_text = ""
            self._bubble_icon = None
            self._bubble_timer = 0.0
        self.settings_changed.emit()
        self.update()
