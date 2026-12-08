import time
import settings_manager

# Doit être appelé AVANT toute initialisation de Pygame / SDL
settings_manager.enable_windows_dpi_awareness()

import pygame
import pymunk
import high_score
import Collisions
import Physic
import boutons
import boules
import fonctions_creation_boule
import RestartFunction
import GameState
import PygameStuff
from GameState import BOX_LEFT, BOX_RIGHT, BOX_TOP_PYMUNK

games_state = GameState.GameState()
pygame_handler = PygameStuff.PygameStuff(games_state)
physic_space = Physic.Physic(games_state, pygame_handler)

# Compatibilité universelle Pymunk 6.x et Pymunk 7.x+
for ball_type in range(5, 16):
    if hasattr(physic_space.space, "add_collision_handler"):
        handler = physic_space.space.add_collision_handler(ball_type, ball_type)
        handler.begin = lambda arbiter, space, data: Collisions.collision_callback(
            arbiter, physic_space.space, data, pygame_handler.window, games_state, pygame_handler
        )
    else:
        physic_space.space.on_collision(
            ball_type,
            ball_type,
            begin=lambda arbiter, space, data: Collisions.collision_callback(
                arbiter, physic_space.space, data, pygame_handler.window, games_state, pygame_handler
            ),
        )

clock = pygame.time.Clock()
DROP_COOLDOWN_MS = 180
DROP_ZONE_MARGIN = 75  # Élargit la zone de clic autour de la cuve (345..935) sans toucher aux pouvoirs (966)


def render_frozen_scene():
    """Redessine la scène figée (utile si l'utilisateur change de résolution dans les Paramètres)."""
    pygame_handler.window.blit(pygame_handler.background_image, (0, 0))
    pygame_handler.draw_chamber_backdrop(update=False)
    for ball in boules.Boules.instances:
        ball.draw(pygame_handler.window, freeze_rotation=True)
    if games_state.next_selected_ball_type is not None:
        fonctions_creation_boule.next_ball(
            pygame_handler.window, physic_space.space,
            games_state.next_selected_ball_type, games_state.next_ball_anim_time
        )
    pygame_handler.affichage_image()
    pygame_handler.update_and_draw_vfx(update=False)
    pygame_handler.draw_power_bars(dt=0.0)
    boutons.draw_restart_button_menu(pygame_handler.window, pygame_handler.restart_image)
    boutons.draw_quit_button_menu(pygame_handler.window, pygame_handler.quit_image)
    boutons.draw_podium_button_menu(pygame_handler.window, pygame_handler.podium_image)
    boutons.draw_sound_button_menu(pygame_handler.window, pygame_handler.sound_image, games_state.music_info)
    boutons.draw_settings_button_menu(pygame_handler.window)


def freeze_while_paused(for_settings=False):
    """Fige complètement l'exécution du jeu (arrière-plan, pause clavier ou menu Paramètres)."""
    if games_state.game_over:
        return

    games_state.paused = True
    pause_start = time.time()

    if not for_settings:
        pygame.mixer.music.pause()
        pygame.mixer.pause()
        render_frozen_scene()
        pygame_handler.draw_pause_overlay()
        pygame_handler.draw_fps_counter(clock.get_fps())
        pygame_handler.present()
    else:
        boutons.settings_visible = True

    while games_state.paused and games_state.running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                games_state.running = False
                games_state.paused = False
                boutons.settings_visible = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                pygame_handler.toggle_fullscreen()
                if not for_settings:
                    render_frozen_scene()
                    pygame_handler.draw_pause_overlay()
                    pygame_handler.draw_fps_counter(clock.get_fps())
                    pygame_handler.present()
            elif for_settings:
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    boutons.settings_visible = False
                    pygame_handler.dragging_slider = None
                elif ev.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
                    if time.time() >= pygame_handler.ignore_focus_loss_until:
                        pygame.mixer.music.pause()
                elif ev.type == pygame.WINDOWFOCUSGAINED:
                    if games_state.music_info and not games_state.red_screen_playing:
                        pygame.mixer.music.unpause()
                else:
                    pygame_handler.handle_settings_event(ev)
            else:
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    games_state.paused = False
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_p, pygame.K_ESCAPE):
                    games_state.paused = False

        if for_settings:
            if not boutons.settings_visible:
                games_state.paused = False
            else:
                render_frozen_scene()
                pygame_handler.draw_settings_menu()
                pygame_handler.draw_fps_counter(clock.get_fps())
                pygame_handler.present()
                clock.tick(min(60, pygame_handler.settings["fps"]))
        else:
            clock.tick(15)

    paused_duration = time.time() - pause_start
    for b in list(games_state.time_elapsed.keys()):
        games_state.time_elapsed[b] += paused_duration
    if games_state.time_without_gravity is not None:
        games_state.time_without_gravity += paused_duration
    for ball in boules.Boules.instances:
        ball.spawn_time += paused_duration

    pygame.mixer.unpause()
    if games_state.music_info and not games_state.red_screen_playing:
        pygame.mixer.music.unpause()


while games_state.running:
    target_fps = pygame_handler.settings["fps"]
    dt = 1.0 / target_fps

    # Sous-étapes physiques : 2 à 30 FPS (60 Hz), 2 à 60 FPS (120 Hz), 1 à 120 FPS (120 Hz)
    if target_fps == 30:
        physics_substeps = 2
        physics_dt = 1.0 / 60.0
    elif target_fps == 60:
        physics_substeps = 2
        physics_dt = 1.0 / 120.0
    else:
        physics_substeps = 1
        physics_dt = 1.0 / 120.0

    events = pygame.event.get()

    for event in events:
        if event.type == pygame.QUIT:
            games_state.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame_handler.toggle_fullscreen()
        elif event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
            if time.time() >= pygame_handler.ignore_focus_loss_until:
                freeze_while_paused(for_settings=False)
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_p, pygame.K_ESCAPE):
            if not games_state.game_over:
                if boutons.podium_visible:
                    boutons.podium_visible = False
                else:
                    freeze_while_paused(for_settings=False)

    if not games_state.running:
        break

    if not games_state.game_over:
        for event in events:
            if event.type == pygame.USEREVENT:
                games_state.can_create_planete = True
                pygame.time.set_timer(pygame.USEREVENT, 0)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = settings_manager.get_mouse_pos()

                if games_state.can_delete_a_boule:
                    if boutons.DELETE_CLICK_ZONE.collidepoint(mouse_pos):
                        games_state.can_delete_a_boule = False
                    continue

                if games_state.can_draw_the_gravity_line:
                    continue

                # 1. Boutons du menu et barres de pouvoirs cliquables
                if boutons.RESTART_MENU_RECT.collidepoint(mouse_pos):
                    games_state.antigravity_armed_until = 0.0
                    boutons.close_all_menus()
                    RestartFunction.restart_game(games_state, pygame_handler, physic_space)

                elif boutons.PODIUM_MENU_RECT.collidepoint(mouse_pos):
                    games_state.antigravity_armed_until = 0.0
                    boutons.toggle_podium()

                elif boutons.SETTINGS_MENU_RECT.collidepoint(mouse_pos):
                    games_state.antigravity_armed_until = 0.0
                    boutons.podium_visible = False
                    freeze_while_paused(for_settings=True)

                elif boutons.SOUND_MENU_RECT.collidepoint(mouse_pos):
                    games_state.antigravity_armed_until = 0.0
                    if games_state.music_info:
                        pygame.mixer.music.pause()
                        games_state.music_info = False
                    else:
                        pygame.mixer.music.unpause()
                        games_state.music_info = True

                elif boutons.ANTIGRAVITY_CLICK_ZONE.collidepoint(mouse_pos):
                    if games_state.money_power >= games_state.antigravity_cost:
                        now_click = time.time()
                        if now_click < games_state.antigravity_armed_until:
                            games_state.antigravity_armed_until = 0.0
                            physic_space.add_bar_antigravity()
                        else:
                            games_state.antigravity_armed_until = now_click + 2.5

                elif boutons.DELETE_CLICK_ZONE.collidepoint(mouse_pos):
                    games_state.antigravity_armed_until = 0.0
                    if games_state.money_power >= games_state.delete_cost and len(boules.Boules.instances) > 0:
                        games_state.can_delete_a_boule = True

                elif boutons.QUIT_MENU_RECT.collidepoint(mouse_pos):
                    games_state.running = False

                # 2. Lâcher d'une planète (zone élargie à ±75px autour de la cuve : 345..935)
                elif (
                    not boutons.podium_visible
                    and games_state.can_create_planete
                    and not games_state.red_screen_playing
                    and (BOX_LEFT - DROP_ZONE_MARGIN) <= mouse_pos[0] <= (BOX_RIGHT + DROP_ZONE_MARGIN)
                ):
                    games_state.antigravity_armed_until = 0.0

                    current_type = games_state.selected_ball_type
                    fonctions_creation_boule.create_planete(
                        pygame_handler.window, physic_space.space, mouse_pos[0], current_type
                    )

                    if current_type == 1:
                        pygame_handler.new_boule1.play()
                    elif current_type == 3:
                        pygame_handler.new_boule3.play()
                    else:
                        pygame_handler.new_boule2.play()

                    games_state.selected_ball_type = games_state.next_selected_ball_type
                    games_state.next_selected_ball_type = games_state.pick_random_ball()
                    games_state.next_ball_anim_time = time.time()

                    games_state.can_create_planete = False
                    pygame.time.set_timer(pygame.USEREVENT, DROP_COOLDOWN_MS)

        # Simulation physique
        for _ in range(physics_substeps):
            physic_space.space.step(physics_dt)
            physic_space.enforce_boundaries()

        # Détection des boules dont le BAS dépasse la ligne haute (BOX_TOP_PYMUNK = 570)
        now = time.time()
        danger_balls_info = []

        if not games_state.can_draw_the_gravity_line:
            active_bodies = set()
            for ball in boules.Boules.instances:
                body = ball.center_masque
                active_bodies.add(body)
                age = now - ball.spawn_time
                bottom_y = body.position.y - ball.radius

                if age > 0.5 and bottom_y > BOX_TOP_PYMUNK:
                    if body not in games_state.time_elapsed:
                        games_state.time_elapsed[body] = now
                        ball.in_danger = False
                    else:
                        elapsed = now - games_state.time_elapsed[body]
                        if elapsed > 0.2:
                            danger_elapsed = elapsed - 0.2
                            ball.in_danger = True
                            danger_balls_info.append((ball, danger_elapsed))
                            if danger_elapsed >= 3.0:
                                if not games_state.score_saved and games_state.score > 0:
                                    games_state.highscores.append(games_state.score)
                                    games_state.highscores = sorted(games_state.highscores, reverse=True)[:5]
                                    high_score.save_highscores(games_state.highscores)
                                    games_state.score_saved = True
                                games_state.game_over = True
                                games_state.game_over_panel_visible = True
                else:
                    ball.in_danger = False
                    games_state.time_elapsed.pop(body, None)

            for body in list(games_state.time_elapsed.keys()):
                if body not in active_bodies:
                    del games_state.time_elapsed[body]
        else:
            for ball in boules.Boules.instances:
                ball.in_danger = False

        # Gestion sonore de l'alerte
        if danger_balls_info:
            if not games_state.red_screen_playing:
                pygame.mixer.music.pause()
                pygame_handler.red_screen.play()
                games_state.red_screen_playing = True
        else:
            if games_state.red_screen_playing:
                pygame_handler.red_screen.stop()
                games_state.red_screen_playing = False
                if games_state.music_info:
                    pygame.mixer.music.unpause()

        # 1. Fond d'écran + Intérieur spatial de la cuve
        pygame_handler.window.blit(pygame_handler.background_image, (0, 0))
        pygame_handler.draw_chamber_backdrop(update=True, dt=dt)

        # 2. Dessin des boules
        for ball in boules.Boules.instances:
            ball.draw(pygame_handler.window, dt=dt)

        # 3. Boule de prévisualisation + ligne de visée
        if games_state.selected_ball_type is not None and not games_state.red_screen_playing:
            mouse_x = settings_manager.get_mouse_pos()[0]
            fonctions_creation_boule.create_preview_ball(
                pygame_handler.window, physic_space.space, mouse_x,
                games_state.selected_ball_type, games_state.next_Bouboule, dt=dt
            )

        # 4. Prochaine planète animée dans la soucoupe
        if games_state.next_selected_ball_type is not None:
            fonctions_creation_boule.next_ball(
                pygame_handler.window, physic_space.space,
                games_state.next_selected_ball_type, games_state.next_ball_anim_time
            )

        # 5. Pouvoirs actifs
        if games_state.can_draw_the_gravity_line:
            physic_space.anti_gravity_function()

        if games_state.can_delete_a_boule:
            physic_space.delte_ball_function(events)

        # 6. Cadre plasma, barre circulaire rouge, VFX et barres de pouvoirs
        pygame_handler.affichage_image()
        pygame_handler.draw_danger_zone_and_balls(danger_balls_info)
        pygame_handler.update_and_draw_vfx(update=True, dt=dt)
        pygame_handler.draw_power_bars(dt=dt)

        boutons.draw_restart_button_menu(pygame_handler.window, pygame_handler.restart_image)
        boutons.draw_quit_button_menu(pygame_handler.window, pygame_handler.quit_image)
        boutons.draw_podium_button_menu(pygame_handler.window, pygame_handler.podium_image)
        boutons.draw_sound_button_menu(pygame_handler.window, pygame_handler.sound_image, games_state.music_info)
        boutons.draw_settings_button_menu(pygame_handler.window)

        if boutons.podium_visible:
            pygame_handler.highscores_visibles()

    else:
        render_frozen_scene()

        if games_state.game_over_panel_visible:
            pygame_handler.game_over_screen()
            restart_rect = boutons.draw_restart_button(pygame_handler.window)
            close_rect = boutons.draw_close_gameover_button(pygame_handler.window)

            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    games_state.game_over_panel_visible = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mouse_pos = settings_manager.get_mouse_pos()
                    if restart_rect.collidepoint(mouse_pos):
                        boutons.close_all_menus()
                        RestartFunction.restart_game(games_state, pygame_handler, physic_space)
                    elif close_rect.collidepoint(mouse_pos):
                        games_state.game_over_panel_visible = False
        else:
            # Mode inspection du plateau : boutons Game Over / Rejouer en bas à droite
            reopen_rect, quick_restart_rect = boutons.draw_gameover_inspect_bar(pygame_handler.window)

            if boutons.podium_visible:
                pygame_handler.highscores_visibles()

            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if boutons.podium_visible:
                        boutons.podium_visible = False
                    else:
                        games_state.game_over_panel_visible = True
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mouse_pos = settings_manager.get_mouse_pos()
                    if reopen_rect.collidepoint(mouse_pos):
                        boutons.podium_visible = False
                        games_state.game_over_panel_visible = True
                    elif quick_restart_rect.collidepoint(mouse_pos) or boutons.RESTART_MENU_RECT.collidepoint(mouse_pos):
                        boutons.close_all_menus()
                        RestartFunction.restart_game(games_state, pygame_handler, physic_space)
                    elif boutons.QUIT_MENU_RECT.collidepoint(mouse_pos):
                        games_state.running = False
                    elif boutons.PODIUM_MENU_RECT.collidepoint(mouse_pos):
                        boutons.toggle_podium()
                    elif boutons.SOUND_MENU_RECT.collidepoint(mouse_pos):
                        if games_state.music_info:
                            pygame.mixer.music.pause()
                            games_state.music_info = False
                        else:
                            pygame.mixer.music.unpause()
                            games_state.music_info = True

    pygame_handler.draw_fps_counter(clock.get_fps())
    clock.tick(target_fps)
    pygame_handler.present()

pygame.quit()