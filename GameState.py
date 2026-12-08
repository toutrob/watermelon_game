import random
import time
import high_score

# Constantes globales de mise en page 16:9 (prêt pour le futur mode Fullscreen)
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_SIZE = (WINDOW_WIDTH, WINDOW_HEIGHT)

# Dimensions de la cuve (440 x 520 px, centrée horizontalement sur 640)
BOX_WIDTH = 440
BOX_HEIGHT = 520
BOX_CENTER_X = WINDOW_WIDTH // 2          # 640
BOX_LEFT = BOX_CENTER_X - BOX_WIDTH // 2  # 420
BOX_RIGHT = BOX_CENTER_X + BOX_WIDTH // 2 # 860
BOX_TOP_SCREEN = 150
BOX_BOTTOM_SCREEN = BOX_TOP_SCREEN + BOX_HEIGHT  # 670

# Coordonnées Pymunk correspondantes (y_pymunk = WINDOW_HEIGHT - y_screen)
BOX_TOP_PYMUNK = WINDOW_HEIGHT - BOX_TOP_SCREEN       # 570
BOX_BOTTOM_PYMUNK = WINDOW_HEIGHT - BOX_BOTTOM_SCREEN # 50

# Position de la soucoupe volante (alignée sur l'arrière-plan 1280x720 et la colonne droite)
UFO_X = 1106
UFO_NEXT_TEXT_Y = 125
UFO_NEXT_BALL_Y = 192


class GameState:
    BASE_ANTIGRAVITY_COST = 500
    BASE_DELETE_COST = 900

    def __init__(self):
        self.score = 0
        self.texte = f"Score : {self.score}"

        self.money_power = 0
        self.display_money_power = 0.0
        self.antigravity_cost = self.BASE_ANTIGRAVITY_COST
        self.delete_cost = self.BASE_DELETE_COST
        self.antigravity_armed_until = 0.0

        self.highscores = high_score.load_highscores()
        self.game_over = False
        self.game_over_sound_played = False
        self.paused = False

        self.can_draw_the_gravity_line = False
        self.can_delete_a_boule = False
        self.red_screen_playing = False
        self.red_overlay_alpha = 0.0

        self.selected_ball_type = self.pick_random_ball()
        self.next_selected_ball_type = self.pick_random_ball()
        self.next_ball_anim_time = time.time()
        self.next_Bouboule = True

        self.time_without_gravity = None
        self.running = True
        self.can_create_planete = True
        self.music_info = True
        self.time_elapsed = {}

    def pick_random_ball(self):
        if self.score >= 250:
            return random.choices([1, 2, 3, 4, 5], weights=[32, 28, 20, 13, 7], k=1)[0]
        elif self.score >= 80:
            return random.choices([1, 2, 3, 4], weights=[38, 30, 20, 12], k=1)[0]
        return random.choices([1, 2, 3], weights=[45, 35, 20], k=1)[0]