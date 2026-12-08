import math
import time
import pygame
import settings_manager
from GameState import BOX_CENTER_X

podium_visible = False
settings_visible = False

# Coordonnées logiques (base 1280x720)
RESTART_GAMEOVER_RECT = pygame.Rect(BOX_CENTER_X - 110, 580, 220, 52)

RESTART_MENU_RECT = pygame.Rect(24, 22, 44, 44)
QUIT_MENU_RECT = pygame.Rect(82, 22, 44, 44)
PODIUM_MENU_RECT = pygame.Rect(140, 22, 44, 44)
SOUND_MENU_RECT = pygame.Rect(198, 22, 44, 44)
SETTINGS_MENU_RECT = pygame.Rect(256, 22, 44, 44)

DELETE_CLICK_ZONE = pygame.Rect(966, 405, 290, 58)
ANTIGRAVITY_CLICK_ZONE = pygame.Rect(966, 490, 290, 58)

DELETE_BOULE_RECT = DELETE_CLICK_ZONE
ANTIGRAVITY_RECT = ANTIGRAVITY_CLICK_ZONE

# Zones interactives du panneau Paramètres
SETTINGS_PANEL_RECT = pygame.Rect(BOX_CENTER_X - 310, 85, 620, 550)
BTN_WINDOWED_RECT = pygame.Rect(375, 196, 255, 44)
BTN_FULLSCREEN_RECT = pygame.Rect(650, 196, 255, 44)

RES_BUTTON_RECTS = {
    (960, 540):   pygame.Rect(376, 288, 123, 42),
    (1280, 720):  pygame.Rect(511, 288, 123, 42),
    (1600, 900):  pygame.Rect(646, 288, 123, 42),
    (1920, 1080): pygame.Rect(781, 288, 123, 42),
}

MUSIC_SLIDER_RECT = pygame.Rect(375, 392, 455, 12)
SFX_SLIDER_RECT = pygame.Rect(375, 472, 455, 12)
SETTINGS_CLOSE_RECT = pygame.Rect(BOX_CENTER_X - 95, 562, 190, 44)

_font_button = None
_font_bar_title = None
_font_bar_val = None
_fonts_scale = None


def _clamp(val):
    return max(0, min(255, int(val)))


def _init_fonts():
    global _font_button, _font_bar_title, _font_bar_val, _fonts_scale
    cur_scale = settings_manager.get_scale()
    if _font_button is None or _fonts_scale != cur_scale:
        _fonts_scale = cur_scale
        _font_button = pygame.font.SysFont('nirmala ui', max(12, settings_manager.sc(28)), bold=True)
        _font_bar_title = pygame.font.SysFont('nirmala ui', max(10, settings_manager.sc(15)), bold=True)
        _font_bar_val = pygame.font.SysFont('nirmala ui', max(10, settings_manager.sc(15)), bold=True)


def _draw_styled_btn_bg(window, rect, active=False):
    mouse_pos = settings_manager.get_mouse_pos()
    hovered = rect.collidepoint(mouse_pos)

    r = settings_manager.sr(rect)
    pad = max(2, settings_manager.sc(4))
    br = max(4, settings_manager.sc(12))
    bw = max(1, settings_manager.sc(2))

    bg_surf = pygame.Surface((r.width + pad * 2, r.height + pad * 2), pygame.SRCALPHA)
    if active:
        bg_color = (30, 120, 220, 225)
        border_color = (150, 230, 255)
    else:
        bg_color = (18, 24, 52, 195) if not hovered else (45, 60, 115, 235)
        border_color = (110, 170, 255) if hovered else (65, 90, 155)

    pygame.draw.rect(bg_surf, bg_color, bg_surf.get_rect(), border_radius=br)
    pygame.draw.rect(bg_surf, border_color, bg_surf.get_rect(), width=bw, border_radius=br)
    window.blit(bg_surf, (r.x - pad, r.y - pad))
    return hovered


def _draw_styled_icon_btn(window, rect, image, active=False, muted=False):
    _draw_styled_btn_bg(window, rect, active=active)
    r = settings_manager.sr(rect)
    image_rect = image.get_rect(center=r.center)
    window.blit(image, image_rect)

    if muted:
        off = settings_manager.sc(7)
        pygame.draw.line(
            window, (255, 75, 75),
            (r.left + off, r.bottom - off),
            (r.right - off, r.top + off),
            max(2, settings_manager.sc(3))
        )

    return rect


def draw_settings_button_menu(window):
    """Bouton Paramètres simple sans icône."""
    _draw_styled_btn_bg(window, SETTINGS_MENU_RECT, active=settings_visible)
    return SETTINGS_MENU_RECT


def draw_integrated_power_bar(
    window, rect, icon_img, title, current_pts, cost_pts, theme_color,
    active=False, active_text="", armed=False
):
    """Barre de progression unique en résolution native avec icône intégrée."""
    _init_fonts()
    t = time.time()
    mouse_pos = settings_manager.get_mouse_pos()
    hovered = rect.collidepoint(mouse_pos)
    ratio = min(1.0, max(0.0, current_pts / max(1, cost_pts)))
    ready = (current_pts >= cost_pts) and not active

    r = settings_manager.sr(rect)
    w, h = r.width, r.height
    radius = h // 2
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    bg_alpha = 235 if hovered else 205
    pygame.draw.rect(surf, (14, 20, 44, bg_alpha), (0, 0, w, h), border_radius=radius)

    if active or armed:
        fill_ratio = 1.0
        fill_col = (
            _clamp(theme_color[0] + 45),
            _clamp(theme_color[1] + 45),
            _clamp(theme_color[2] + 45),
            235
        )
    elif ready:
        fill_ratio = 1.0
        pulse = int(30 * math.sin(t * 7.0))
        fill_col = (
            _clamp(theme_color[0] + 25 + pulse),
            _clamp(theme_color[1] + 25 + pulse),
            _clamp(theme_color[2] + 25 + pulse),
            230
        )
    else:
        fill_ratio = ratio
        fill_col = (
            _clamp(theme_color[0]),
            _clamp(theme_color[1]),
            _clamp(theme_color[2]),
            200
        )

    if fill_ratio > 0.01:
        bar_start_x = radius
        max_bar_w = w - bar_start_x
        fill_w = max(radius, int(max_bar_w * fill_ratio))
        pygame.draw.rect(
            surf, fill_col,
            (bar_start_x, 0, fill_w, h),
            border_top_right_radius=radius,
            border_bottom_right_radius=radius
        )

    if active or armed:
        border_col = (255, 235, 110)
        border_w = max(2, settings_manager.sc(3))
    elif ready:
        glow = int(45 + 40 * math.sin(t * 8.0))
        border_col = (
            _clamp(theme_color[0] + 70 + glow),
            _clamp(theme_color[1] + 70 + glow),
            _clamp(theme_color[2] + 70 + glow)
        )
        border_w = max(2, settings_manager.sc(3))
    else:
        border_col = (
            _clamp(theme_color[0] + (55 if hovered else 15)),
            _clamp(theme_color[1] + (55 if hovered else 15)),
            _clamp(theme_color[2] + (55 if hovered else 15))
        )
        border_w = max(1, settings_manager.sc(2))

    pygame.draw.rect(surf, border_col, (0, 0, w, h), width=border_w, border_radius=radius)

    medallion_center = (radius, radius)
    medallion_r = max(4, radius - max(1, settings_manager.sc(2)))
    medallion_bg = (
        _clamp(theme_color[0] * 0.35),
        _clamp(theme_color[1] * 0.35),
        _clamp(theme_color[2] * 0.45)
    )
    pygame.draw.circle(surf, medallion_bg, medallion_center, medallion_r)
    pygame.draw.circle(surf, border_col, medallion_center, medallion_r, max(1, settings_manager.sc(2)))

    if active or ready or armed:
        angle = math.sin(t * (9.0 if armed else 5.0)) * 10.0
        icon_to_draw = pygame.transform.rotate(icon_img, angle)
    else:
        icon_to_draw = icon_img

    icon_rect = icon_to_draw.get_rect(center=medallion_center)
    surf.blit(icon_to_draw, icon_rect)

    text_center_x = radius + (w - radius) // 2
    title_surf = _font_bar_title.render(title, True, (225, 235, 255))
    surf.blit(title_surf, title_surf.get_rect(center=(text_center_x, h // 2 - settings_manager.sc(11))))

    if active:
        status_txt = active_text if active_text else "ACTIF !"
        status_col = (255, 245, 130)
    elif armed:
        status_txt = "RECLIQUEZ POUR ACTIVER"
        status_col = (255, 240, 110)
    elif ready:
        status_txt = f"PRÊT ! ({cost_pts} pts)" if not hovered else "CLIQUER POUR ARMER"
        status_col = (255, 255, 190)
    else:
        status_txt = f"{int(current_pts)} / {cost_pts} pts"
        status_col = (255, 255, 255)

    val_surf = _font_bar_val.render(status_txt, True, status_col)
    surf.blit(val_surf, val_surf.get_rect(center=(text_center_x, h // 2 + settings_manager.sc(10))))

    window.blit(surf, r.topleft)
    return rect


def draw_restart_button(window):
    _init_fonts()
    hovered = RESTART_GAMEOVER_RECT.collidepoint(settings_manager.get_mouse_pos())
    color = (50, 220, 110) if hovered else (30, 185, 85)
    r = settings_manager.sr(RESTART_GAMEOVER_RECT)
    br = max(4, settings_manager.sc(12))
    pygame.draw.rect(window, color, r, border_radius=br)
    pygame.draw.rect(window, (220, 255, 230), r, width=max(1, settings_manager.sc(2)), border_radius=br)

    text = _font_button.render("Rejouer", True, (15, 25, 20))
    text_rect = text.get_rect(center=r.center)
    window.blit(text, text_rect)
    return RESTART_GAMEOVER_RECT


def draw_quit_button_menu(window, quit_image):
    return _draw_styled_icon_btn(window, QUIT_MENU_RECT, quit_image)


def draw_restart_button_menu(window, restart_image):
    return _draw_styled_icon_btn(window, RESTART_MENU_RECT, restart_image)


def draw_podium_button_menu(window, podium_image):
    return _draw_styled_icon_btn(window, PODIUM_MENU_RECT, podium_image, active=podium_visible)


def draw_sound_button_menu(window, sound_image, music_info=True):
    return _draw_styled_icon_btn(window, SOUND_MENU_RECT, sound_image, muted=not music_info)


def toggle_podium():
    global podium_visible, settings_visible
    podium_visible = not podium_visible
    if podium_visible:
        settings_visible = False


def toggle_settings():
    global settings_visible, podium_visible
    settings_visible = not settings_visible
    if settings_visible:
        podium_visible = False


def close_all_menus():
    global settings_visible, podium_visible
    settings_visible = False
    podium_visible = False


def delete_antigravity_lines(space, forme_a_enlever):
    if forme_a_enlever in space.shapes:
        space.remove(forme_a_enlever)