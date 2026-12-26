"""Independent transparent desktop prop widgets for snacks, toys & random events."""

from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .sprites import SpriteCache


def _available_geometry() -> QRect:
    screen = QGuiApplication.primaryScreen()
    if screen is not None:
        return screen.availableGeometry()
    return QRect(0, 0, 1280, 720)


class _BasePropWidget(QWidget):
    """Shared setup for frameless always-on-top translucent desktop props."""

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)


class FoodWidget(_BasePropWidget):
    """A snack (fish, gingerbread, warm milk) dropped onto the taskbar or window top."""

    def __init__(
        self,
        sprite_cache: SpriteCache,
        food_type: str,
        target_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.food_type = (
            food_type if food_type in ("fish", "gingerbread", "milk") else "fish"
        )
        self.scale_factor = max(2, scale)
        self.ground_y = ground_y
        self.bites_remaining = 3
        self.max_bites = 3
        self.landed = False
        self._shake = 0.0
        self._steam_time = 0.0

        self.pixmap = self.sprite_cache.get_prop_pixmap(self.food_type, self.scale_factor)
        self._w = self.pixmap.width() + 28
        self._h = self.pixmap.height() + (38 if self.food_type == "milk" else 22)
        self.resize(self._w, self._h)

        self.pos_x = float(target_x) - self._w / 2.0
        self.pos_y = float(ground_y - 160 - self._h)
        self.vy = 0.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    def step(self, dt: float) -> None:
        if not self.landed:
            self.vy += 1280.0 * dt
            self.pos_y += self.vy * dt
            floor_top = self.ground_y - self._h + 4
            if self.pos_y >= floor_top:
                self.pos_y = floor_top
                if abs(self.vy) > 130.0:
                    self.vy = -self.vy * 0.34
                else:
                    self.vy = 0.0
                    self.landed = True
            self.move(int(self.pos_x), int(self.pos_y))
        if self._shake > 0.0:
            self._shake = max(0.0, self._shake - dt * 4.5)
        if self.food_type == "milk":
            self._steam_time += dt
        self.update()

    def take_bite(self) -> bool:
        self.bites_remaining = max(0, self.bites_remaining - 1)
        self._shake = 1.0
        self.update()
        return self.bites_remaining <= 0

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        floor_top = self.ground_y - self._h + 4
        height_above = max(0.0, floor_top - self.pos_y)
        shadow_scale = max(0.35, 1.0 - height_above / 220.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 16, 26, int(70 * shadow_scale)))
        sw = (self.pixmap.width() * 0.72) * shadow_scale
        sh = 7.0 * shadow_scale
        painter.drawEllipse(QPointF(self._w / 2.0, self._h - 6.0), sw / 2.0, sh / 2.0)

        ratio = max(0.38, self.bites_remaining / self.max_bites)
        draw_w = self.pixmap.width() * ratio
        draw_h = self.pixmap.height() * ratio
        shake_dx = math.sin(self._shake * math.pi * 6.0) * 4.0 * self._shake
        x = (self._w - draw_w) / 2.0 + shake_dx
        y = self._h - 7.0 - draw_h
        painter.drawPixmap(QRectF(x, y, draw_w, draw_h), self.pixmap, QRectF(self.pixmap.rect()))

        if self.food_type == "milk" and self.landed:
            for i in range(3):
                phase = (self._steam_time * 0.9 + i * 0.33) % 1.0
                sx = self._w / 2.0 + (i - 1) * 9 + math.sin(phase * math.tau + i) * 3.5
                sy = y - 2 - phase * 22.0
                alpha = int((1.0 - phase) * 140)
                painter.setBrush(QColor(255, 255, 255, alpha))
                r = 2.6 + phase * 2.2
                painter.drawEllipse(QPointF(sx, sy), r, r * 0.75)


class ButterflyWidget(_BasePropWidget):
    """Gracefully fluttering pastel butterfly that shyly flees the mouse cursor."""

    def __init__(self, sprite_cache: SpriteCache, ground_y: int, scale: int = 3) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self._rng = random.Random()
        self.finished = False
        self._startled = False
        self._age = 0.0
        self._max_age = 11.5

        avail = _available_geometry()
        self._from_left = self._rng.random() < 0.5
        self.facing_left = not self._from_left
        self._p1 = self.sprite_cache.get_prop_pixmap("butterfly_1", self.scale_factor, self.facing_left)
        self._p2 = self.sprite_cache.get_prop_pixmap("butterfly_2", self.scale_factor, self.facing_left)

        self._w = self._p1.width() + 18
        self._h = self._p1.height() + 18
        self.resize(self._w, self._h)

        self.pos_x = float(avail.left() + 40 if self._from_left else avail.right() - self._w - 40)
        self._base_y = float(ground_y - self._rng.randint(85, 130))
        self.pos_y = self._base_y
        self.vx = 68.0 if self._from_left else -68.0
        self.vy = 0.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.PointingHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    @property
    def screen_y(self) -> float:
        return self.pos_y + self._h / 2.0

    def startle(self) -> None:
        if not self._startled:
            self._startled = True
            self.vy = -170.0
            self.vx *= 1.55

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.startle()
            event.accept()

    def step(self, dt: float) -> None:
        self._age += dt
        avail = _available_geometry()

        if self._startled or self._age >= self._max_age:
            self.vy -= 140.0 * dt
            self.pos_x += self.vx * dt + math.sin(self._age * 11.0) * 35.0 * dt
            self.pos_y += self.vy * dt
            if (
                self.pos_y < avail.top() - 40
                or self.pos_x < avail.left() - 60
                or self.pos_x > avail.right() + 60
            ):
                self.finished = True
        else:
            cursor = QCursor.pos()
            cdx = self.screen_x - cursor.x()
            cdy = self.screen_y - cursor.y()
            if math.hypot(cdx, cdy) < 52.0:
                away = 1.0 if cdx >= 0 else -1.0
                self.vx = away * 105.0
                self.facing_left = away < 0
                self._refresh_pixmaps()
                self.pos_y -= 28.0 * dt
            self.pos_x += self.vx * dt
            if self.pos_x < avail.left() + 50:
                self.pos_x = float(avail.left() + 50)
                self.vx = abs(self.vx)
                self.facing_left = False
                self._refresh_pixmaps()
            elif self.pos_x > avail.right() - self._w - 50:
                self.pos_x = float(avail.right() - self._w - 50)
                self.vx = -abs(self.vx)
                self.facing_left = True
                self._refresh_pixmaps()
            self.pos_y = self._base_y + math.sin(self._age * 2.8) * 30.0

        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def _refresh_pixmaps(self) -> None:
        self._p1 = self.sprite_cache.get_prop_pixmap("butterfly_1", self.scale_factor, self.facing_left)
        self._p2 = self.sprite_cache.get_prop_pixmap("butterfly_2", self.scale_factor, self.facing_left)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rate = 18.0 if self._startled else 10.0
        pix = self._p1 if int(self._age * rate) % 2 == 0 else self._p2
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(180, 232, 255, 55))
        painter.drawEllipse(QPointF(self._w / 2.0, self._h / 2.0), pix.width() * 0.56, pix.height() * 0.5)
        painter.drawPixmap(
            (self._w - pix.width()) // 2,
            (self._h - pix.height()) // 2,
            pix,
        )


class YarnBallWidget(_BasePropWidget):
    """Draggable & tossable bouncing yarn ball the cat chases and bats."""

    interacted = Signal()

    def __init__(
        self,
        sprite_cache: SpriteCache,
        start_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self._rng = random.Random()
        self.finished = False
        self._age = 0.0
        self._max_age = 15.0
        self.angle = 0.0

        self.pixmap = self.sprite_cache.get_prop_pixmap("yarn_ball", self.scale_factor)
        self._w = self.pixmap.width() + 40
        self._h = self.pixmap.height() + 22
        self.resize(self._w, self._h)

        self.pos_x = float(start_x) - self._w / 2.0
        self.pos_y = float(ground_y - 140 - self._h)
        self.vx = self._rng.choice([-190.0, 190.0])
        self.vy = -80.0
        self._dragging = False
        self._drag_moved = False
        self._drag_start = QPoint()
        self._drag_offset = QPoint()
        self._last_drag = QPoint()
        self._last_drag_t = time.perf_counter()
        self._drag_vx = 0.0
        self._drag_vy = 0.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.OpenHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    @property
    def screen_y(self) -> float:
        return self.pos_y + self._h / 2.0

    def bat(self, vx: float, vy: float = -260.0) -> None:
        self.vx = max(-580.0, min(580.0, vx))
        self.vy = vy

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_moved = False
            gp = event.globalPosition().toPoint()
            self._drag_start = gp
            self._last_drag = gp
            self._drag_offset = gp - self.pos()
            self._last_drag_t = time.perf_counter()
            self._drag_vx = 0.0
            self._drag_vy = 0.0
            self._age = min(self._age, self._max_age - 9.0)
            self.setCursor(Qt.ClosedHandCursor)
            self.interacted.emit()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            gp = event.globalPosition().toPoint()
            now = time.perf_counter()
            dt = max(0.004, now - self._last_drag_t)
            self._drag_vx = self._drag_vx * 0.4 + ((gp.x() - self._last_drag.x()) / dt) * 0.6
            self._drag_vy = self._drag_vy * 0.4 + ((gp.y() - self._last_drag.y()) / dt) * 0.6
            self._last_drag = gp
            self._last_drag_t = now
            if (gp - self._drag_start).manhattanLength() > 5:
                self._drag_moved = True
            new_pos = gp - self._drag_offset
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(new_pos)
            self._age = min(self._age, self._max_age - 6.0)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            if self._drag_moved:
                self.bat(self._drag_vx * 0.9, max(-750.0, min(400.0, self._drag_vy * 0.8)))
            else:
                self.bat(self._rng.choice([-380.0, 380.0]), -310.0)
            event.accept()

    def step(self, dt: float) -> None:
        if self._dragging:
            self.update()
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return

        avail = _available_geometry()
        floor_top = float(self.ground_y - self._h + 4)

        self.vy += 1200.0 * dt
        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt

        min_x = float(avail.left() - 10)
        max_x = float(avail.right() - self._w + 10)
        if self.pos_x < min_x:
            self.pos_x = min_x
            self.vx = abs(self.vx) * 0.78
        elif self.pos_x > max_x:
            self.pos_x = max_x
            self.vx = -abs(self.vx) * 0.78

        if self.pos_y >= floor_top:
            self.pos_y = floor_top
            if abs(self.vy) > 120.0:
                self.vy = -self.vy * 0.48
            else:
                self.vy = 0.0
            self.vx *= max(0.0, 1.0 - 0.85 * dt)

        radius = max(12.0, self.pixmap.width() / 2.0)
        self.angle += (self.vx * dt / radius) * (180.0 / math.pi)
        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        if self._age > self._max_age - 1.2:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.2))

        floor_top = self.ground_y - self._h + 4
        height_above = max(0.0, floor_top - self.pos_y)
        shadow_scale = max(0.3, 1.0 - height_above / 240.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 16, 26, int(72 * shadow_scale)))
        sw = (self.pixmap.width() * 0.74) * shadow_scale
        painter.drawEllipse(QPointF(self._w / 2.0, self._h - 6.0), sw / 2.0, 3.8 * shadow_scale)

        cx = self._w / 2.0
        cy = self._h - 6.0 - self.pixmap.height() / 2.0
        trail_dir = -1.0 if self.vx >= 0 else 1.0
        thread = QPainterPath()
        thread.moveTo(cx, cy + self.pixmap.height() * 0.28)
        thread.cubicTo(
            cx + trail_dir * 14,
            cy + self.pixmap.height() * 0.45,
            cx + trail_dir * 20,
            cy + 4,
            cx + trail_dir * 28,
            cy + self.pixmap.height() * 0.36,
        )
        painter.setPen(QPen(QColor("#e85d88"), 2.4, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(thread)

        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self.angle)
        painter.drawPixmap(
            -self.pixmap.width() // 2,
            -self.pixmap.height() // 2,
            self.pixmap,
        )
        painter.restore()


class GiftWidget(_BasePropWidget):
    """Christmas gift box descending smoothly under a striped parachute."""

    def __init__(
        self,
        sprite_cache: SpriteCache,
        target_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self.landed = False
        self.opened = False
        self._age = 0.0

        self.box_pix = self.sprite_cache.get_prop_pixmap("gift_box", self.scale_factor)
        self.chute_pix = self.sprite_cache.get_prop_pixmap("parachute", self.scale_factor)

        self._w = max(self.box_pix.width(), self.chute_pix.width()) + 30
        self._h = self.chute_pix.height() + self.box_pix.height() + 34
        self.resize(self._w, self._h)

        self._anchor_x = float(target_x) - self._w / 2.0
        self.pos_x = self._anchor_x
        self.pos_y = float(max(10, ground_y - 300 - self._h))
        self.move(int(self.pos_x), int(self.pos_y))
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    def open_gift(self) -> None:
        self.opened = True

    def step(self, dt: float) -> None:
        self._age += dt
        floor_top = float(self.ground_y - self._h + 4)
        if not self.landed:
            self.pos_y += 72.0 * dt
            self.pos_x = self._anchor_x + math.sin(self._age * 2.8) * 18.0
            if self.pos_y >= floor_top:
                self.pos_y = floor_top
                self.landed = True
                self.pos_x = self._anchor_x
            self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        floor_top = self.ground_y - self._h + 4
        height_above = max(0.0, floor_top - self.pos_y)
        shadow_scale = max(0.25, 1.0 - height_above / 320.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 16, 26, int(72 * shadow_scale)))
        sw = (self.box_pix.width() * 0.78) * shadow_scale
        painter.drawEllipse(QPointF(self._w / 2.0, self._h - 6.0), sw / 2.0, 4.0 * shadow_scale)

        cx = self._w / 2.0
        box_x = cx - self.box_pix.width() / 2.0
        box_y = self._h - 7.0 - self.box_pix.height()

        if not self.landed:
            painter.save()
            sway_angle = math.sin(self._age * 2.8) * 11.0
            painter.translate(cx, 10)
            painter.rotate(sway_angle)
            painter.translate(-cx, -10)

            chute_x = cx - self.chute_pix.width() / 2.0
            chute_y = 6.0
            painter.setPen(QPen(QColor("#fff5e6"), 1.6))
            painter.drawLine(
                QPointF(chute_x + 6, chute_y + self.chute_pix.height() - 10),
                QPointF(box_x + 8, box_y + 8),
            )
            painter.drawLine(
                QPointF(chute_x + self.chute_pix.width() - 6, chute_y + self.chute_pix.height() - 10),
                QPointF(box_x + self.box_pix.width() - 8, box_y + 8),
            )
            painter.drawPixmap(int(chute_x), int(chute_y), self.chute_pix)
            painter.drawPixmap(int(box_x), int(box_y), self.box_pix)
            painter.restore()
        else:
            hop = abs(math.sin(self._age * 5.0)) * 3.5
            painter.drawPixmap(int(box_x), int(box_y - hop), self.box_pix)


class TeaserWandWidget(_BasePropWidget):
    """
    Cute wooden cat teaser wand (逗猫棒) with curved dangling string & spring-pendulum feather.

    - manual_mode=True: follows user's cursor cleanly with WA_TransparentForMouseEvents!
    - manual_mode=False: dips in autonomously above the taskbar and sways playfully;
      clicking it seamlessly transfers control to manual cursor mode!
    """

    taken_over = Signal()

    def __init__(
        self,
        sprite_cache: SpriteCache,
        start_x: int,
        ground_y: int,
        manual_mode: bool = False,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.manual_mode = manual_mode
        self.finished = False
        self._age = 0.0
        self._max_age = 9999.0 if manual_mode else 11.5

        if manual_mode:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        else:
            self.setCursor(Qt.PointingHandCursor)

        self.feather_pix = self.sprite_cache.get_prop_pixmap("wand_feather", max(2, scale))
        self._w = 190
        self._h = 175
        self.resize(self._w, self._h)

        # Anchor inside widget where wand tip lives
        self._tip_local_x = self._w * 0.42
        self._tip_local_y = 58.0
        self._string_len = 66.0

        self.tip_x = float(start_x)
        self.tip_y = float(ground_y - 125)
        self._last_tip_x = self.tip_x
        self._last_tip_y = self.tip_y
        self._angle = 0.25
        self._angular_vel = 0.0
        self._feather_x = self.tip_x
        self._feather_y = self.tip_y + self._string_len

        self.move(int(self.tip_x - self._tip_local_x), int(self.tip_y - self._tip_local_y))
        self.show()

    @property
    def feather_screen_x(self) -> float:
        return self._feather_x

    @property
    def feather_screen_y(self) -> float:
        return self._feather_y

    def bat_feather(self, dir_sign: float) -> None:
        """Apply an energetic swat impulse when the cat paws the feather."""
        self._angular_vel += dir_sign * 9.5

    def take_over(self) -> None:
        """Seamlessly transfer an autonomous wand into manual cursor-following mode."""
        if self.manual_mode:
            return
        self.manual_mode = True
        self._max_age = 9999.0
        self.unsetCursor()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.taken_over.emit()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.manual_mode:
            self.take_over()
            event.accept()
            return
        event.ignore()

    def step(self, dt: float) -> None:
        self._age += dt
        if not self.manual_mode and self._age >= self._max_age:
            self.finished = True
            return

        avail = _available_geometry()
        if self.manual_mode:
            cursor = QCursor.pos()
            target_x = float(max(avail.left() + 30, min(avail.right() - 30, cursor.x())))
            target_y = float(max(avail.top() + 50, min(avail.bottom() - 95, cursor.y())))
        else:
            # Gentle autonomous teasing figure-8 above the taskbar
            target_x = self.tip_x + math.sin(self._age * 2.1) * 95.0 * dt
            target_x = max(avail.left() + 90, min(avail.right() - 90, target_x))
            target_y = float(self.ground_y - 125 + math.sin(self._age * 3.4) * 20.0)
            if self._age > self._max_age - 1.2:
                target_y -= 130.0 * dt

        lerp = min(1.0, dt * (15.0 if self.manual_mode else 8.0))
        self._last_tip_x = self.tip_x
        self._last_tip_y = self.tip_y
        self.tip_x += (target_x - self.tip_x) * lerp
        self.tip_y += (target_y - self.tip_y) * lerp

        # Spring pendulum dynamics driven by wand tip acceleration
        vx = (self.tip_x - self._last_tip_x) / max(0.004, dt)
        vx = max(-1400.0, min(1400.0, vx))
        drive = max(-18.0, min(18.0, -vx * 0.018))
        spring_k = 18.0
        damping = 3.2
        acc = -spring_k * math.sin(self._angle) + drive * math.cos(self._angle)
        self._angular_vel += acc * dt
        self._angular_vel *= max(0.0, 1.0 - damping * dt)
        self._angle = max(-1.25, min(1.25, self._angle + self._angular_vel * dt))

        fx_local = self._tip_local_x + math.sin(self._angle) * self._string_len
        fy_local = self._tip_local_y + math.cos(self._angle) * self._string_len
        self._feather_x = self.tip_x - self._tip_local_x + fx_local
        self._feather_y = self.tip_y - self._tip_local_y + fy_local

        self.move(int(self.tip_x - self._tip_local_x), int(self.tip_y - self._tip_local_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        if not self.manual_mode and self._age > self._max_age - 1.0:
            painter.setOpacity(max(0.0, (self._max_age - self._age)))

        tx = self._tip_local_x
        ty = self._tip_local_y

        # Handle end (held off to upper-right)
        hx = tx + 68.0
        hy = ty - 42.0

        # Draw wooden stick with warm outline
        painter.setPen(QPen(QColor("#3d251b"), 6.4, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(hx, hy), QPointF(tx, ty))
        painter.setPen(QPen(QColor("#c98e5b"), 3.6, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(hx, hy), QPointF(tx, ty))
        # Cute coral grip wrap
        painter.setPen(QPen(QColor("#e85d75"), 5.2, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(hx, hy), QPointF(hx - 16, hy + 10))

        # Curved springy string from wand tip to feather
        fx = tx + math.sin(self._angle) * self._string_len
        fy = ty + math.cos(self._angle) * self._string_len
        ctrl_x = (tx + fx) / 2.0 + math.sin(self._angle * 1.4) * 14.0
        ctrl_y = (ty + fy) / 2.0 + 10.0

        string_path = QPainterPath()
        string_path.moveTo(tx, ty)
        string_path.quadTo(ctrl_x, ctrl_y, fx, fy)
        painter.setPen(QPen(QColor("#fff5e6"), 2.0, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(string_path)

        # Tiny glowing attachment dot on tip
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#ffd859"))
        painter.drawEllipse(QPointF(tx, ty), 3.4, 3.4)

        # Rotating fluffy pixel feather
        painter.save()
        painter.translate(fx, fy)
        painter.rotate(-math.degrees(self._angle) * 0.85)
        painter.drawPixmap(
            -self.feather_pix.width() // 2,
            -4,
            self.feather_pix,
        )
        painter.restore()


class PaperPlaneWidget(_BasePropWidget):
    """Gliding pixel paper airplane toy (纸飞机) that swoops across the desktop."""

    interacted = Signal()

    def __init__(
        self,
        sprite_cache: SpriteCache,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self.finished = False
        self._age = 0.0
        self._max_age = 14.5
        self._rng = random.Random()
        self._dragging = False
        self._drag_offset = QPoint()
        self._last_drag_pos = QPoint()
        self._drag_vx = 0.0
        self._drag_vy = 0.0

        self.pix_right = self.sprite_cache.get_prop_pixmap("paper_plane", self.scale_factor, False)
        self.pix_left = self.sprite_cache.get_prop_pixmap("paper_plane", self.scale_factor, True)
        self._w = max(self.pix_right.width(), self.pix_right.height()) + 34
        self._h = self._w
        self.resize(self._w, self._h)

        avail = _available_geometry()
        go_right = self._rng.random() < 0.55
        self.vx = 215.0 if go_right else -215.0
        self.vy = -40.0
        self.pos_x = float(avail.left() + 40 if go_right else avail.right() - self._w - 40)
        self.pos_y = float(max(avail.top() + 80, ground_y - self._rng.randint(155, 250)))
        self._base_y = self.pos_y
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.OpenHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    @property
    def screen_y(self) -> float:
        return self.pos_y + self._h / 2.0

    def bat(self, vx: float, vy: float) -> None:
        self.vx = max(-360.0, min(360.0, vx))
        self.vy = max(-290.0, min(140.0, vy))
        self._base_y = max(_available_geometry().top() + 90.0, min(self.ground_y - 110.0, self.pos_y - 30.0))
        self._age = max(0.0, self._age - 2.2)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            gpos = event.globalPosition().toPoint()
            self._drag_offset = gpos - self.pos()
            self._last_drag_pos = gpos
            self._drag_vx = 0.0
            self._drag_vy = 0.0
            self._age = min(self._age, self._max_age - 9.0)
            self.interacted.emit()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            gpos = event.globalPosition().toPoint()
            self._drag_vx = (gpos.x() - self._last_drag_pos.x()) * 42.0
            self._drag_vy = (gpos.y() - self._last_drag_pos.y()) * 42.0
            self._last_drag_pos = gpos
            np = gpos - self._drag_offset
            self.pos_x = float(np.x())
            self.pos_y = float(np.y())
            self.move(np)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            if abs(self._drag_vx) > 60:
                self.vx = max(-380.0, min(380.0, self._drag_vx))
                self.vy = max(-240.0, min(220.0, self._drag_vy))
            else:
                self.vx = 240.0 if self.vx >= 0 else -240.0
                self.vy = -80.0
            self._base_y = max(_available_geometry().top() + 80.0, min(self.ground_y - 105.0, self.pos_y))
            event.accept()

    def step(self, dt: float) -> None:
        if self._dragging:
            self.update()
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return

        avail = _available_geometry()
        target_vy = math.sin(self._age * 2.2) * 58.0 + (self._base_y - self.pos_y) * 1.1
        self.vy += (target_vy - self.vy) * min(1.0, dt * 3.0)
        cruise = 205.0 if self.vx >= 0 else -205.0
        self.vx += (cruise - self.vx) * min(1.0, dt * 0.8)

        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt

        if self.pos_x < avail.left() + 8:
            self.pos_x = float(avail.left() + 8)
            self.vx = abs(self.vx)
        elif self.pos_x > avail.right() - self._w - 8:
            self.pos_x = float(avail.right() - self._w - 8)
            self.vx = -abs(self.vx)

        min_y = float(avail.top() + 30)
        max_y = float(self.ground_y - self._h - 18)
        if self.pos_y < min_y:
            self.pos_y = min_y
            self.vy = abs(self.vy) * 0.5
        elif self.pos_y > max_y:
            self.pos_y = max_y
            self.vy = -abs(self.vy) * 0.7 - 55.0

        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._age > self._max_age - 1.4:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.4))

        cx = self._w / 2.0
        cy = self._h / 2.0
        facing_right = self.vx >= 0
        pix = self.pix_right if facing_right else self.pix_left
        ang = math.degrees(math.atan2(self.vy, abs(self.vx) + 1.0))
        ang = max(-28.0, min(28.0, ang))
        if not facing_right:
            ang = -ang

        trail_dir = -1.0 if facing_right else 1.0
        painter.setPen(QPen(QColor(255, 255, 255, 130), 2.0, Qt.DashLine, Qt.RoundCap))
        painter.drawLine(
            QPointF(cx + trail_dir * 16, cy + 2),
            QPointF(cx + trail_dir * 34, cy - self.vy * 0.08 + 2),
        )

        painter.save()
        painter.translate(cx, cy)
        painter.rotate(ang)
        painter.drawPixmap(-pix.width() // 2, -pix.height() // 2, pix)
        painter.restore()


class PlaybarWidget(QWidget):
    """Sleek translucent floating Mini Toy Bar HUD for Playtime / Game Mode."""

    toy_selected = Signal(str)
    close_requested = Signal()

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        card = QWidget(self)
        card.setObjectName("playbarCard")
        card.setStyleSheet(
            """
            QWidget#playbarCard {
                background-color: rgba(24, 28, 38, 228);
                border: 1px solid rgba(255, 255, 255, 48);
                border-radius: 16px;
            }
            QPushButton {
                background-color: rgba(255, 255, 255, 20);
                color: #f6f2eb;
                border: 1px solid rgba(255, 255, 255, 34);
                border-radius: 10px;
                padding: 7px 12px;
                font-family: "Microsoft YaHei UI", sans-serif;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(246, 166, 86, 225);
                color: #261b18;
                border-color: rgba(246, 166, 86, 255);
            }
            QPushButton#exitBtn {
                background-color: rgba(235, 87, 87, 48);
                border-color: rgba(235, 87, 87, 92);
            }
            QPushButton#exitBtn:hover {
                background-color: rgba(235, 87, 87, 225);
                color: #ffffff;
            }
            QLabel#hintLbl {
                color: rgba(220, 225, 238, 185);
                font-family: "Microsoft YaHei UI", sans-serif;
                font-size: 11px;
            }
            """
        )

        cv = QVBoxLayout(card)
        cv.setContentsMargins(14, 10, 14, 8)
        cv.setSpacing(6)

        row = QHBoxLayout()
        row.setSpacing(8)
        buttons = [
            ("wand", "1  🪶 逗猫棒"),
            ("yarn", "2  🧶 毛线球"),
            ("plane", "3  ✈️ 纸飞机"),
            ("butterfly", "4  🦋 蝴蝶"),
            ("fish", "5  🐟 小鱼干"),
            ("box", "6  📦 纸箱"),
        ]
        for key, label in buttons:
            btn = QPushButton(label, card)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.clicked.connect(lambda _c=False, k=key: self.toy_selected.emit(k))
            row.addWidget(btn)

        exit_btn = QPushButton("0 / Esc 收起", card)
        exit_btn.setObjectName("exitBtn")
        exit_btn.setFocusPolicy(Qt.NoFocus)
        exit_btn.clicked.connect(self.close_requested.emit)
        row.addWidget(exit_btn)
        cv.addLayout(row)

        hint = QLabel("🎮 游乐场模式 · 本栏聚焦时按 1~6 / Esc 切道具 · 全局 Ctrl+Alt+1~6 / Ctrl+Alt+W / Ctrl+Alt+P", card)
        hint.setObjectName("hintLbl")
        hint.setAlignment(Qt.AlignCenter)
        cv.addWidget(hint)

        outer.addWidget(card)
        self.adjustSize()
        self.reposition()

    def reposition(self) -> None:
        avail = _available_geometry()
        x = int(avail.center().x() - self.width() / 2.0)
        y = int(avail.bottom() - self.height() - 125)
        self.move(max(avail.left() + 12, x), max(avail.top() + 20, y))

    def keyPressEvent(self, event) -> None:
        mapping = {
            Qt.Key_1: "wand",
            Qt.Key_2: "yarn",
            Qt.Key_3: "plane",
            Qt.Key_4: "butterfly",
            Qt.Key_5: "fish",
            Qt.Key_6: "box",
        }
        key = event.key()
        if key in mapping:
            self.toy_selected.emit(mapping[key])
            event.accept()
            return
        if key in (Qt.Key_0, Qt.Key_Escape):
            self.close_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class SoapBubbleWidget(_BasePropWidget):
    """Floating iridescent soap bubble (肥皂泡) that both 小白 and user can pop!"""

    popped_by_user = Signal(float, float)

    def __init__(
        self,
        sprite_cache: SpriteCache,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self.finished = False
        self._age = 0.0
        self._max_age = 14.0
        self._rng = random.Random()

        self.pix = self.sprite_cache.get_prop_pixmap("soap_bubble", self.scale_factor)
        self._w = self.pix.width() + 14
        self._h = self.pix.height() + 14
        self.resize(self._w, self._h)

        avail = _available_geometry()
        go_right = self._rng.random() < 0.55
        self.vx = self._rng.uniform(34.0, 56.0) * (1.0 if go_right else -1.0)
        self.pos_x = float(self._rng.randint(avail.left() + 80, max(avail.left() + 120, avail.right() - 120)))
        self.pos_y = float(max(avail.top() + 90, ground_y - self._rng.randint(120, 210)))
        self._base_y = self.pos_y
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.PointingHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    @property
    def screen_y(self) -> float:
        return self.pos_y + self._h / 2.0

    def pop(self) -> None:
        self.finished = True
        self.hide()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.finished:
            sx, sy = self.screen_x, self.screen_y
            self.pop()
            self.popped_by_user.emit(sx, sy)
            event.accept()

    def step(self, dt: float) -> None:
        if self.finished:
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return

        avail = _available_geometry()
        self.pos_x += self.vx * dt
        self._base_y += math.sin(self._age * 0.9) * 10.0 * dt
        self.pos_y = self._base_y + math.sin(self._age * 2.6) * 14.0

        if self.pos_x < avail.left() + 18:
            self.pos_x = float(avail.left() + 18)
            self.vx = abs(self.vx)
        elif self.pos_x > avail.right() - self._w - 18:
            self.pos_x = float(avail.right() - self._w - 18)
            self.vx = -abs(self.vx)

        min_y = float(avail.top() + 45)
        max_y = float(self.ground_y - self._h - 55)
        self._base_y = max(min_y, min(max_y, self._base_y))
        self.pos_y = max(min_y, min(max_y, self.pos_y))

        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._age > self._max_age - 1.2:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.2))
        sx = 1.0 + math.sin(self._age * 3.8) * 0.04
        sy = 1.0 - math.sin(self._age * 3.8) * 0.04
        cx, cy = self._w / 2.0, self._h / 2.0
        painter.translate(cx, cy)
        painter.scale(sx, sy)
        painter.drawPixmap(-self.pix.width() // 2, -self.pix.height() // 2, self.pix)


class SmallGiftWidget(_BasePropWidget):
    """Tiny treasure (flower/shell/acorn/feather) that 小白 proudly brings beside itself."""

    collected = Signal()

    def __init__(
        self,
        sprite_cache: SpriteCache,
        gift_kind: str,
        target_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        valid_kinds = ("gift_flower", "gift_shell", "gift_acorn", "gift_feather")
        self.gift_kind = gift_kind if gift_kind in valid_kinds else "gift_flower"
        self.scale_factor = max(2, scale)
        self.ground_y = ground_y
        self.finished = False
        self._age = 0.0
        self._max_age = 22.0

        self.pix = self.sprite_cache.get_prop_pixmap(self.gift_kind, self.scale_factor)
        self._w = self.pix.width() + 28
        self._h = self.pix.height() + 28
        self.resize(self._w, self._h)

        self.pos_x = float(target_x) - self._w / 2.0
        self.pos_y = float(ground_y - self._h + 2)
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.PointingHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.finished:
            self.finished = True
            self.hide()
            self.collected.emit()
            event.accept()

    def step(self, dt: float) -> None:
        if self.finished:
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._age > self._max_age - 1.5:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.5))

        bob = math.sin(self._age * 3.4) * 2.5
        pulse = 0.5 + 0.5 * math.sin(self._age * 4.6)

        # Ground shadow
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 16, 26, 65))
        painter.drawEllipse(
            QPointF(self._w / 2.0, self._h - 6.0), self.pix.width() * 0.38, 3.2
        )

        # Soft inviting sparkle halo
        painter.setBrush(QColor(255, 240, 160, int(35 + 45 * pulse)))
        painter.drawEllipse(
            QPointF(self._w / 2.0, self._h / 2.0 + bob * 0.5),
            self.pix.width() * 0.62,
            self.pix.height() * 0.62,
        )

        x = (self._w - self.pix.width()) // 2
        y = int(self._h - 8 - self.pix.height() + bob)
        painter.drawPixmap(x, y, self.pix)


class CanWidget(_BasePropWidget):
    """Sealed fish tin can that pops open after 3 friendly user clicks!"""

    tapped = Signal(int)  # remaining clicks
    opened_signal = Signal()

    def __init__(
        self,
        sprite_cache: SpriteCache,
        target_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.scale_factor = max(2, scale)
        self.ground_y = ground_y
        self.finished = False
        self.opened = False
        self.clicks_needed = 3
        self.clicks = 0
        self._shake = 0.0
        self._age = 0.0
        self._max_age = 22.0

        self.closed_pix = self.sprite_cache.get_prop_pixmap("prop_can_closed", self.scale_factor)
        self.open_pix = self.sprite_cache.get_prop_pixmap("prop_can_open", self.scale_factor)
        self._w = max(self.closed_pix.width(), self.open_pix.width()) + 30
        self._h = max(self.closed_pix.height(), self.open_pix.height()) + 24
        self.resize(self._w, self._h)

        self.pos_x = float(target_x) - self._w / 2.0
        self.pos_y = float(ground_y - self._h + 2)
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.PointingHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    def click_can(self) -> None:
        """Advance opening progress (also callable directly in headless tests)."""
        if self.opened or self.finished:
            return
        self.clicks += 1
        self._shake = 1.0
        self._age = min(self._age, self._max_age - 12.0)
        rem = max(0, self.clicks_needed - self.clicks)
        if rem <= 0:
            self.opened = True
            self.unsetCursor()
            self._max_age = self._age + 12.0
            self.opened_signal.emit()
        else:
            self.tapped.emit(rem)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.opened and not self.finished:
            self.click_can()
            event.accept()

    def step(self, dt: float) -> None:
        if self.finished:
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return
        if self._shake > 0.0:
            self._shake = max(0.0, self._shake - dt * 4.2)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._age > self._max_age - 1.5:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.5))

        pix = self.open_pix if self.opened else self.closed_pix
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 16, 26, 72))
        painter.drawEllipse(
            QPointF(self._w / 2.0, self._h - 6.0), pix.width() * 0.42, 3.5
        )

        shake_dx = math.sin(self._shake * math.pi * 6.0) * 4.5 * self._shake
        x = int((self._w - pix.width()) / 2.0 + shake_dx)
        y = int(self._h - 7.0 - pix.height())
        painter.drawPixmap(x, y, pix)

        # Tiny inviting progress pips when sealed
        if not self.opened:
            dot_y = max(4.0, y - 9.0)
            start_x = self._w / 2.0 - (self.clicks_needed - 1) * 5.0
            for i in range(self.clicks_needed):
                filled = i < self.clicks
                painter.setPen(QPen(QColor("#263842"), 1.0))
                painter.setBrush(QColor("#ffd94a" if filled else "#ffffff"))
                painter.drawEllipse(QPointF(start_x + i * 10.0, dot_y), 3.0, 3.0)


class BellBallWidget(_BasePropWidget):
    """Bouncy golden jingle ball the user can toss for 小白 to sprint & fetch back!"""

    interacted = Signal()
    thrown_by_user = Signal(float)  # origin screen X to bring the ball back to

    def __init__(
        self,
        sprite_cache: SpriteCache,
        start_x: int,
        ground_y: int,
        scale: int = 3,
    ) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.ground_y = ground_y
        self.scale_factor = max(2, scale)
        self.finished = False
        self.carried_by_cat = False
        self._age = 0.0
        self._max_age = 24.0
        self.angle = 0.0

        self.pixmap = self.sprite_cache.get_prop_pixmap("bell_ball", self.scale_factor)
        self._w = self.pixmap.width() + 26
        self._h = self.pixmap.height() + 20
        self.resize(self._w, self._h)

        self.pos_x = float(start_x) - self._w / 2.0
        self.pos_y = float(ground_y - self._h + 2)
        self.vx = 0.0
        self.vy = 0.0
        self._dragging = False
        self._drag_moved = False
        self._drag_start = QPoint()
        self._drag_offset = QPoint()
        self._last_drag = QPoint()
        self._last_drag_t = time.perf_counter()
        self._drag_vx = 0.0
        self._drag_vy = 0.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.setCursor(Qt.OpenHandCursor)
        self.show()

    @property
    def screen_x(self) -> float:
        return self.pos_x + self._w / 2.0

    @property
    def screen_y(self) -> float:
        return self.pos_y + self._h / 2.0

    def bat(self, vx: float, vy: float = -220.0) -> None:
        self.carried_by_cat = False
        self.vx = max(-620.0, min(620.0, vx))
        self.vy = vy

    def follow_cat_mouth(self, mouth_x: float, mouth_y: float) -> None:
        self.carried_by_cat = True
        self.vx = 0.0
        self.vy = 0.0
        self.pos_x = mouth_x - self._w / 2.0
        self.pos_y = mouth_y - self._h / 2.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def drop_at(self, drop_x: float) -> None:
        self.carried_by_cat = False
        self.pos_x = drop_x - self._w / 2.0
        self.vy = -120.0
        self.vx = 0.0
        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.carried_by_cat = False
            self._dragging = True
            self._drag_moved = False
            gp = event.globalPosition().toPoint()
            self._drag_start = gp
            self._last_drag = gp
            self._drag_offset = gp - self.pos()
            self._last_drag_t = time.perf_counter()
            self._drag_vx = 0.0
            self._drag_vy = 0.0
            self._age = min(self._age, self._max_age - 14.0)
            self.setCursor(Qt.ClosedHandCursor)
            self.interacted.emit()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            gp = event.globalPosition().toPoint()
            now = time.perf_counter()
            dt = max(0.004, now - self._last_drag_t)
            self._drag_vx = self._drag_vx * 0.4 + ((gp.x() - self._last_drag.x()) / dt) * 0.6
            self._drag_vy = self._drag_vy * 0.4 + ((gp.y() - self._last_drag.y()) / dt) * 0.6
            self._last_drag = gp
            self._last_drag_t = now
            if (gp - self._drag_start).manhattanLength() > 5:
                self._drag_moved = True
            new_pos = gp - self._drag_offset
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(new_pos)
            self._age = min(self._age, self._max_age - 14.0)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            origin_x = float(self._drag_start.x())
            if self._drag_moved:
                self.bat(self._drag_vx * 0.9, max(-720.0, min(380.0, self._drag_vy * 0.8)))
            else:
                avail = _available_geometry()
                dir_sign = 1.0 if self.screen_x < avail.center().x() else -1.0
                self.bat(dir_sign * 420.0, -320.0)
            self.thrown_by_user.emit(origin_x)
            event.accept()

    def step(self, dt: float) -> None:
        if self._dragging or self.carried_by_cat:
            self.update()
            return
        self._age += dt
        if self._age >= self._max_age:
            self.finished = True
            return

        avail = _available_geometry()
        floor_top = float(self.ground_y - self._h + 4)

        self.vy += 1200.0 * dt
        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt

        min_x = float(avail.left() - 6)
        max_x = float(avail.right() - self._w + 6)
        if self.pos_x < min_x:
            self.pos_x = min_x
            self.vx = abs(self.vx) * 0.72
        elif self.pos_x > max_x:
            self.pos_x = max_x
            self.vx = -abs(self.vx) * 0.72

        if self.pos_y >= floor_top:
            self.pos_y = floor_top
            if abs(self.vy) > 120.0:
                self.vy = -self.vy * 0.52
            else:
                self.vy = 0.0
            self.vx *= max(0.0, 1.0 - 0.9 * dt)

        radius = max(10.0, self.pixmap.width() / 2.0)
        self.angle += (self.vx * dt / radius) * (180.0 / math.pi)
        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if not self.carried_by_cat and self._age > self._max_age - 1.4:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.4))

        if not self.carried_by_cat:
            floor_top = self.ground_y - self._h + 4
            height_above = max(0.0, floor_top - self.pos_y)
            shadow_scale = max(0.3, 1.0 - height_above / 240.0)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(20, 16, 26, int(68 * shadow_scale)))
            painter.drawEllipse(
                QPointF(self._w / 2.0, self._h - 6.0),
                (self.pixmap.width() * 0.36) * shadow_scale,
                3.4 * shadow_scale,
            )

        cx = self._w / 2.0
        cy = self._h - 6.0 - self.pixmap.height() / 2.0
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self.angle)
        painter.drawPixmap(
            -self.pixmap.width() // 2,
            -self.pixmap.height() // 2,
            self.pixmap,
        )
        painter.restore()


class RainCloudWidget(_BasePropWidget):
    """Floating drizzle cloud above 小白; clicking it pops a pastel pixel rainbow!"""

    cleared = Signal()

    def __init__(self, sprite_cache: SpriteCache, scale: int = 3) -> None:
        super().__init__()
        self.sprite_cache = sprite_cache
        self.scale_factor = max(2, scale)
        self.finished = False
        self.rainbow_mode = False
        self._age = 0.0
        self._rainbow_age = 0.0
        self._max_age = 20.0

        self.cloud_pix = self.sprite_cache.get_prop_pixmap("rain_cloud", self.scale_factor)
        self.rainbow_pix = self.sprite_cache.get_prop_pixmap("rainbow", self.scale_factor)
        self._w = max(self.cloud_pix.width(), self.rainbow_pix.width()) + 26
        self._h = max(self.cloud_pix.height(), self.rainbow_pix.height()) + 44
        self.resize(self._w, self._h)

        self.pos_x = 0.0
        self.pos_y = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.show()

    def follow_anchor(self, center_x: float, head_top_y: float) -> None:
        self.pos_x = center_x - self._w / 2.0
        self.pos_y = head_top_y - self._h + 26.0
        self.move(int(self.pos_x), int(self.pos_y))

    def clear_into_rainbow(self) -> None:
        if self.rainbow_mode or self.finished:
            return
        self.rainbow_mode = True
        self._rainbow_age = 0.0
        self.unsetCursor()
        self.cleared.emit()
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.rainbow_mode and not self.finished:
            self.clear_into_rainbow()
            event.accept()

    def step(self, dt: float) -> None:
        if self.finished:
            return
        self._age += dt
        if self.rainbow_mode:
            self._rainbow_age += dt
            if self._rainbow_age >= 3.5:
                self.finished = True
        elif self._age >= self._max_age:
            self.finished = True
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        if self.rainbow_mode:
            if self._rainbow_age > 2.4:
                painter.setOpacity(max(0.0, (3.5 - self._rainbow_age) / 1.1))
            bob = math.sin(self._rainbow_age * 3.0) * 2.5
            rx = (self._w - self.rainbow_pix.width()) // 2
            ry = int(10 + bob)
            painter.drawPixmap(rx, ry, self.rainbow_pix)
            # Subtle pastel shimmer dots around rainbow
            painter.setPen(Qt.NoPen)
            for i in range(4):
                phase = (self._rainbow_age * 2.4 + i * 0.25) % 1.0
                sx = rx + (i + 0.5) * (self.rainbow_pix.width() / 4.0)
                sy = ry + 6 + math.sin(phase * math.tau) * 5.0
                painter.setBrush(QColor(255, 250, 200, int(120 + 120 * math.sin(phase * math.pi))))
                painter.drawRect(int(sx), int(sy), 3, 3)
            return

        if self._age > self._max_age - 1.6:
            painter.setOpacity(max(0.0, (self._max_age - self._age) / 1.6))

        bob = math.sin(self._age * 2.4) * 2.0
        cx = (self._w - self.cloud_pix.width()) // 2
        cy = int(8 + bob)
        painter.drawPixmap(cx, cy, self.cloud_pix)

        # Tiny falling sky-blue pixel raindrops below cloud
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#80cfff"))
        drop_base_y = cy + self.cloud_pix.height() - 4
        for i in range(5):
            phase = (self._age * 1.9 + i * 0.21) % 1.0
            dx = cx + 8 + i * ((self.cloud_pix.width() - 16) / 4.0)
            dy = drop_base_y + phase * 32.0
            painter.drawRect(int(dx), int(dy), 2, 6)
