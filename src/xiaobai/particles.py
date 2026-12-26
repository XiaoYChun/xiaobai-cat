"""Lightweight 60 FPS particle system for desktop pet visual effects."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap


@dataclass
class Particle:
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    age: float = 0.0
    lifetime: float = 1.0
    size: float = 4.0
    color: QColor | None = None
    text: str = ""
    phase: float = 0.0
    angle: float = 0.0
    spin: float = 0.0


class ParticleSystem:
    """Manages hearts, Zzz, dust, crumbs, sweat, snow, sparkles, confetti, steam, music & meteors."""

    def __init__(
        self,
        heart_pixmap: QPixmap | None = None,
        star_pixmap: QPixmap | None = None,
    ) -> None:
        self.particles: list[Particle] = []
        self.heart_pixmap = heart_pixmap
        self.star_pixmap = star_pixmap
        self._rng = random.Random()

    def spawn_emote_icon(self, x: float, y: float, pixmap: QPixmap) -> None:
        """Float a crisp pixel emote icon (e.g. anger mark or star) upward with soft fade."""
        self.particles.append(
            Particle(
                kind="emote_icon",
                x=x,
                y=y,
                vx=self._rng.uniform(-8, 8),
                vy=-36.0,
                lifetime=0.88,
                size=1.0,
                phase=self._rng.uniform(0, math.tau),
                color=None,
                text="",
                angle=0.0,
                spin=0.0,
            )
        )
        # Store icon temporarily on particle via private attr
        self.particles[-1]._icon = pixmap  # type: ignore[attr-defined]

    def set_heart_pixmap(self, pixmap: QPixmap) -> None:
        self.heart_pixmap = pixmap

    def set_star_pixmap(self, pixmap: QPixmap) -> None:
        self.star_pixmap = pixmap

    def clear(self) -> None:
        self.particles.clear()

    def spawn_heart(self, x: float, y: float) -> None:
        self.particles.append(
            Particle(
                kind="heart",
                x=x + self._rng.uniform(-12, 12),
                y=y,
                vx=self._rng.uniform(-12, 12),
                vy=self._rng.uniform(-60, -38),
                lifetime=self._rng.uniform(0.95, 1.35),
                size=self._rng.uniform(0.85, 1.15),
                phase=self._rng.uniform(0, math.tau),
            )
        )

    def spawn_music(self, x: float, y: float) -> None:
        colors = [QColor("#ff8fab"), QColor("#ffd166"), QColor("#72efdd"), QColor("#c792ea")]
        self.particles.append(
            Particle(
                kind="music",
                x=x + self._rng.uniform(-10, 10),
                y=y,
                vx=self._rng.uniform(-10, 14),
                vy=self._rng.uniform(-44, -30),
                lifetime=self._rng.uniform(1.1, 1.5),
                size=self._rng.uniform(12, 16),
                color=self._rng.choice(colors),
                text=self._rng.choice(["♪", "♫"]),
                phase=self._rng.uniform(0, math.tau),
            )
        )

    def spawn_zzz(self, x: float, y: float, big: bool = False) -> None:
        self.particles.append(
            Particle(
                kind="zzz",
                x=x,
                y=y,
                vx=self._rng.uniform(8, 16),
                vy=self._rng.uniform(-34, -24),
                lifetime=1.7,
                size=14 if big else 10,
                color=QColor(173, 210, 255),
                text="Z" if big else "z",
                phase=self._rng.uniform(0, math.tau),
            )
        )

    def spawn_steam(self, x: float, y: float) -> None:
        self.particles.append(
            Particle(
                kind="steam",
                x=x + self._rng.uniform(-6, 6),
                y=y,
                vx=self._rng.uniform(-5, 5),
                vy=self._rng.uniform(-26, -16),
                lifetime=self._rng.uniform(0.9, 1.4),
                size=self._rng.uniform(3.5, 5.5),
                color=QColor(255, 255, 255, 160),
                phase=self._rng.uniform(0, math.tau),
            )
        )

    def spawn_dust(self, x: float, y: float, direction: float = 0.0, count: int = 3) -> None:
        for _ in range(count):
            self.particles.append(
                Particle(
                    kind="dust",
                    x=x + self._rng.uniform(-6, 6),
                    y=y + self._rng.uniform(-2, 2),
                    vx=direction * self._rng.uniform(18, 52) + self._rng.uniform(-20, 20),
                    vy=self._rng.uniform(-38, -10),
                    lifetime=self._rng.uniform(0.32, 0.55),
                    size=self._rng.uniform(3.5, 6.5),
                    color=QColor(228, 222, 214),
                )
            )

    def spawn_crumb(self, x: float, y: float, food_type: str = "fish", count: int = 4) -> None:
        if food_type == "fish":
            colors = [QColor("#72c2eb"), QColor("#c9efff"), QColor("#fff6e0")]
        elif food_type == "milk":
            colors = [QColor("#ffffff"), QColor("#e8f2ff"), QColor("#fff5f7")]
        else:
            colors = [QColor("#c97d42"), QColor("#e3a46b"), QColor("#fff8f0")]
        for _ in range(count):
            self.particles.append(
                Particle(
                    kind="crumb",
                    x=x + self._rng.uniform(-5, 5),
                    y=y + self._rng.uniform(-4, 4),
                    vx=self._rng.uniform(-75, 75),
                    vy=self._rng.uniform(-110, -45),
                    lifetime=self._rng.uniform(0.42, 0.68),
                    size=self._rng.uniform(3.0, 5.0),
                    color=self._rng.choice(colors),
                )
            )

    def spawn_confetti(self, x: float, y: float, count: int = 18) -> None:
        colors = [
            QColor("#ff595e"),
            QColor("#ffca3a"),
            QColor("#8ac926"),
            QColor("#1982c4"),
            QColor("#ff99c8"),
            QColor("#ffffff"),
        ]
        for _ in range(count):
            angle = self._rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
            speed = self._rng.uniform(95, 230)
            self.particles.append(
                Particle(
                    kind="confetti",
                    x=x + self._rng.uniform(-8, 8),
                    y=y + self._rng.uniform(-6, 4),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    lifetime=self._rng.uniform(1.1, 1.85),
                    size=self._rng.uniform(4.5, 7.5),
                    color=self._rng.choice(colors),
                    angle=self._rng.uniform(0, 360),
                    spin=self._rng.uniform(-420, 420),
                )
            )

    def spawn_sweat(self, x: float, y: float) -> None:
        self.particles.append(
            Particle(
                kind="sweat",
                x=x,
                y=y,
                vx=self._rng.uniform(16, 36) * self._rng.choice([-1, 1]),
                vy=self._rng.uniform(-55, -25),
                lifetime=0.58,
                size=5.0,
                color=QColor("#70d6ff"),
            )
        )

    def spawn_exclaim(self, x: float, y: float) -> None:
        self.particles.append(
            Particle(
                kind="exclaim",
                x=x,
                y=y,
                vx=0.0,
                vy=-42.0,
                lifetime=0.72,
                size=16.0,
                color=QColor("#ff5b5b"),
                text="!",
            )
        )

    def spawn_sparkle(self, x: float, y: float, count: int = 4) -> None:
        palette = [QColor("#ffe066"), QColor("#ff99c8"), QColor("#72efdd"), QColor("#ffffff")]
        for _ in range(count):
            angle = self._rng.uniform(0, math.tau)
            speed = self._rng.uniform(35, 95)
            self.particles.append(
                Particle(
                    kind="sparkle",
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed - 20,
                    lifetime=self._rng.uniform(0.45, 0.8),
                    size=self._rng.uniform(3.5, 6.0),
                    color=self._rng.choice(palette),
                )
            )

    def spawn_shooting_star(self, width: float, height: float) -> None:
        start_x = self._rng.uniform(width * 0.55, width * 0.96)
        start_y = self._rng.uniform(6, height * 0.34)
        self.particles.append(
            Particle(
                kind="shooting_star",
                x=start_x,
                y=start_y,
                vx=self._rng.uniform(-220, -165),
                vy=self._rng.uniform(75, 115),
                lifetime=self._rng.uniform(0.85, 1.15),
                size=self._rng.uniform(4.0, 6.0),
                color=QColor("#ffe875"),
            )
        )

    def spawn_snow(self, width: float) -> None:
        if sum(1 for p in self.particles if p.kind == "snow") >= 18:
            return
        self.particles.append(
            Particle(
                kind="snow",
                x=self._rng.uniform(8, max(20.0, width - 8)),
                y=self._rng.uniform(0, 14),
                vx=self._rng.uniform(-10, 10),
                vy=self._rng.uniform(22, 44),
                lifetime=self._rng.uniform(2.6, 4.4),
                size=self._rng.uniform(2.5, 4.8),
                color=QColor(255, 255, 255, 215),
                phase=self._rng.uniform(0, math.tau),
            )
        )

    def update(self, dt: float) -> None:
        alive: list[Particle] = []
        for p in self.particles:
            p.age += dt
            if p.age >= p.lifetime:
                continue

            if p.kind == "crumb":
                p.vy += 380.0 * dt
            elif p.kind == "sweat":
                p.vy += 260.0 * dt
            elif p.kind == "confetti":
                p.vx *= max(0.0, 1.0 - 2.2 * dt)
                p.vy += 220.0 * dt
                p.x += math.sin(p.age * 7.0 + p.phase) * 26.0 * dt
                p.angle += p.spin * dt
            elif p.kind == "heart":
                p.x += math.sin(p.age * 5.0 + p.phase) * 18.0 * dt
            elif p.kind == "music":
                p.x += math.sin(p.age * 4.5 + p.phase) * 16.0 * dt
            elif p.kind == "steam":
                p.x += math.sin(p.age * 3.8 + p.phase) * 12.0 * dt
            elif p.kind == "snow":
                p.x += math.sin(p.age * 2.4 + p.phase) * 16.0 * dt
            elif p.kind == "dust":
                p.vx *= max(0.0, 1.0 - 2.6 * dt)
                p.vy *= max(0.0, 1.0 - 2.2 * dt)
            elif p.kind == "exclaim":
                p.vy *= max(0.0, 1.0 - 5.0 * dt)
            elif p.kind == "sparkle":
                p.vx *= max(0.0, 1.0 - 2.0 * dt)
                p.vy *= max(0.0, 1.0 - 2.0 * dt)
            elif p.kind == "shooting_star":
                if self._rng.random() < 0.45:
                    alive.append(
                        Particle(
                            kind="sparkle",
                            x=p.x,
                            y=p.y,
                            vx=self._rng.uniform(-18, 18),
                            vy=self._rng.uniform(-18, 18),
                            lifetime=0.35,
                            size=3.0,
                            color=QColor("#fff3a1"),
                        )
                    )

            p.x += p.vx * dt
            p.y += p.vy * dt
            alive.append(p)

        self.particles = alive

    def draw(self, painter: QPainter) -> None:
        painter.save()
        for p in self.particles:
            t = p.age / p.lifetime
            alpha = (
                max(0.0, 1.0 - t * t)
                if p.kind != "snow"
                else max(0.0, min(1.0, (1.0 - t) * 1.6))
            )

            if p.kind == "heart" and self.heart_pixmap is not None:
                painter.save()
                painter.setOpacity(alpha)
                scale = p.size * (0.85 + 0.25 * math.sin(min(1.0, t * 4.0) * math.pi / 2))
                w = self.heart_pixmap.width() * scale
                h = self.heart_pixmap.height() * scale
                painter.drawPixmap(
                    int(p.x - w / 2),
                    int(p.y - h / 2),
                    int(w),
                    int(h),
                    self.heart_pixmap,
                )
                painter.restore()
            elif p.kind == "emote_icon":
                icon = getattr(p, "_icon", None)
                if icon is not None:
                    painter.save()
                    painter.setOpacity(alpha)
                    scale = 0.8 + 0.28 * math.sin(min(1.0, t * 4.5) * math.pi / 2)
                    w = icon.width() * scale
                    h = icon.height() * scale
                    painter.drawPixmap(int(p.x - w / 2), int(p.y - h / 2), int(w), int(h), icon)
                    painter.restore()
            elif p.kind == "dust":
                c = QColor(p.color or QColor(230, 224, 215))
                c.setAlphaF(alpha * 0.65)
                r = p.size * (1.0 + t * 0.8)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x, p.y), r, r * 0.85)
            elif p.kind == "steam":
                c = QColor(p.color or QColor(255, 255, 255, 210))
                c.setAlphaF(alpha * 0.62)
                r = p.size * (0.85 + t * 1.15)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x, p.y), r, r * 0.8)
            elif p.kind == "crumb":
                c = QColor(p.color or QColor("#e09f67"))
                c.setAlphaF(alpha)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = max(2.0, p.size * (1.0 - t * 0.35))
                painter.drawRect(int(p.x - s / 2), int(p.y - s / 2), int(s), int(s))
            elif p.kind == "confetti":
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(p.angle)
                c = QColor(p.color or QColor("#ffca3a"))
                c.setAlphaF(alpha)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                w = p.size
                h = max(2.5, p.size * 0.52)
                painter.drawRect(int(-w / 2), int(-h / 2), int(w), int(h))
                painter.restore()
            elif p.kind == "sweat":
                c = QColor(p.color or QColor("#70d6ff"))
                c.setAlphaF(alpha * 0.92)
                painter.setPen(QColor(35, 65, 92, int(alpha * 220)))
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x, p.y), p.size * 0.72, p.size)
            elif p.kind == "snow":
                c = QColor(p.color or QColor(255, 255, 255, 215))
                c.setAlphaF(alpha * 0.88)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                painter.drawEllipse(QPointF(p.x, p.y), p.size * 0.6, p.size * 0.6)
            elif p.kind == "sparkle":
                c = QColor(p.color or QColor("#ffe066"))
                c.setAlphaF(alpha)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = p.size * (1.0 - t * 0.45)
                painter.drawRect(int(p.x - s / 2), int(p.y - 1.5), int(s), 3)
                painter.drawRect(int(p.x - 1.5), int(p.y - s / 2), 3, int(s))
            elif p.kind == "shooting_star":
                tail_x = p.x - p.vx * 0.24
                tail_y = p.y - p.vy * 0.24
                grad = QLinearGradient(p.x, p.y, tail_x, tail_y)
                head_c = QColor(255, 249, 200, int(alpha * 255))
                mid_c = QColor(255, 212, 71, int(alpha * 190))
                end_c = QColor(255, 212, 71, 0)
                grad.setColorAt(0.0, head_c)
                grad.setColorAt(0.35, mid_c)
                grad.setColorAt(1.0, end_c)
                painter.setPen(QPen(grad, 3.2, Qt.SolidLine, Qt.RoundCap))
                painter.drawLine(QPointF(p.x, p.y), QPointF(tail_x, tail_y))
                painter.setPen(Qt.NoPen)
                painter.setBrush(head_c)
                painter.drawEllipse(QPointF(p.x, p.y), p.size * 0.65, p.size * 0.65)
            elif p.kind in ("zzz", "exclaim", "music"):
                font = QFont("Microsoft YaHei UI", int(p.size), QFont.Bold)
                painter.setFont(font)
                shadow = QColor(32, 24, 34, int(alpha * 200))
                fg = QColor(p.color or QColor(255, 255, 255))
                fg.setAlphaF(alpha)
                painter.setPen(shadow)
                painter.drawText(int(p.x) + 1, int(p.y) + 1, p.text)
                painter.setPen(fg)
                painter.drawText(int(p.x), int(p.y), p.text)

        painter.restore()
