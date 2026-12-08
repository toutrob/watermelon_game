import json
import os
import pygame
from GameState import WINDOW_WIDTH, WINDOW_HEIGHT

SETTINGS_FILE = "settings.json"

AVAILABLE_RESOLUTIONS = [
    (960, 540),
    (1280, 720),
    (1600, 900),
    (1920, 1080),
]

DEFAULT_SETTINGS = {
    "fullscreen": False,
    "resolution": [1280, 720],
    "music_volume": 0.6,
    "sfx_volume": 0.7,
}

# Taille réelle de rendu (ex: 1920x1080) et facteur d'échelle par rapport à la base 1280x720
_render_w = WINDOW_WIDTH
_render_h = WINDOW_HEIGHT
_render_scale = 1.0

# Zone d'affichage réelle (offset_x, offset_y, largeur_affichée, hauteur_affichée)
_viewport = (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)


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