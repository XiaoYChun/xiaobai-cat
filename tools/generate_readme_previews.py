"""Render real showcase PNGs for README.md directly from xiaobai.sprites."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SRC = ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QFont,
    QFontMetrics,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication  # noqa: E402

from xiaobai import sprites  # noqa: E402

OUT_DIR = ROOT / "docs" / "images"
FONT_FAMILY = "Microsoft YaHei UI"
SKIN = "ragdoll"


def _draw_bubble(
    p: QPainter,
    cx: float,
    bottom_y: float,
    text: str,
    thought: bool = False,
    font_size: int = 10,
) -> None:
    p.save()
    font = QFont(FONT_FAMILY, font_size, QFont.Bold)
    p.setFont(font)
    fm = QFontMetrics(font)
    br = fm.boundingRect(text)
    bw = br.width() + 18
    bh = br.height() + 10
    bx = cx - bw / 2.0
    by = bottom_y - bh - 6
    rect = QRectF(bx, by, bw, bh)

    p.setPen(QPen(QColor("#3d2822"), 1.8))
    p.setBrush(QColor(255, 251, 244, 248))
    if thought:
        p.drawRoundedRect(rect, 10, 10)
        p.drawEllipse(QPointF(cx, by + bh + 4), 3.2, 2.5)
        p.drawEllipse(QPointF(cx + 4, by + bh + 9), 2.0, 1.7)
    else:
        path = QPainterPath()
        path.addRoundedRect(rect, 9, 9)
        tail = QPainterPath()
        tail.moveTo(cx - 4.5, by + bh - 1)
        tail.lineTo(cx, by + bh + 5.5)
        tail.lineTo(cx + 4.5, by + bh - 1)
        p.drawPath(path.united(tail))

    p.setPen(QColor("#3d2822"))
    p.drawText(rect, Qt.AlignCenter, text)
    p.restore()


def _draw_shadow(p: QPainter, cx: float, y: float, w: float, alpha: int = 85) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(12, 14, 22, alpha))
    p.drawEllipse(QPointF(cx, y), w / 2.0, 5.0)
    p.restore()


def _draw_steam(p: QPainter, cx: float, base_y: float) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    for i, (dx, dy, r, a) in enumerate(
        [(-5, -8, 3.6, 175), (2, -16, 4.4, 130), (-3, -25, 5.0, 80)]
    ):
        p.setBrush(QColor(255, 255, 255, a))
        p.drawEllipse(QPointF(cx + dx, base_y + dy), r, r * 0.78)
    p.restore()


def _draw_cat(
    p: QPainter,
    sc: sprites.SpriteCache,
    frame: str,
    cx: float,
    feet_y: float,
    scale: int = 4,
    *,
    acc: str = "none",
    under: str | None = None,
    over: str | None = None,
    side: str | None = None,
    pin: str | None = None,
    parachute: bool = False,
    shadow: bool = True,
    facing_left: bool = False,
) -> tuple[float, float]:
    """Draw a complete composed cat vignette; returns (center_x, sprite_top_y)."""
    sp = 24 * scale
    sx = round(cx - sp / 2.0)
    sy = round(feet_y - sp + scale)
    ps = max(2, scale - 1)

    if shadow and not pin:
        _draw_shadow(p, cx, feet_y + 1, sp * 0.62)

    if under:
        pr = sc.get_prop_pixmap(under, scale, False)
        p.drawPixmap(round(cx - pr.width() / 2.0), round(sy + sp - pr.height() + scale), pr)

    if pin == "cloud":
        pr = sc.get_prop_pixmap("pin_cloud", scale, False)
        p.drawPixmap(round(cx - pr.width() / 2.0), round(sy + sp - 4 * scale), pr)

    if parachute:
        pr = sc.get_prop_pixmap("parachute", scale, False)
        px = round(cx - pr.width() / 2.0)
        py = round(sy - pr.height() - scale * 1.5)
        p.save()
        p.setPen(QPen(QColor("#fff5e6"), 1.8))
        p.drawLine(QPointF(px + 2 * scale, py + pr.height() - 2 * scale), QPointF(sx + 7 * scale, sy + 12 * scale))
        p.drawLine(QPointF(px + pr.width() - 2 * scale, py + pr.height() - 2 * scale), QPointF(sx + sp - 7 * scale, sy + 12 * scale))
        p.restore()
        p.drawPixmap(px, py, pr)

    pet_pix = sc.get_pet_pixmap(SKIN, frame, scale, facing_left)
    p.drawPixmap(sx, sy, pet_pix)

    if acc != "none":
        ap = sc.get_prop_pixmap(acc, scale, facing_left)
        ax, ay = sc.get_accessory_anchor(frame, acc, facing_left)
        p.drawPixmap(round(sx + ax * scale), round(sy + ay * scale), ap)

    if over:
        pr = sc.get_prop_pixmap(over, ps, False)
        p.drawPixmap(round(cx - pr.width() / 2.0), round(sy + sp - pr.height() + scale), pr)

    if side:
        pr = sc.get_prop_pixmap(side, ps, False)
        cup_x = round(sx + sp - 2 * scale)
        cup_y = round(sy + sp - pr.height())
        p.drawPixmap(cup_x, cup_y, pr)
        if side == "prop_teacup":
            _draw_steam(p, cup_x + pr.width() / 2.0, cup_y)

    return cx, float(sy)


def render_hero_banner(sc: sprites.SpriteCache) -> Path:
    w, h = 960, 300
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    # Rounded dark studio card gradient
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, w, h), 20, 20)
    p.setClipPath(clip)

    bg = QLinearGradient(0, 0, w, h)
    bg.setColorAt(0.0, QColor("#1a2030"))
    bg.setColorAt(0.55, QColor("#232a3c"))
    bg.setColorAt(1.0, QColor("#1d2333"))
    p.fillRect(0, 0, w, h, bg)

    # Subtle warm ambient glows
    g1 = QRadialGradient(180, 120, 260)
    g1.setColorAt(0.0, QColor(110, 178, 240, 48))
    g1.setColorAt(1.0, QColor(110, 178, 240, 0))
    p.fillRect(0, 0, w, h, g1)

    g2 = QRadialGradient(760, 210, 290)
    g2.setColorAt(0.0, QColor(246, 175, 102, 42))
    g2.setColorAt(1.0, QColor(246, 175, 102, 0))
    p.fillRect(0, 0, w, h, g2)

    # Subtle twinkling pixel stars
    p.setPen(Qt.NoPen)
    for sx, sy, sr, alpha in [
        (430, 36, 2.2, 160), (505, 58, 1.8, 120), (620, 28, 2.5, 180),
        (745, 48, 1.8, 130), (840, 34, 2.4, 170), (910, 62, 1.8, 120),
        (360, 74, 1.5, 110), (58, 250, 1.8, 110), (290, 262, 2.0, 130),
    ]:
        p.setBrush(QColor(255, 244, 200, alpha))
        p.drawEllipse(QPointF(sx, sy), sr, sr)

    # Subtle stage floor line on the right
    p.setPen(QPen(QColor(255, 255, 255, 26), 1.5))
    p.drawLine(QPointF(345, 252), QPointF(925, 252))

    # Left title typography
    badge_text = "(=^･ω･^=) ♡  布偶海双"
    p.setFont(QFont(FONT_FAMILY, 9, QFont.Bold))
    bfm = QFontMetrics(p.font())
    pill_w = bfm.boundingRect(badge_text).width() + 26
    pill = QRectF(42, 46, pill_w, 26)
    p.setBrush(QColor(110, 180, 245, 36))
    p.setPen(QPen(QColor(110, 180, 245, 95), 1.0))
    p.drawRoundedRect(pill, 13, 13)
    p.setPen(QColor("#a6d8ff"))
    p.drawText(pill, Qt.AlignCenter, badge_text)

    p.setFont(QFont(FONT_FAMILY, 34, QFont.Bold))
    p.setPen(QColor("#f8f5ef"))
    p.drawText(QRectF(42, 82, 320, 56), Qt.AlignLeft | Qt.AlignVCenter, "小白 · Xiaobai")

    p.setFont(QFont(FONT_FAMILY, 12))
    p.setPen(QColor("#c7d0e2"))
    p.drawText(
        QRectF(44, 146, 305, 58),
        Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
        "60 FPS 透明置顶 24×24 手绘像素桌宠\n安静陪伴打字、听歌、喝茶与午睡",
    )

    # Feature chips
    p.setFont(QFont(FONT_FAMILY, 9))
    cx_chip = 44
    for label in ["窗口贴边", "游乐场快捷键", "零台词颜文字", "轻柔音效"]:
        fm = QFontMetrics(p.font())
        cw = fm.boundingRect(label).width() + 18
        if cx_chip + cw > 370:
            break
        cr = QRectF(cx_chip, 218, cw, 26)
        p.setBrush(QColor(255, 255, 255, 20))
        p.setPen(QPen(QColor(255, 255, 255, 38), 1.0))
        p.drawRoundedRect(cr, 8, 8)
        p.setPen(QColor("#eef1f7"))
        p.drawText(cr, Qt.AlignCenter, label)
        cx_chip += cw + 8

    # 5 real rendered 小白 vignettes on stage
    cx1, ty1 = _draw_cat(p, sc, "sit_1", 408, 248, 4)
    _draw_bubble(p, cx1, ty1 + 14, "(=^･ω･^=)", font_size=9)

    _draw_cat(p, sc, "read_1", 522, 248, 4)
    _draw_cat(p, sc, "sit_2", 636, 248, 4, side="prop_teacup")

    cx4, ty4 = _draw_cat(p, sc, "sleep_1", 760, 246, 4, under="prop_cushion", acc="sleep_cap")
    p.setFont(QFont("Consolas", 11, QFont.Bold))
    p.setPen(QColor("#b8d4ff"))
    p.drawText(QPointF(cx4 + 18, ty4 + 26), "z")
    p.setFont(QFont("Consolas", 14, QFont.Bold))
    p.drawText(QPointF(cx4 + 30, ty4 + 14), "Z")

    _draw_cat(p, sc, "perch_1", 872, 162, 4, pin="cloud", shadow=False)

    # Border outline
    p.setClipping(False)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 36), 1.5))
    p.drawRoundedRect(QRectF(0.75, 0.75, w - 1.5, h - 1.5), 20, 20)

    p.end()
    out = OUT_DIR / "hero_banner.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    assert img.save(str(out))
    return out


def render_actions_showcase(sc: sprites.SpriteCache) -> Path:
    w, h = 960, 480
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor("#161b26"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    p.setFont(QFont(FONT_FAMILY, 13, QFont.Bold))
    p.setPen(QColor("#f5f1e8"))
    p.drawText(QRectF(24, 14, 520, 28), Qt.AlignLeft | Qt.AlignVCenter, "小白日常动作实拍图鉴（24×24 手绘像素 · 4× 放大）")

    p.setFont(QFont(FONT_FAMILY, 9))
    p.setPen(QColor("#9aa5bd"))
    p.drawText(QRectF(620, 14, 316, 28), Qt.AlignRight | Qt.AlignVCenter, "更多帧预览请打开 docs/review_studio.html")

    cards = [
        ("待机 · 歪头杀", "idle_tilt_1", dict()),
        ("纯侧面奔跑", "run_1", dict()),
        ("陪打字拍爪", "type_slam_1", dict(over="prop_keyboard", bubble="φ(．．)", thought=True)),
        ("举书阅读 & 翻页", "read_3", dict()),
        ("挠下巴享受", "chin_2", dict(hearts=True, bubble="(〃´∀｀〃)")),
        ("听歌摇摆", "dance_1", dict(music=True)),
        ("乘降落伞飘落", "happy_1", dict(parachute=True, shadow=False, y_shift=6, scale=3)),
        ("纸箱躲猫猫", "box_1", dict(bubble="|ω･)ﾉ", thought=True)),
    ]

    cols, pad_x, top_y, gap = 4, 24, 54, 14
    cw = (w - pad_x * 2 - gap * (cols - 1)) / cols
    ch = 196

    for idx, (title, frame, opts) in enumerate(cards):
        col = idx % cols
        row = idx // cols
        x = pad_x + col * (cw + gap)
        y = top_y + row * (ch + gap)
        cr = QRectF(x, y, cw, ch)

        p.setBrush(QColor("#232a3a"))
        p.setPen(QPen(QColor(255, 255, 255, 28), 1.2))
        p.drawRoundedRect(cr, 14, 14)

        stage_r = QRectF(x + 10, y + 36, cw - 20, ch - 46)
        p.setBrush(QColor("#2c3548"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(stage_r, 10, 10)

        p.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
        p.setPen(QColor("#f3f0ea"))
        p.drawText(QRectF(x + 14, y + 8, cw - 28, 24), Qt.AlignLeft | Qt.AlignVCenter, title)

        feet_y = stage_r.bottom() - 18 + opts.get("y_shift", 0)
        cx = stage_r.center().x()
        _, ty = _draw_cat(
            p,
            sc,
            frame,
            cx,
            feet_y,
            opts.get("scale", 4),
            over=opts.get("over"),
            parachute=opts.get("parachute", False),
            shadow=opts.get("shadow", True),
        )
        if opts.get("bubble"):
            _draw_bubble(p, cx, ty + 16, opts["bubble"], thought=opts.get("thought", False), font_size=9)
        if opts.get("hearts"):
            hp = sc.get_prop_pixmap("heart", 2, False)
            p.drawPixmap(round(cx - 46), round(ty + 18), hp)
            p.drawPixmap(round(cx + 32), round(ty + 10), hp)
        if opts.get("music"):
            p.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
            p.setPen(QColor("#ffd866"))
            p.drawText(QPointF(cx - 50, ty + 30), "♪")
            p.setPen(QColor("#ff9ec4"))
            p.drawText(QPointF(cx + 34, ty + 22), "♫")

    p.end()
    out = OUT_DIR / "actions_showcase.png"
    assert img.save(str(out))
    return out


def render_props_perches(sc: sprites.SpriteCache) -> Path:
    w, h = 960, 270
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor("#161b26"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    panels = [
        (
            "头部配饰（默认无配饰）",
            [
                ("sleep_cap", "晚安睡帽"),
                ("santa_hat", "圣诞帽"),
                ("crown", "小皇冠"),
                ("bow", "蝴蝶结"),
                ("sprout", "小嫩芽"),
            ],
            5,
        ),
        (
            "Alt 悬空停靠道具",
            [
                ("pin_cloud", "小云朵"),
                ("pin_shelf", "木隔板"),
                ("pin_moon", "小月亮"),
                ("pin_balloon", "小气球"),
            ],
            3,
        ),
        (
            "游乐场玩具 & 零食",
            [
                ("wand_feather", "逗猫棒"),
                ("yarn_ball", "毛线球"),
                ("paper_plane", "纸飞机"),
                ("butterfly_1", "蝴蝶"),
                ("fish", "小鱼干"),
                ("milk", "热牛奶"),
            ],
            3,
        ),
    ]

    pad_x, gap = 24, 16
    pw = (w - pad_x * 2 - gap * 2) / 3.0
    ph = h - 36

    for pidx, (title, items, scale) in enumerate(panels):
        px = pad_x + pidx * (pw + gap)
        py = 18
        pr = QRectF(px, py, pw, ph)
        p.setBrush(QColor("#232a3a"))
        p.setPen(QPen(QColor(255, 255, 255, 28), 1.2))
        p.drawRoundedRect(pr, 14, 14)

        p.setFont(QFont(FONT_FAMILY, 11, QFont.Bold))
        p.setPen(QColor("#f5f1e8"))
        p.drawText(QRectF(px + 14, py + 10, pw - 28, 26), Qt.AlignCenter, title)

        inner = QRectF(px + 12, py + 42, pw - 24, ph - 54)
        p.setBrush(QColor("#2c3548"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(inner, 10, 10)

        cols = 3 if len(items) >= 5 else 2
        rows = math.ceil(len(items) / cols)
        cell_w = inner.width() / cols
        cell_h = inner.height() / rows

        p.setFont(QFont(FONT_FAMILY, 9))
        for i, (key, label) in enumerate(items):
            r = i // cols
            c = i % cols
            cx = inner.left() + (c + 0.5) * cell_w
            cy = inner.top() + (r + 0.42) * cell_h
            pix = sc.get_prop_pixmap(key, scale, False)
            # Keep oversized props neatly inside their cell
            max_dim = min(cell_w - 14, cell_h - 30)
            if pix.width() > max_dim or pix.height() > max_dim:
                pix = sc.get_prop_pixmap(key, max(2, scale - 1), False)
            p.drawPixmap(round(cx - pix.width() / 2.0), round(cy - pix.height() / 2.0), pix)
            p.setPen(QColor("#d4dbea"))
            p.drawText(
                QRectF(inner.left() + c * cell_w, inner.top() + (r + 0.72) * cell_h, cell_w, 22),
                Qt.AlignCenter,
                label,
            )

    p.end()
    out = OUT_DIR / "props_perches.png"
    assert img.save(str(out))
    return out


def main() -> int:
    _app = QApplication(sys.argv)  # Native Windows fonts (no offscreen!)
    sc = sprites.SpriteCache()
    paths = [
        render_hero_banner(sc),
        render_actions_showcase(sc),
        render_props_perches(sc),
    ]
    for path in paths:
        print(f"Generated {path} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
