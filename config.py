from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
APP_VERSION = "0.7.1"
DATA_DIR = BASE_DIR / "data"
SETTINGS_FILE = DATA_DIR / "menu_settings.json"
STYLE_FILE = DATA_DIR / "menu_theme.json"
MENU_DATA_FILE = DATA_DIR / "menu_data.json"

DEFAULT_SETTINGS = {
    "theme": "dark",
    "hotkey_style": "classic",
    "hotkey_back_keys": ["alt-left"],
    "hotkey_forward_keys": ["alt-right"],
}
VALID_THEME_NAMES = {"dark", "light", "neon", "custom"}
VALID_HOTKEY_STYLES = {"classic", "compact", "boxed"}

HOTKEY_PRESETS = {
    "arrows": {"label": "方向鍵", "back": ["alt-left"], "forward": ["alt-right"]},
    "ctrl": {"label": "Ctrl+B / Ctrl+F", "back": ["c-b"], "forward": ["c-f"]},
    "page": {"label": "PageUp / PageDown", "back": ["pageup"], "forward": ["pagedown"]},
    "vim": {"label": "Alt+H / Alt+L", "back": ["alt-h"], "forward": ["alt-l"]},
}


def atomic_write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    """寫入同目錄暫存檔、fsync 後再 os.replace，避免寫到一半中斷造成壞檔。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding=encoding, newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _read_json(path: Path, fallback: dict) -> dict:
    if not path.exists():
        return dict(fallback)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(fallback)
    return data if isinstance(data, dict) else dict(fallback)


def save_settings(settings: dict) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    atomic_write_text(SETTINGS_FILE, json.dumps(settings, ensure_ascii=False, indent=2))


def load_settings() -> dict:
    on_disk = _read_json(SETTINGS_FILE, {})
    settings = {**DEFAULT_SETTINGS, **on_disk}
    changed = not on_disk

    if settings.get("theme") not in VALID_THEME_NAMES:
        settings["theme"] = DEFAULT_SETTINGS["theme"]
        changed = True
    if settings.get("hotkey_style") not in VALID_HOTKEY_STYLES:
        settings["hotkey_style"] = DEFAULT_SETTINGS["hotkey_style"]
        changed = True

    profile = settings.get("hotkey_profile")
    preset = HOTKEY_PRESETS.get(profile, HOTKEY_PRESETS["arrows"])
    if not isinstance(settings.get("hotkey_back_keys"), list):
        settings["hotkey_back_keys"] = list(preset["back"])
        changed = True
    if not isinstance(settings.get("hotkey_forward_keys"), list):
        settings["hotkey_forward_keys"] = list(preset["forward"])
        changed = True

    if "hotkey_profile" in settings:
        settings.pop("hotkey_profile")
        changed = True

    if changed:
        save_settings(settings)
    return settings
