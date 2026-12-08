import math
import time
import pygame
import pymunk
import boules
import settings_manager
from GameState import (
    WINDOW_HEIGHT, BOX_LEFT, BOX_RIGHT, BOX_TOP_PYMUNK, BOX_BOTTOM_PYMUNK
)

class Physic:
    def __init__(self, game_state, pygame_handler):
        self.space = pymunk.Space()
        self.space.gravity = (0, -1100)
        self.space.damping = 0.99

        # Stabilité accrue pour les piles avec gros écarts de masse
        self.space.iterations = 25
        self.space.collision_slop = 0.25

        top_wall_y = WINDOW_HEIGHT + 50
        floor_y = BOX_BOTTOM_PYMUNK + 3

        shape1 = pymunk.Segment(self.space.static_body, (BOX_LEFT, top_wall_y), (BOX_LEFT, BOX_BOTTOM_PYMUNK), 4)
        shape1.friction = 0.25
        shape1.elasticity = 0.06
        self.space.add(shape1)

        shape2 = pymunk.Segment(self.space.static_body, (BOX_RIGHT, top_wall_y), (BOX_RIGHT, BOX_BOTTOM_PYMUNK), 4)
        shape2.friction = 0.25
        shape2.elasticity = 0.06
        self.space.add(shape2)

        shape3 = pymunk.Segment(self.space.static_body, (BOX_LEFT, floor_y), (BOX_RIGHT, floor_y), 4)
        shape3.friction = 0.3
        shape3.elasticity = 0.05
        self.space.add(shape3)

        self.shape4 = None
        self.game_state = game_state
        self.pygame_handler = pygame_handler
        self.pygame_handler.physic_space = self

        # Applique l'option de mise en veille Pymunk (désactivée par défaut)
        self.apply_sleep_setting(self.pygame_handler.settings.get("physics_sleep", False))

    def apply_sleep_setting(self, enabled):
        """Active ou désactive le mode veille Pymunk (option Bêta)."""
        if enabled:
            self.space.sleep_time_threshold = 0.35
            self.space.idle_speed_threshold = 28.0
        else:
            self.space.sleep_time_threshold = float("inf")
            self.space.idle_speed_threshold = 0.0
            self.wake_all_balls()

    def wake_all_balls(self):
        """Réveille toutes les planètes endormies."""
        for ball in boules.Boules.instances:
            ball.center_masque.activate()

    def add_bar_antigravity(self):
        if self.game_state.can_draw_the_gravity_line:
            return
        self.pygame_handler.antigravity_sound.play()
        self.wake_all_balls()

        floor_y = BOX_BOTTOM_PYMUNK + 3
        for ball in boules.Boules.instances:
            bx, by = ball.center_masque.position
            min_x = BOX_LEFT + 4 + ball.radius
            max_x = BOX_RIGHT - 4 - ball.radius
            max_y = BOX_TOP_PYMUNK - 5 - ball.radius
            clamped_x = max(min_x, min(max_x, bx))
            clamped_y = min(max_y, max(floor_y + 4 + ball.radius, by))
            ball.center_masque.position = (clamped_x, clamped_y)
            ball.center_masque.velocity = (ball.center_masque.velocity.x * 0.5, 180)

        self.shape4 = pymunk.Segment(self.space.static_body, (BOX_LEFT, BOX_TOP_PYMUNK), (BOX_RIGHT, BOX_TOP_PYMUNK), 5)
        self.shape4.friction = 0.25
        self.shape4.elasticity = 0.06
        self.space.add(self.shape4)

        self.space.gravity = (0, 900)
        self.game_state.can_draw_the_gravity_line = True
        self.game_state.time_without_gravity = time.time()
        self.game_state.money_power -= self.game_state.antigravity_cost
        self.game_state.antigravity_cost += 250

    def enforce_boundaries(self):
        """Garde-fou d'urgence uniquement si une planète traverse réellement une paroi."""
        antigrav = self.game_state.can_draw_the_gravity_line
        floor_y = BOX_BOTTOM_PYMUNK + 3
        wall_thick = 4

        for ball in boules.Boules.instances:
            body = ball.center_masque
            if body.is_sleeping:
                continue

            bx, by = body.position
            if not (math.isfinite(bx) and math.isfinite(by)):
                body.position = ((BOX_LEFT + BOX_RIGHT) / 2.0, BOX_TOP_PYMUNK - ball.radius - 10)
                body.velocity = (0, 0)
                continue

            vx, vy = body.velocity
            r = ball.radius

            safe_min_x = BOX_LEFT + wall_thick + r
            safe_max_x = BOX_RIGHT - wall_thick - r
            safe_min_y = floor_y + wall_thick + r

            new_x, new_y = bx, by
            new_vx, new_vy = vx, vy

            if bx < BOX_LEFT + r:
                new_x = safe_min_x
                new_vx = max(0, vx)
            elif bx > BOX_RIGHT - r:
                new_x = safe_max_x
                new_vx = min(0, vx)

            if by < floor_y + r:
                new_y = safe_min_y
                new_vy = max(0, vy)

            if antigrav:
                max_y = BOX_TOP_PYMUNK - 5 - r
                if by > max_y + 2:
                    new_y = max_y
                    new_vy = min(0, vy)
            else:
                if by > WINDOW_HEIGHT + 120:
                    new_y = WINDOW_HEIGHT + 120
                    new_vy = min(0, vy)

            if (new_x, new_y) != (bx, by):
                body.position = (new_x, new_y)
                body.velocity = (new_vx, new_vy)

    def anti_gravity_function(self):
        if self.game_state.time_without_gravity is not None:
            if time.time() - self.game_state.time_without_gravity > 3:
                self.game_state.can_draw_the_gravity_line = False
                if self.shape4 is not None:
                    if self.shape4 in self.space.shapes:
                        self.space.remove(self.shape4)
                    self.shape4 = None
                self.space.gravity = (0, -1100)
                self.wake_all_balls()
                self.game_state.time_without_gravity = None
                self.game_state.time_elapsed.clear()
        else:
            self.game_state.time_without_gravity = time.time()

    def delte_ball_function(self, events=None):
        self.pygame_handler.delete_boule_message()
        mouse_pos = settings_manager.get_mouse_pos()

        hovered_ball = None
        for ball in reversed(boules.Boules.instances):
            if ball.is_clicked(mouse_pos):
                hovered_ball = ball
                break

        planet_color = (185, 75, 255)
        if hovered_ball is not None:
            bx, by = hovered_ball.get_screen_pos()
            draw_pos = settings_manager.sp(bx, by)
            cfg = boules.Boules.BALL_CONFIG.get(hovered_ball.type)
            if cfg is not None:
                planet_color = cfg[4]

            inner_color = (
                min(255, planet_color[0] + 65),
                min(255, planet_color[1] + 65),
                min(255, planet_color[2] + 65)
            )
            pulse_r = settings_manager.sc(hovered_ball.radius + 6 + int(3 * math.sin(time.time() * 10.0)))
            inner_r = settings_manager.sc(hovered_ball.radius + 2)
            pygame.draw.circle(
                self.pygame_handler.window, planet_color, draw_pos,
                pulse_r, max(2, settings_manager.sc(3))
            )
            pygame.draw.circle(
                self.pygame_handler.window, inner_color, draw_pos,
                inner_r, max(1, settings_manager.sc(1))
            )

        if events is None:
            return

        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3:
                    self.game_state.can_delete_a_boule = False
                    return

                if event.button == 1 and hovered_ball is not None:
                    bx, by = hovered_ball.get_screen_pos()
                    self.pygame_handler.delete_boules_sound.play()
                    self.pygame_handler.trigger_blackhole_vfx(bx, by, hovered_ball.radius, planet_color)

                    self.game_state.time_elapsed.pop(hovered_ball.center_masque, None)
                    if hovered_ball.ball_shape in self.space.shapes:
                        self.space.remove(hovered_ball.ball_shape, hovered_ball.center_masque)
                    if hovered_ball in boules.Boules.instances:
                        boules.Boules.instances.remove(hovered_ball)

                    self.wake_all_balls()

                    self.game_state.money_power -= self.game_state.delete_cost
                    self.game_state.delete_cost += 450
                    self.game_state.can_delete_a_boule = False
                    return