import ctypes
import json
import os
import sys
import pygame
from GameState import WINDOW_WIDTH, WINDOW_HEIGHT

SETTINGS_FILE = "settings.json"

AVAILABLE_RESOLUTIONS = [
    (960, 540),
    (1280, 720),
    (1600, 900),
    (1920, 1080),
]

AVAILABLE_FPS = [30, 60, 120]

DEFAULT_SETTINGS = {
    "fullscreen": False,
    "resolution": [1280, 720],
    "fps": 60,
    "show_fps": False,
    "physics_sleep": False,
    "music_volume": 0.6,
    "sfx_volume": 0.7,
}

_dpi_awareness_set = False
_render_w = WINDOW_WIDTH
_render_h = WINDOW_HEIGHT
_render_scale = 1.0
_viewport = (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)


def enable_windows_dpi_awareness():
    """Indique à Windows d'utiliser les vrais pixels physiques (supprime le flou 125%/150% en 1080p)."""
    global _dpi_awareness_set
    if _dpi_awareness_set or sys.platform != "win32":
        return
    _dpi_awareness_set = True
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def set_render_size(width, height):
    global _render_w, _render_h, _render_scale
    _render_w = max(1, int(width))
    _render_h = max(1, int(height))
    _render_scale = _render_w / float(WINDOW_WIDTH)


def get_render_size():
    return (_render_w, _render_h)


def get_scale():
    return _render_scale


def sc(val):
    """Convertit une dimension logique (base 1280x720) en pixels natifs de rendu."""
    return int(round(val * _render_scale))


def sp(x, y):
    """Convertit un point logique (x, y) en pixels natifs de rendu."""
    return (int(round(x * _render_scale)), int(round(y * _render_scale)))


def sr(rect):
    """Convertit un pygame.Rect logique en pygame.Rect natif de rendu."""
    return pygame.Rect(
        int(round(rect.x * _render_scale)),
        int(round(rect.y * _render_scale)),
        max(1, int(round(rect.width * _render_scale))),
        max(1, int(round(rect.height * _render_scale))),
    )


def set_viewport(offset_x, offset_y, width, height):
    global _viewport
    _viewport = (offset_x, offset_y, max(1, width), max(1, height))


def get_viewport():
    return _viewport


def get_mouse_pos():
    """Convertit la position réelle de la souris en coordonnées logiques 1280x720."""
    mx, my = pygame.mouse.get_pos()
    ox, oy, vw, vh = _viewport
    vx = int((mx - ox) * WINDOW_WIDTH / vw)
    vy = int((my - oy) * WINDOW_HEIGHT / vh)
    return (vx, vy)


def load_settings():
    settings = {
        "fullscreen": DEFAULT_SETTINGS["fullscreen"],
        "resolution": list(DEFAULT_SETTINGS["resolution"]),
        "fps": DEFAULT_SETTINGS["fps"],
        "show_fps": DEFAULT_SETTINGS["show_fps"],
        "physics_sleep": DEFAULT_SETTINGS["physics_sleep"],
        "music_volume": DEFAULT_SETTINGS["music_volume"],
        "sfx_volume": DEFAULT_SETTINGS["sfx_volume"],
    }
    if not os.path.exists(SETTINGS_FILE):
        return settings

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data.get("fullscreen"), bool):
            settings["fullscreen"] = data["fullscreen"]

        res = data.get("resolution")
        if isinstance(res, list) and len(res) == 2 and tuple(res) in AVAILABLE_RESOLUTIONS:
            settings["resolution"] = [int(res[0]), int(res[1])]

        if data.get("fps") in AVAILABLE_FPS:
            settings["fps"] = int(data["fps"])

        if isinstance(data.get("show_fps"), bool):
            settings["show_fps"] = data["show_fps"]

        if isinstance(data.get("physics_sleep"), bool):
            settings["physics_sleep"] = data["physics_sleep"]

        if isinstance(data.get("music_volume"), (int, float)):
            settings["music_volume"] = max(0.0, min(1.0, float(data["music_volume"])))

        if isinstance(data.get("sfx_volume"), (int, float)):
            settings["sfx_volume"] = max(0.0, min(1.0, float(data["sfx_volume"])))
    except Exception as e:
        print(f"Impossible de lire {SETTINGS_FILE} ({e}), paramètres par défaut utilisés.")

    return settings


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print(f"Erreur lors de la sauvegarde de {SETTINGS_FILE} : {e}")