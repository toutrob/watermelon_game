import math
import random
import time
import pygame
import boutons
import settings_manager
from boules import Boules
from GameState import (
    WINDOW_SIZE, WINDOW_WIDTH, WINDOW_HEIGHT,
    BOX_LEFT, BOX_RIGHT, BOX_WIDTH, BOX_HEIGHT,
    BOX_TOP_SCREEN, BOX_BOTTOM_SCREEN, BOX_CENTER_X,
    UFO_X, UFO_NEXT_TEXT_Y
)

class PygameStuff:
    pygame.init()
    pygame.mixer.init()

    def __init__(self, game_state):
        self.game_state = game_state
        self.window_size = WINDOW_SIZE

        self.settings = settings_manager.load_settings()
        self.dragging_slider = None
        self.ignore_focus_loss_until = 0.0

        self.display_surface = None
        self.window = None

        # 1. Créer la fenêtre avant de charger/convertir les images
        self.apply_display_settings(save=False, rebuild_assets=False)
        pygame.display.set_caption("Watermelon Game")

        # 2. Charger les images sources brutes UNE SEULE FOIS en mémoire
        self._raw_bg = pygame.image.load("espace watermelon game (2).png").convert()
        self._raw_quit = pygame.image.load('exit-run.png').convert_alpha()
        self._raw_restart = pygame.image.load('restart.png').convert_alpha()
        self._raw_podium = pygame.image.load('podium.png').convert_alpha()
        self._raw_sound = pygame.image.load('music_off.png').convert_alpha()
        self._raw_antigravity = pygame.image.load('pomme.png').convert_alpha()
        self._raw_delete_boule = pygame.image.load(
            'png-clipart-black-hole-car-black-hole-spiral-rim-thumbnail.png'
        ).convert_alpha()
        self._raw_life_cycle = pygame.image.load('Design_sans_titre__3_-removebg-preview.png').convert_alpha()

        # 3. Générer toutes les polices et images à la résolution native choisie
        self.rebuild_scaled_assets()

        self.chamber_stars = [
            [
                random.uniform(BOX_LEFT + 8, BOX_RIGHT - 8),
                random.uniform(BOX_TOP_SCREEN + 5, BOX_BOTTOM_SCREEN - 5),
                random.uniform(0.4, 1.4),
                random.choice([(140, 200, 255), (200, 160, 255), (255, 255, 255)])
            ]
            for _ in range(32)
        ]

        self.particles = []
        self.shockwaves = []
        self.floating_texts = []

        pygame.mixer.music.load('musique_fond.mp3')
        pygame.mixer.music.play(-1)
        self.new_boule1 = pygame.mixer.Sound("nouvelle_boule1.mp3")
        self.new_boule2 = pygame.mixer.Sound("nouvelle_boule2.mp3")
        self.new_boule3 = pygame.mixer.Sound("nouvelle_boule3.mp3")
        self.fusion_boule = pygame.mixer.Sound("fusion_boule.mp3")
        self.red_screen = pygame.mixer.Sound("ecran_rouge.mp3")
        self.game_over_sound = pygame.mixer.Sound("game_over.mp3")
        self.antigravity_sound = pygame.mixer.Sound("antigravity.mp3")
        self.delete_boules_sound = pygame.mixer.Sound("delete_boules.mp3")

        self.sfx_sounds = [
            self.new_boule1, self.new_boule2, self.new_boule3,
            self.fusion_boule, self.red_screen, self.game_over_sound,
            self.antigravity_sound, self.delete_boules_sound
        ]
        self.apply_audio_settings(save=False)

    def rebuild_scaled_assets(self):
        """Reconstruit toutes les polices, surfaces et icônes à la résolution native actuelle (ex: 1080p)."""
        rw, rh = settings_manager.get_render_size()
        sc = settings_manager.sc

        self.font_score = pygame.font.SysFont('nirmala ui', max(14, sc(32)), bold=True)
        self.font_sub = pygame.font.SysFont('nirmala ui', max(11, sc(18)), bold=True)
        self.font_small = pygame.font.SysFont('nirmala ui', max(10, sc(15)), bold=True)
        self.font_score_menu = pygame.font.SysFont('nirmala ui', max(18, sc(40)), bold=True)
        self.font_next_boule = pygame.font.SysFont('nirmala ui', max(11, sc(18)), bold=True)
        self.font_end = pygame.font.SysFont('adlam display', max(24, sc(58)))
        self.font_delete_boule = pygame.font.SysFont('nirmala ui', max(10, sc(16)), bold=True)
        self.font_popup = pygame.font.SysFont('nirmala ui', max(12, sc(24)), bold=True)
        self.font_podium_rank = pygame.font.SysFont('nirmala ui', max(14, sc(26)), bold=True)
        self.font_podium_score = pygame.font.SysFont('nirmala ui', max(12, sc(22)), bold=True)

        self.red_game_over = pygame.Surface((rw, rh))
        self.red_game_over.set_alpha(0)
        self.red_game_over.fill((225, 80, 110))

        # Fond vitré spatial de la cuve en pixels natifs
        gw, gh = sc(BOX_WIDTH), sc(BOX_HEIGHT)
        self.chamber_glass = pygame.Surface((gw, gh), pygame.SRCALPHA)
        self.chamber_glass.fill((10, 14, 36, 90))
        step_x = max(8, sc(44))
        step_y = max(8, sc(40))
        for gx in range(step_x, gw, step_x):
            pygame.draw.line(self.chamber_glass, (70, 120, 210, 18), (gx, 0), (gx, gh), 1)
        for gy in range(step_y, gh, step_y):
            pygame.draw.line(self.chamber_glass, (70, 120, 210, 18), (0, gy), (gw, gy), 1)

        # Images redimensionnées proprement depuis les sources originales
        self.background_image = pygame.transform.smoothscale(self._raw_bg, (rw, rh))

        icon_menu_sz = max(16, sc(32))
        icon_bar_sz = max(18, sc(34))
        self.quit_image = pygame.transform.smoothscale(self._raw_quit, (icon_menu_sz, icon_menu_sz))
        self.restart_image = pygame.transform.smoothscale(self._raw_restart, (icon_menu_sz, icon_menu_sz))
        self.podium_image = pygame.transform.smoothscale(self._raw_podium, (icon_menu_sz, icon_menu_sz))
        self.sound_image = pygame.transform.smoothscale(self._raw_sound, (icon_menu_sz, icon_menu_sz))
        self.antigravity_image = pygame.transform.smoothscale(self._raw_antigravity, (icon_bar_sz, icon_bar_sz))
        self.delete_boule_image = pygame.transform.smoothscale(self._raw_delete_boule, (icon_bar_sz, icon_bar_sz))

        lc_w = max(20, sc(self._raw_life_cycle.get_width()))
        lc_h = max(20, sc(self._raw_life_cycle.get_height()))
        self.image_boules_life_cycle = pygame.transform.smoothscale(self._raw_life_cycle, (lc_w, lc_h))
        self.life_cycle_rect = self.image_boules_life_cycle.get_rect(center=settings_manager.sp(148, 435))

        # Mettre à jour la référence de fenêtre de toutes les boules déjà présentes
        for ball in Boules.instances:
            ball.window = self.window

    def apply_display_settings(self, save=True, rebuild_assets=True):
        """Applique la résolution de rendu native ET le mode Fenêtré / Plein Écran indépendamment."""
        self.ignore_focus_loss_until = time.time() + 0.6
        rw, rh = tuple(self.settings["resolution"])
        settings_manager.set_render_size(rw, rh)

        if self.settings["fullscreen"]:
            try:
                # Rendu natif à (rw, rh) en plein écran (ex: vrai 1920x1080)
                self.display_surface = pygame.display.set_mode((rw, rh), pygame.SCALED | pygame.FULLSCREEN)
                self.window = self.display_surface
                settings_manager.set_viewport(0, 0, rw, rh)
            except pygame.error:
                self.display_surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                self.window = pygame.Surface((rw, rh))
                mw, mh = self.display_surface.get_size()
                scale = min(mw / rw, mh / rh)
                vw, vh = int(rw * scale), int(rh * scale)
                ox, oy = (mw - vw) // 2, (mh - vh) // 2
                settings_manager.set_viewport(ox, oy, vw, vh)
        else:
            self.display_surface = pygame.display.set_mode((rw, rh))
            self.window = self.display_surface
            settings_manager.set_viewport(0, 0, rw, rh)

        if rebuild_assets:
            self.rebuild_scaled_assets()

        if save:
            settings_manager.save_settings(self.settings)

    def toggle_fullscreen(self):
        self.settings["fullscreen"] = not self.settings["fullscreen"]
        self.apply_display_settings(save=True)

    def apply_audio_settings(self, save=True):
        music_vol = self.settings["music_volume"]
        sfx_vol = self.settings["sfx_volume"]

        pygame.mixer.music.set_volume(music_vol)
        for snd in self.sfx_sounds:
            snd.set_volume(sfx_vol)

        if save:
            settings_manager.save_settings(self.settings)

    def present(self):
        """Affiche la frame rendue à l'écran."""
        if self.window is not self.display_surface:
            ox, oy, vw, vh = settings_manager.get_viewport()
            if ox > 0 or oy > 0:
                self.display_surface.fill((0, 0, 0))
            if (vw, vh) == self.window.get_size():
                self.display_surface.blit(self.window, (ox, oy))
            else:
                scaled = pygame.transform.smoothscale(self.window, (vw, vh))
                self.display_surface.blit(scaled, (ox, oy))

        pygame.display.flip()

    def _update_slider_value(self, slider_name, mouse_x):
        rect = boutons.MUSIC_SLIDER_RECT if slider_name == "music" else boutons.SFX_SLIDER_RECT
        ratio = (mouse_x - rect.left) / max(1, rect.width)
        ratio = max(0.0, min(1.0, ratio))

        if slider_name == "music":
            self.settings["music_volume"] = round(ratio, 2)
            if ratio > 0 and not self.game_state.music_info:
                self.game_state.music_info = True
                if not self.game_state.red_screen_playing:
                    pygame.mixer.music.unpause()
        else:
            self.settings["sfx_volume"] = round(ratio, 2)

        self.apply_audio_settings(save=False)

    def handle_settings_event(self, event):
        """Gère les interactions dans le menu Paramètres (résolution et plein écran indépendants)."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = settings_manager.get_mouse_pos()

            if (
                boutons.SETTINGS_MENU_RECT.collidepoint(mouse_pos)
                or boutons.SETTINGS_CLOSE_RECT.collidepoint(mouse_pos)
                or not boutons.SETTINGS_PANEL_RECT.collidepoint(mouse_pos)
            ):
                self.dragging_slider = None
                boutons.settings_visible = False
                return

            # Mode d'affichage : change uniquement fullscreen, conserve la résolution
            if boutons.BTN_WINDOWED_RECT.collidepoint(mouse_pos):
                if self.settings["fullscreen"]:
                    self.settings["fullscreen"] = False
                    self.apply_display_settings(save=True)
                return

            if boutons.BTN_FULLSCREEN_RECT.collidepoint(mouse_pos):
                if not self.settings["fullscreen"]:
                    self.settings["fullscreen"] = True
                    self.apply_display_settings(save=True)
                return

            # Résolution de rendu : change uniquement la résolution, conserve le mode fenêtré ou plein écran
            for res, rect in boutons.RES_BUTTON_RECTS.items():
                if rect.collidepoint(mouse_pos):
                    if tuple(self.settings["resolution"]) != res:
                        self.settings["resolution"] = [res[0], res[1]]
                        self.apply_display_settings(save=True)
                    return

            if boutons.MUSIC_SLIDER_RECT.inflate(18, 24).collidepoint(mouse_pos):
                self.dragging_slider = "music"
                self._update_slider_value("music", mouse_pos[0])
                return

            if boutons.SFX_SLIDER_RECT.inflate(18, 24).collidepoint(mouse_pos):
                self.dragging_slider = "sfx"
                self._update_slider_value("sfx", mouse_pos[0])
                return

        elif event.type == pygame.MOUSEMOTION and self.dragging_slider is not None:
            mouse_pos = settings_manager.get_mouse_pos()
            self._update_slider_value(self.dragging_slider, mouse_pos[0])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging_slider is not None:
                was_sfx = (self.dragging_slider == "sfx")
                self.dragging_slider = None
                settings_manager.save_settings(self.settings)
                if was_sfx and self.settings["sfx_volume"] > 0:
                    self.new_boule1.play()

    def _draw_settings_option_btn(self, rect, label, selected=False):
        mouse_pos = settings_manager.get_mouse_pos()
        hovered = rect.collidepoint(mouse_pos)
        r = settings_manager.sr(rect)
        br = max(4, settings_manager.sc(10))

        surf = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
        if selected:
            bg = (15, 130, 235, 230)
            border = (140, 230, 255)
            txt_col = (255, 255, 255)
            bw = max(1, settings_manager.sc(2))
        elif hovered:
            bg = (40, 58, 108, 225)
            border = (115, 175, 255)
            txt_col = (240, 248, 255)
            bw = max(1, settings_manager.sc(2))
        else:
            bg = (22, 30, 62, 205)
            border = (60, 82, 135)
            txt_col = (210, 225, 250)
            bw = max(1, settings_manager.sc(1))

        pygame.draw.rect(surf, bg, surf.get_rect(), border_radius=br)
        pygame.draw.rect(surf, border, surf.get_rect(), width=bw, border_radius=br)
        self.window.blit(surf, r.topleft)

        txt = self.font_sub.render(label, True, txt_col)
        self.window.blit(txt, txt.get_rect(center=r.center))

    def _draw_volume_slider(self, rect, value, accent_color):
        mouse_pos = settings_manager.get_mouse_pos()
        hovered = rect.inflate(16, 20).collidepoint(mouse_pos)
        r = settings_manager.sr(rect)
        br = max(3, settings_manager.sc(6))

        pygame.draw.rect(self.window, (28, 38, 76), r, border_radius=br)

        fill_w = int(r.width * value)
        if fill_w > 0:
            fill_rect = pygame.Rect(r.left, r.top, max(br * 2, fill_w), r.height)
            pygame.draw.rect(self.window, accent_color, fill_rect, border_radius=br)

        pygame.draw.rect(self.window, (90, 125, 195), r, width=1, border_radius=br)

        knob_x = r.left + int(r.width * value)
        knob_y = r.centery
        knob_r = max(4, settings_manager.sc(11 if hovered else 9))
        pygame.draw.circle(self.window, (240, 248, 255), (knob_x, knob_y), knob_r)
        pygame.draw.circle(self.window, accent_color, (knob_x, knob_y), knob_r, max(2, settings_manager.sc(3)))

        pct_surf = self.font_sub.render(f"{int(round(value * 100))}%", True, (235, 242, 255))
        self.window.blit(pct_surf, pct_surf.get_rect(midright=(settings_manager.sc(905), knob_y)))

    def draw_settings_menu(self):
        overlay = pygame.Surface(self.window.get_size(), pygame.SRCALPHA)
        overlay.fill((6, 10, 24, 155))
        self.window.blit(overlay, (0, 0))

        pr = boutons.SETTINGS_PANEL_RECT
        self._draw_panel(pr.x, pr.y, pr.width, pr.height, border_color=(90, 175, 255), bg_alpha=242)

        title = self.font_score_menu.render("PARAMÈTRES", True, (130, 210, 255))
        self.window.blit(title, title.get_rect(center=settings_manager.sp(BOX_CENTER_X, 128)))

        # 1. Mode d'affichage
        lbl_mode = self.font_sub.render("Mode d'affichage", True, (200, 220, 255))
        self.window.blit(lbl_mode, settings_manager.sp(375, 166))

        is_fs = self.settings["fullscreen"]
        self._draw_settings_option_btn(boutons.BTN_WINDOWED_RECT, "Fenêtré", selected=not is_fs)
        self._draw_settings_option_btn(boutons.BTN_FULLSCREEN_RECT, "Plein Écran (F11)", selected=is_fs)

        # 2. Résolution de rendu (indépendante du plein écran)
        lbl_res = self.font_sub.render("Résolution de rendu (16:9)", True, (200, 220, 255))
        self.window.blit(lbl_res, settings_manager.sp(375, 258))

        cur_res = tuple(self.settings["resolution"])
        for res, rect in boutons.RES_BUTTON_RECTS.items():
            self._draw_settings_option_btn(rect, f"{res[0]}×{res[1]}", selected=(cur_res == res))

        # 3. Volume Musique
        lbl_mus = self.font_sub.render("Volume Musique", True, (200, 220, 255))
        self.window.blit(lbl_mus, settings_manager.sp(375, 355))
        self._draw_volume_slider(boutons.MUSIC_SLIDER_RECT, self.settings["music_volume"], (0, 160, 255))

        # 4. Volume Effets sonores
        lbl_sfx = self.font_sub.render("Volume Effets sonores", True, (200, 220, 255))
        self.window.blit(lbl_sfx, settings_manager.sp(375, 435))
        self._draw_volume_slider(boutons.SFX_SLIDER_RECT, self.settings["sfx_volume"], (155, 75, 255))

        # Raccourcis
        hint = self.font_small.render("Raccourcis : F11 (Plein Écran)   •   P / Échap (Pause)", True, (150, 175, 220))
        self.window.blit(hint, hint.get_rect(center=settings_manager.sp(BOX_CENTER_X, 526)))

        # Bouton Fermer
        mouse_pos = settings_manager.get_mouse_pos()
        close_hov = boutons.SETTINGS_CLOSE_RECT.collidepoint(mouse_pos)
        close_col = (40, 165, 255) if close_hov else (25, 125, 220)
        cr = settings_manager.sr(boutons.SETTINGS_CLOSE_RECT)
        br = max(4, settings_manager.sc(11))
        pygame.draw.rect(self.window, close_col, cr, border_radius=br)
        pygame.draw.rect(self.window, (180, 230, 255), cr, width=max(1, settings_manager.sc(2)), border_radius=br)
        close_txt = self.font_sub.render("Fermer", True, (255, 255, 255))
        self.window.blit(close_txt, close_txt.get_rect(center=cr.center))

    def _draw_panel(self, x, y, w, h, border_color=(90, 120, 200), bg_alpha=185):
        r = settings_manager.sr(pygame.Rect(x, y, w, h))
        br = max(4, settings_manager.sc(14))
        bw = max(1, settings_manager.sc(2))
        panel = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (15, 20, 42, bg_alpha), panel.get_rect(), border_radius=br)
        pygame.draw.rect(panel, border_color, panel.get_rect(), width=bw, border_radius=br)
        self.window.blit(panel, r.topleft)

    def draw_chamber_backdrop(self, update=True):
        self.window.blit(self.chamber_glass, settings_manager.sp(BOX_LEFT, BOX_TOP_SCREEN))

        antigrav = self.game_state.can_draw_the_gravity_line
        for star in self.chamber_stars:
            if update:
                if antigrav:
                    star[1] -= star[2] * 3.2
                    if star[1] < BOX_TOP_SCREEN + 5:
                        star[1] = BOX_BOTTOM_SCREEN - 5
                        star[0] = random.uniform(BOX_LEFT + 8, BOX_RIGHT - 8)
                else:
                    star[1] += star[2] * 0.6
                    if star[1] > BOX_BOTTOM_SCREEN - 5:
                        star[1] = BOX_TOP_SCREEN + 5
                        star[0] = random.uniform(BOX_LEFT + 8, BOX_RIGHT - 8)

            sx, sy = settings_manager.sp(star[0], star[1])
            if antigrav:
                pygame.draw.line(
                    self.window, (100, 240, 255),
                    (sx, sy), (sx, sy + settings_manager.sc(8)),
                    max(1, settings_manager.sc(2))
                )
            else:
                rad = max(1, settings_manager.sc(2 if star[2] > 0.9 else 1))
                pygame.draw.circle(self.window, star[3], (sx, sy), rad)

    def _draw_plasma_beam(self, p1, p2, outer_col, core_col=(235, 250, 255)):
        sp1 = settings_manager.sp(*p1)
        sp2 = settings_manager.sp(*p2)
        pygame.draw.line(self.window, outer_col, sp1, sp2, max(4, settings_manager.sc(11)))
        mid_col = (
            max(0, min(255, (outer_col[0] + core_col[0]) // 2)),
            max(0, min(255, (outer_col[1] + core_col[1]) // 2)),
            max(0, min(255, (outer_col[2] + core_col[2]) // 2))
        )
        pygame.draw.line(self.window, mid_col, sp1, sp2, max(2, settings_manager.sc(6)))
        pygame.draw.line(self.window, core_col, sp1, sp2, max(1, settings_manager.sc(2)))

    def _draw_emitter_node(self, pos, color):
        sx, sy = settings_manager.sp(*pos)
        r_out = max(4, settings_manager.sc(10))
        r_in = max(2, settings_manager.sc(4))
        bw = max(1, settings_manager.sc(2))
        pygame.draw.circle(self.window, (20, 28, 58), (sx, sy), r_out)
        pygame.draw.circle(self.window, color, (sx, sy), r_out, bw)
        pygame.draw.circle(self.window, (240, 250, 255), (sx, sy), r_in)

    def draw_danger_zone_and_balls(self, danger_balls_info):
        """Affiche la barre circulaire continue (sans crans ni chrono) en sens antihoraire."""
        bar_color = (*Boules.DANGER_SPACE_RED, 220)
        line_w = max(2, settings_manager.sc(5))
        cap_r = max(1, line_w // 2)

        for ball, elapsed in danger_balls_info:
            bx, by = settings_manager.sp(*ball.get_screen_pos())
            r = settings_manager.sc(ball.radius)
            ratio = min(1.0, max(0.0, elapsed / 3.0))

            ring_r = r + settings_manager.sc(7)
            pad = settings_manager.sc(8)
            surf_size = (ring_r + pad) * 2
            bar_surf = pygame.Surface((surf_size, surf_size), pygame.SRCALPHA)
            cx, cy = surf_size // 2, surf_size // 2

            steps = max(2, int(90 * ratio))
            points = []
            for i in range(steps + 1):
                t_step = (i / steps) * ratio
                angle = -math.pi / 2 - t_step * math.tau
                px = cx + math.cos(angle) * ring_r
                py = cy + math.sin(angle) * ring_r
                points.append((px, py))

            if len(points) >= 2:
                pygame.draw.lines(bar_surf, bar_color, False, points, line_w)
                pygame.draw.circle(bar_surf, bar_color, (int(points[0][0]), int(points[0][1])), cap_r)
                pygame.draw.circle(bar_surf, bar_color, (int(points[-1][0]), int(points[-1][1])), cap_r)

            self.window.blit(bar_surf, bar_surf.get_rect(center=(bx, by)))

    def affichage_image(self):
        t = time.time()
        pulse = int(30 * math.sin(t * 4.0))

        if self.game_state.can_draw_the_gravity_line:
            beam_col = (40, 230, 255)
        else:
            beam_col = (
                max(0, min(255, 75 + pulse // 2)),
                max(0, min(255, 135 + pulse)),
                255
            )

        self._draw_plasma_beam((BOX_LEFT, BOX_TOP_SCREEN), (BOX_LEFT, BOX_BOTTOM_SCREEN), beam_col)
        self._draw_plasma_beam((BOX_RIGHT, BOX_TOP_SCREEN), (BOX_RIGHT, BOX_BOTTOM_SCREEN), beam_col)
        self._draw_plasma_beam((BOX_LEFT, BOX_BOTTOM_SCREEN), (BOX_RIGHT, BOX_BOTTOM_SCREEN), beam_col)

        if self.game_state.can_draw_the_gravity_line:
            self._draw_plasma_beam((BOX_LEFT, BOX_TOP_SCREEN), (BOX_RIGHT, BOX_TOP_SCREEN), (0, 245, 255))
            pts = [settings_manager.sp(BOX_LEFT, BOX_TOP_SCREEN)]
            for x in range(BOX_LEFT + 25, BOX_RIGHT, 25):
                pts.append(settings_manager.sp(x, BOX_TOP_SCREEN + random.randint(-5, 5)))
            pts.append(settings_manager.sp(BOX_RIGHT, BOX_TOP_SCREEN))
            pygame.draw.lines(self.window, (220, 255, 255), False, pts, max(1, settings_manager.sc(2)))

        corners = [
            (BOX_LEFT, BOX_TOP_SCREEN),
            (BOX_RIGHT, BOX_TOP_SCREEN),
            (BOX_LEFT, BOX_BOTTOM_SCREEN),
            (BOX_RIGHT, BOX_BOTTOM_SCREEN),
        ]
        for corner in corners:
            self._draw_emitter_node(corner, beam_col)

        self.window.blit(self.image_boules_life_cycle, self.life_cycle_rect.topleft)

        self._draw_panel(24, 82, 240, 88)
        score_surf = self.font_score.render(f"Score : {self.game_state.score}", True, (255, 255, 255))
        self.window.blit(score_surf, settings_manager.sp(39, 90))

        best_score = max([self.game_state.score] + self.game_state.highscores) if self.game_state.highscores else self.game_state.score
        best_surf = self.font_sub.render(f"Record : {best_score}", True, (255, 215, 80))
        self.window.blit(best_surf, settings_manager.sp(41, 136))

        next_boule = self.font_next_boule.render("NEXT :", True, (20, 30, 55))
        rect_next_boule = next_boule.get_rect(center=settings_manager.sp(UFO_X, UFO_NEXT_TEXT_Y))
        self.window.blit(next_boule, rect_next_boule)

    def draw_power_bars(self):
        diff = self.game_state.money_power - self.game_state.display_money_power
        self.game_state.display_money_power += diff * 0.2

        boutons.draw_integrated_power_bar(
            self.window,
            boutons.DELETE_CLICK_ZONE,
            self.delete_boule_image,
            "TROU NOIR",
            self.game_state.display_money_power,
            self.game_state.delete_cost,
            theme_color=(150, 45, 245),
            active=self.game_state.can_delete_a_boule,
            active_text="CIBLEZ UNE PLANÈTE"
        )

        anti_text = ""
        if self.game_state.can_draw_the_gravity_line and self.game_state.time_without_gravity:
            rem = max(0.0, 3.0 - (time.time() - self.game_state.time_without_gravity))
            anti_text = f"ACTIF : {rem:.1f}s"

        is_armed = time.time() < getattr(self.game_state, "antigravity_armed_until", 0.0)

        boutons.draw_integrated_power_bar(
            self.window,
            boutons.ANTIGRAVITY_CLICK_ZONE,
            self.antigravity_image,
            "ANTIGRAVITÉ",
            self.game_state.display_money_power,
            self.game_state.antigravity_cost,
            theme_color=(0, 150, 255),
            active=self.game_state.can_draw_the_gravity_line,
            active_text=anti_text,
            armed=is_armed
        )

    def trigger_merge_vfx(self, x, y, radius, color, points_gained):
        self.shockwaves.append({
            "x": x, "y": y,
            "r": max(8, radius // 2),
            "max_r": radius + 45,
            "color": color,
            "alpha": 230
        })

        count = min(35, 12 + radius // 4)
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(1.8, 6.5)
            self.particles.append({
                "x": float(x), "y": float(y),
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd - 1.0,
                "r": random.uniform(2.5, 5.5),
                "color": color,
                "life": 1.0,
                "decay": random.uniform(0.025, 0.045)
            })

        self.floating_texts.append({
            "x": float(x), "y": float(y - radius // 2),
            "text": f"+{points_gained}",
            "color": (255, 245, 150),
            "life": 1.0
        })

    def trigger_blackhole_vfx(self, x, y, radius, color=(185, 75, 255)):
        self.shockwaves.append({
            "x": x, "y": y,
            "r": radius + 35,
            "max_r": 4,
            "color": color,
            "alpha": 250,
            "implode": True
        })
        for _ in range(28):
            ang = random.uniform(0, math.tau)
            dist = random.uniform(radius * 0.5, radius * 1.45)
            px = x + math.cos(ang) * dist
            py = y + math.sin(ang) * dist
            self.particles.append({
                "x": px, "y": py,
                "vx": (x - px) * 0.08,
                "vy": (y - py) * 0.08,
                "r": random.uniform(3.0, 6.0),
                "color": color,
                "life": 1.0,
                "decay": 0.04
            })

    def update_and_draw_vfx(self, update=True):
        sc = settings_manager.sc
        for sw in list(self.shockwaves):
            if update:
                if sw.get("implode"):
                    sw["r"] += (sw["max_r"] - sw["r"]) * 0.22
                    sw["alpha"] -= 14
                else:
                    sw["r"] += (sw["max_r"] - sw["r"]) * 0.18
                    sw["alpha"] -= 12

            if sw["alpha"] <= 10:
                self.shockwaves.remove(sw)
                continue

            r_int = max(2, sc(sw["r"]))
            pad = max(4, sc(4))
            sw_surf = pygame.Surface((r_int * 2 + pad * 2, r_int * 2 + pad * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                sw_surf, (*sw["color"], max(0, min(255, int(sw["alpha"])))),
                (r_int + pad, r_int + pad), r_int, max(2, sc(3))
            )
            self.window.blit(sw_surf, sw_surf.get_rect(center=settings_manager.sp(sw["x"], sw["y"])))

        for p in list(self.particles):
            if update:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["vx"] *= 0.95
                p["vy"] = p["vy"] * 0.95 + 0.08
                p["life"] -= p["decay"]
            if p["life"] <= 0:
                self.particles.remove(p)
                continue

            rad = max(1, sc(p["r"] * p["life"]))
            alpha = max(0, min(255, int(255 * p["life"])))
            p_surf = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(p_surf, (*p["color"], alpha), (rad + 2, rad + 2), rad)
            px, py = settings_manager.sp(p["x"], p["y"])
            self.window.blit(p_surf, (px - rad, py - rad))

        for ft in list(self.floating_texts):
            if update:
                ft["y"] -= 1.3
                ft["life"] -= 0.025
            if ft["life"] <= 0:
                self.floating_texts.remove(ft)
                continue

            txt_surf = self.font_popup.render(ft["text"], True, ft["color"])
            shadow_surf = self.font_popup.render(ft["text"], True, (10, 12, 28))
            alpha = max(0, min(255, int(255 * min(1.0, ft["life"] * 1.4))))
            txt_surf.set_alpha(alpha)
            shadow_surf.set_alpha(alpha)

            pos = txt_surf.get_rect(center=settings_manager.sp(ft["x"], ft["y"]))
            sh = max(1, sc(2))
            self.window.blit(shadow_surf, (pos.x + sh, pos.y + sh))
            self.window.blit(txt_surf, pos)

    def delete_boule_message(self):
        self._draw_panel(966, 325, 290, 64, border_color=(180, 90, 255))
        msg1 = self.font_delete_boule.render("Cliquez sur une planète à aspirer", True, (255, 255, 255))
        msg2 = self.font_delete_boule.render("(Clic droit ou barre : Annuler)", True, (215, 185, 255))
        self.window.blit(msg1, msg1.get_rect(center=settings_manager.sp(1111, 345)))
        self.window.blit(msg2, msg2.get_rect(center=settings_manager.sp(1111, 368)))

    def draw_pause_overlay(self):
        overlay = pygame.Surface(self.window.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 12, 28, 195))
        self.window.blit(overlay, (0, 0))

        self._draw_panel(BOX_CENTER_X - 220, 265, 440, 190, border_color=(100, 180, 255), bg_alpha=240)
        title = self.font_score_menu.render("JEU EN PAUSE", True, (255, 255, 255))
        sub = self.font_sub.render("Cliquez sur la fenêtre ou appuyez sur P pour reprendre", True, (180, 215, 255))
        self.window.blit(title, title.get_rect(center=settings_manager.sp(BOX_CENTER_X, 330)))
        self.window.blit(sub, sub.get_rect(center=settings_manager.sp(BOX_CENTER_X, 390)))

    def _draw_podium_and_list(self, center_x, podium_bottom_y, step_scale=1.0):
        sc = settings_manager.sc
        scores = list(self.game_state.highscores[:5])
        while len(scores) < 5:
            scores.append(0)

        step_w = 128
        gap = 14
        podium_steps = [
            (1, 2, center_x - step_w - gap, int(92 * step_scale),  (195, 210, 230), (45, 58, 88, 215)),
            (0, 1, center_x,                int(128 * step_scale), (255, 215, 55),  (75, 60, 20, 225)),
            (2, 3, center_x + step_w + gap, int(68 * step_scale),  (230, 145, 85),  (70, 42, 28, 215)),
        ]

        for idx, rank, cx, h, main_col, bg_col in podium_steps:
            step_rect = settings_manager.sr(pygame.Rect(cx - step_w // 2, podium_bottom_y - h, step_w, h))
            br = max(4, sc(12))
            bw = max(2, sc(3 if rank == 1 else 2))

            step_surf = pygame.Surface((step_rect.width, step_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(step_surf, bg_col, step_surf.get_rect(), border_top_left_radius=br, border_top_right_radius=br)
            pygame.draw.rect(
                step_surf, main_col, step_surf.get_rect(),
                width=bw, border_top_left_radius=br, border_top_right_radius=br
            )
            self.window.blit(step_surf, step_rect.topleft)

            medal_pos = (step_rect.centerx, step_rect.top + sc(26))
            medal_r = max(8, sc(17))
            pygame.draw.circle(self.window, (20, 26, 48), medal_pos, medal_r)
            pygame.draw.circle(self.window, main_col, medal_pos, medal_r, max(1, sc(2)))
            rank_surf = self.font_podium_rank.render(str(rank), True, main_col)
            self.window.blit(rank_surf, rank_surf.get_rect(center=medal_pos))

            score_txt = f"{scores[idx]} pts"
            score_surf = self.font_podium_score.render(score_txt, True, main_col if rank == 1 else (240, 245, 255))
            self.window.blit(score_surf, score_surf.get_rect(center=(step_rect.centerx, step_rect.top - sc(18))))

        total_w = step_w * 3 + gap * 2 + 20
        pygame.draw.line(
            self.window, (120, 165, 240),
            settings_manager.sp(center_x - total_w // 2, podium_bottom_y),
            settings_manager.sp(center_x + total_w // 2, podium_bottom_y),
            max(2, sc(3))
        )

        list_start_y = podium_bottom_y + 20
        row_w = 380
        row_h = 38
        for idx in range(3, 5):
            y_pos = list_start_y + (idx - 3) * (row_h + 10)
            row_rect = settings_manager.sr(pygame.Rect(center_x - row_w // 2, y_pos, row_w, row_h))
            br = max(4, sc(10))

            row_surf = pygame.Surface((row_rect.width, row_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(row_surf, (24, 32, 64, 195), row_surf.get_rect(), border_radius=br)
            pygame.draw.rect(row_surf, (75, 105, 170), row_surf.get_rect(), width=max(1, sc(1)), border_radius=br)
            self.window.blit(row_surf, row_rect.topleft)

            rank_lbl = self.font_sub.render(f"#{idx + 1}", True, (165, 190, 235))
            val_lbl = self.font_sub.render(f"{scores[idx]} pts", True, (240, 245, 255))
            self.window.blit(rank_lbl, rank_lbl.get_rect(midleft=(row_rect.left + sc(22), row_rect.centery)))
            self.window.blit(val_lbl, val_lbl.get_rect(midright=(row_rect.right - sc(22), row_rect.centery)))

    def highscores_visibles(self):
        self._draw_panel(BOX_CENTER_X - 310, 90, 620, 530, border_color=(255, 215, 90), bg_alpha=240)
        title = self.font_score_menu.render("MEILLEURS SCORES", True, (255, 215, 90))
        self.window.blit(title, title.get_rect(center=settings_manager.sp(BOX_CENTER_X, 145)))

        self._draw_podium_and_list(center_x=BOX_CENTER_X, podium_bottom_y=430, step_scale=1.0)

    def game_over_screen(self):
        self.red_screen.stop()
        self.game_state.red_screen_playing = False
        if not self.game_state.game_over_sound_played:
            self.game_over_sound.play()
            self.game_state.game_over_sound_played = True

        overlay = pygame.Surface(self.window.get_size(), pygame.SRCALPHA)
        overlay.fill((8, 10, 24, 215))
        self.window.blit(overlay, (0, 0))

        self._draw_panel(BOX_CENTER_X - 310, 60, 620, 595, border_color=(255, 80, 60), bg_alpha=240)

        msg = self.font_end.render("GAME OVER", True, (255, 70, 50))
        self.window.blit(msg, msg.get_rect(center=settings_manager.sp(BOX_CENTER_X, 118)))

        score_surf = self.font_score.render(f"Score final : {self.game_state.score}", True, (255, 255, 255))
        self.window.blit(score_surf, score_surf.get_rect(center=settings_manager.sp(BOX_CENTER_X, 180)))

        self._draw_podium_and_list(center_x=BOX_CENTER_X, podium_bottom_y=425, step_scale=0.9)