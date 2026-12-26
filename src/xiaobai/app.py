"""Entry point for the Windows desktop pixel pet (小白 v8)."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .pet_widget import MENU_STYLE, PetWidget

# Win32 hotkey constants (Ctrl+Alt only so normal typing is never intercepted!)
_WM_HOTKEY = 0x0312
_MOD_ALT = 0x0001
_MOD_CONTROL = 0x0002
_MOD_NOREPEAT = 0x4000


class _MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint),
        ("wParam", ctypes.c_size_t),
        ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint32),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]


class GlobalHotkeyManager(QAbstractNativeEventFilter):
    """Lightweight Win32 RegisterHotKey filter for wand & Playtime Mode shortcuts."""

    def __init__(self, pet: PetWidget) -> None:
        super().__init__()
        self._pet = pet
        self._ids: dict[int, callable] = {}
        self._is_win = sys.platform == "win32"

    def register_all(self) -> None:
        if not self._is_win:
            return
        user32 = ctypes.windll.user32
        mods = _MOD_CONTROL | _MOD_ALT | _MOD_NOREPEAT
        bindings = [
            (9101, ord("W"), lambda: (self._pet.show(), self._pet.toggle_manual_wand())),
            (9102, ord("P"), lambda: (self._pet.show(), self._pet.toggle_play_mode())),
            (9111, ord("1"), lambda: (self._pet.show(), self._pet.trigger_play_toy("wand"))),
            (9112, ord("2"), lambda: (self._pet.show(), self._pet.trigger_play_toy("yarn"))),
            (9113, ord("3"), lambda: (self._pet.show(), self._pet.trigger_play_toy("plane"))),
            (9114, ord("4"), lambda: (self._pet.show(), self._pet.trigger_play_toy("butterfly"))),
            (9115, ord("5"), lambda: (self._pet.show(), self._pet.trigger_play_toy("fish"))),
            (9116, ord("6"), lambda: (self._pet.show(), self._pet.trigger_play_toy("box"))),
            (9110, ord("0"), lambda: self._pet.toggle_play_mode(False)),
        ]
        for hk_id, vk, cb in bindings:
            try:
                if user32.RegisterHotKey(None, hk_id, mods, vk):
                    self._ids[hk_id] = cb
            except Exception:
                pass

    def unregister_all(self) -> None:
        if not self._is_win:
            return
        user32 = ctypes.windll.user32
        for hk_id in list(self._ids.keys()):
            try:
                user32.UnregisterHotKey(None, hk_id)
            except Exception:
                pass
        self._ids.clear()

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG" and message is not None:
            try:
                msg = _MSG.from_address(int(message))
                if msg.message == _WM_HOTKEY:
                    cb = self._ids.get(int(msg.wParam))
                    if cb is not None:
                        cb()
                        return True, 0
            except Exception:
                pass
        return False, 0


def _build_tray_icon(pet: PetWidget) -> QIcon:
    pix = pet.sprite_cache.get_pet_pixmap(pet.skin, "idle_1", 2, facing_left=False)
    return QIcon(pix)


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("像素桌宠 - 小白")

    pet = PetWidget()
    pet.show()

    hotkeys = GlobalHotkeyManager(pet)
    hotkeys.register_all()
    app.installNativeEventFilter(hotkeys)

    tray = QSystemTrayIcon(_build_tray_icon(pet), app)
    tray.setToolTip("像素桌宠 - 小白 (=^･ω･^=)\nCtrl+Alt+W 逗猫棒 · Ctrl+Alt+P 游乐场")

    tray_menu = QMenu()
    tray_menu.setStyleSheet(MENU_STYLE)

    act_toggle = tray_menu.addAction("隐藏 / 显示小白")
    act_play = tray_menu.addAction("🎮 游乐场模式 (Ctrl+Alt+P)")
    act_play.setCheckable(True)
    act_play.setChecked(pet.play_mode_enabled)
    act_window = tray_menu.addAction("🪟 爬到当前窗口")
    act_bottom = tray_menu.addAction("⬇️ 回到桌面底部")
    act_event = tray_menu.addAction("🎲 触发随机事件")
    act_wand = tray_menu.addAction("🪶 手动逗猫棒 (Ctrl+Alt+W)")
    act_wand.setCheckable(True)
    act_wand.setChecked(pet.manual_wand_enabled)
    act_plane = tray_menu.addAction("✈️ 放飞纸飞机")
    act_fish = tray_menu.addAction("🐟 投喂小鱼干")
    act_milk = tray_menu.addAction("🥛 投喂热牛奶")
    act_sound = tray_menu.addAction("🔊 轻柔音效")
    act_sound.setCheckable(True)
    act_sound.setChecked(pet.sound_enabled)
    act_hat = tray_menu.addAction("🎅 切换圣诞帽")
    act_hat.setCheckable(True)
    act_hat.setChecked(pet.santa_hat_enabled)
    tray_menu.addSeparator()
    act_quit = tray_menu.addAction("❌ 退出")

    def toggle_visible() -> None:
        if pet.isVisible():
            pet.hide()
        else:
            pet.show()
            pet.raise_()

    def sync_tray() -> None:
        tray.setIcon(_build_tray_icon(pet))
        for act, checked in (
            (act_hat, pet.santa_hat_enabled),
            (act_wand, pet.manual_wand_enabled),
            (act_play, pet.play_mode_enabled),
            (act_sound, pet.sound_enabled),
        ):
            act.blockSignals(True)
            act.setChecked(checked)
            act.blockSignals(False)

    def clean_quit() -> None:
        hotkeys.unregister_all()
        app.removeNativeEventFilter(hotkeys)
        pet.shutdown()
        tray.hide()
        pet.hide()
        app.quit()

    act_toggle.triggered.connect(toggle_visible)
    act_play.toggled.connect(lambda checked: (pet.show(), pet.toggle_play_mode(checked)))
    act_window.triggered.connect(lambda: (pet.show(), pet.attach_to_window(None, user_initiated=True)))
    act_bottom.triggered.connect(lambda: (pet.show(), pet.return_to_taskbar()))
    act_event.triggered.connect(lambda: (pet.show(), pet.trigger_random_event(None, user_initiated=True)))
    act_wand.toggled.connect(lambda checked: (pet.show(), pet.toggle_manual_wand(checked)))
    act_plane.triggered.connect(lambda: (pet.show(), pet.spawn_paper_plane()))
    act_fish.triggered.connect(lambda: (pet.show(), pet.spawn_food("fish")))
    act_milk.triggered.connect(lambda: (pet.show(), pet.spawn_food("milk")))
    act_sound.toggled.connect(lambda checked: pet._set_sound_enabled(checked))
    act_hat.triggered.connect(lambda: pet.toggle_santa_hat())
    act_quit.triggered.connect(clean_quit)

    tray.activated.connect(
        lambda reason: toggle_visible()
        if reason == QSystemTrayIcon.DoubleClick
        else None
    )

    pet.settings_changed.connect(sync_tray)
    pet.quit_requested.connect(clean_quit)

    tray.setContextMenu(tray_menu)
    tray.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
