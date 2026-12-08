import math
import random
import time
import pygame
import boules
import settings_manager
from boules import Boules, Boule1, Boule2, Boule3, Boule4, Boule5
from GameState import (
    BOX_LEFT, BOX_RIGHT, BOX_CENTER_X, BOX_BOTTOM_SCREEN,
    WINDOW_HEIGHT, UFO_X, UFO_NEXT_BALL_Y
)

PREVIEW_MAP = {
    1: ("eris.png",      Boules.BALL_CONFIG[5][0], Boule1, Boules.BALL_CONFIG[5][4]),
    2: ("pluto 2.5.png", Boules.BALL_CONFIG[6][0], Boule2, Boules.BALL_CONFIG[6][4]),
    3: ("mercury 2.png", Boules.BALL_CONFIG[7][0], Boule3, Boules.BALL_CONFIG[7][4]),
    4: ("mars.png",      Boules.BALL_CONFIG[8][0], Boule4, Boules.BALL_CONFIG[8][4]),
    5: ("venus.png",     Boules.BALL_CONFIG[9][0], Boule5, Boules.BALL_CONFIG[9][4]),
}

_smooth_preview_x = float(BOX_CENTER_X)
_aim_surf_cache = None
_halo_surf_cache = {}
_ufo_holo_cache = None


def clear_caches():
    global _aim_surf_cache, _ufo_holo_cache
    _aim_surf_cache = None
    _ufo_holo_cache = None
    _halo_surf_cache.clear()


def get_clamped_drop_x(mouse_x, ball_type):
    _, radius, _, _ = PREVIEW_MAP.get(ball_type, PREVIEW_MAP[1])
    min_x = BOX_LEFT + radius + 4
    max_x = BOX_RIGHT - radius - 4
    return max(min_x, min(max_x, mouse_x))


def _get_landing_y(drop_x, start_y):
    landing_y = BOX_BOTTOM_SCREEN - 6
    for ball in boules.Boules.instances:
        bx, by = ball.get_screen_pos()
        if by > start_y:
            dx = abs(drop_x - bx)
            if dx < ball.radius:
                hit_y = int(by - math.sqrt(max(0, ball.radius * ball.radius - dx * dx)))
                if hit_y < landing_y:
                    landing_y = hit_y
    return max(start_y + 10, landing_y)


def _draw_discreet_aim_line(window, x, start_y, end_y, color):
    """Dessine la ligne de visée (alpha = 100/255) en réutilisant une surface pré-allouée."""
    global _aim_surf_cache
    sx = settings_manager.sc(x)
    sy1 = settings_manager.sc(start_y)
    sy2 = settings_manager.sc(end_y)
    height = sy2 - sy1
    if height <= 12:
        return

    w_surf = max(8, settings_manager.sc(10))
    max_h = settings_manager.sc(WINDOW_HEIGHT)
    if _aim_surf_cache is None or _aim_surf_cache.get_size() != (w_surf, max_h):
        _aim_surf_cache = pygame.Surface((w_surf, max_h), pygame.SRCALPHA)

    _aim_surf_cache.fill((0, 0, 0, 0))
    cx = w_surf // 2
    step = max(6, settings_manager.sc(14))
    dash = max(3, settings_manager.sc(7))
    line_w = max(1, settings_manager.sc(2))
    dot_r = max(2, settings_manager.sc(3))

    for y in range(0, height - dash, step):
        progress = y / height
        alpha = int(100 * (1.0 - 0.35 * progress))
        pygame.draw.line(_aim_surf_cache, (*color, alpha), (cx, y), (cx, min(height, y + dash)), line_w)

    pygame.draw.circle(_aim_surf_cache, (*color, 120), (cx, height - dot_r), dot_r)
    window.blit(_aim_surf_cache, (sx - cx, sy1), area=pygame.Rect(0, 0, w_surf, height))


def create_planete(window, space, position_x, ball_type):
    decalage = random.uniform(-0.4, 0.4)
    if ball_type not in PREVIEW_MAP:
        ball_type = 1

    _, _, planet_cls, _ = PREVIEW_MAP[ball_type]
    clamped_x = get_clamped_drop_x(position_x, ball_type)
    spawn_y_pymunk = WINDOW_HEIGHT - 65
    planete = planet_cls(window, (clamped_x + decalage, spawn_y_pymunk), space, is_merge=False)
    planete.gravity()
    planete.center_masque.velocity = (0, -280)


def create_preview_ball(window, space, mouse_pos, ball_type, Next_Bouboule, dt=1 / 60.0):
    global _smooth_preview_x
    if ball_type in PREVIEW_MAP:
        sprite_name, radius, _, glow_col = PREVIEW_MAP[ball_type]
        target_x = get_clamped_drop_x(mouse_pos, ball_type)

        # Lissage indépendant des FPS (30 / 60 / 120 FPS)
        lerp_alpha = 1.0 - (0.65 ** (dt * 60.0))
        _smooth_preview_x += (target_x - _smooth_preview_x) * lerp_alpha
        draw_x = int(_smooth_preview_x)

        t = time.time()
        bob_y = 55 + int(math.sin(t * 5.0) * 3)

        start_line_y = bob_y + radius + 10
        end_line_y = _get_landing_y(draw_x, start_line_y)
        _draw_discreet_aim_line(window, draw_x, start_line_y, end_line_y, glow_col)

        r_px = settings_manager.sc(radius)
        pad = settings_manager.sc(12)
        surf_sz = (r_px + pad) * 2
        draw_pos = settings_manager.sp(draw_x, bob_y)

        if surf_sz not in _halo_surf_cache:
            _halo_surf_cache[surf_sz] = pygame.Surface((surf_sz, surf_sz), pygame.SRCALPHA)
        halo_surf = _halo_surf_cache[surf_sz]
        halo_surf.fill((0, 0, 0, 0))

        c = r_px + pad
        pulse = int(50 + 25 * math.sin(t * 6.0))
        pygame.draw.circle(halo_surf, (*glow_col, pulse), (c, c), r_px + settings_manager.sc(8))
        pygame.draw.circle(halo_surf, (*glow_col, 160), (c, c), r_px + settings_manager.sc(4), max(1, settings_manager.sc(2)))
        window.blit(halo_surf, halo_surf.get_rect(center=draw_pos))

        image = Boules.get_cached_sprite(sprite_name, radius)
        rect = image.get_rect(center=draw_pos)
        window.blit(image, rect.topleft)
    else:
        pygame.draw.circle(window, (0, 0, 0), settings_manager.sp(mouse_pos, 55), settings_manager.sc(10))


def next_ball(window, space, next_ball_type, anim_start_time=0.0):
    global _ufo_holo_cache
    if next_ball_type in PREVIEW_MAP:
        sprite_name, radius, _, glow_col = PREVIEW_MAP[next_ball_type]
        t = time.time()
        center_x = UFO_X
        center_y = UFO_NEXT_BALL_Y + int(math.sin(t * 3.8) * 6)
        draw_pos = settings_manager.sp(center_x, center_y)

        holo_sz = settings_manager.sc(130)
        if _ufo_holo_cache is None or _ufo_holo_cache.get_width() != holo_sz:
            _ufo_holo_cache = pygame.Surface((holo_sz, holo_sz), pygame.SRCALPHA)
        _ufo_holo_cache.fill((0, 0, 0, 0))

        hc = holo_sz // 2
        ring_r1 = settings_manager.sc(radius + 10 + 4 * math.sin(t * 4.5))
        ring_r2 = settings_manager.sc(radius + 18 + 4 * math.cos(t * 4.5))
        pygame.draw.circle(_ufo_holo_cache, (*glow_col, 60), (hc, hc), ring_r2)
        pygame.draw.circle(_ufo_holo_cache, (*glow_col, 175), (hc, hc), ring_r1, max(1, settings_manager.sc(2)))
        window.blit(_ufo_holo_cache, _ufo_holo_cache.get_rect(center=draw_pos))

        image = Boules.get_cached_sprite(sprite_name, radius)

        age = t - anim_start_time
        if age < 0.22:
            p = age / 0.22
            scale = 0.25 + 0.75 * math.sin(p * math.pi * 0.5)
            sz = max(4, int(image.get_width() * scale))
            image = pygame.transform.smoothscale(image, (sz, sz))

        rotated = pygame.transform.rotate(image, int((t * 28.0) % 360))
        rect = rotated.get_rect(center=draw_pos)
        window.blit(rotated, rect.topleft)
    else:
        pygame.draw.circle(window, (0, 0, 0), settings_manager.sp(UFO_X, UFO_NEXT_BALL_Y), settings_manager.sc(10))