"""Entry point and screen controller for TSIS 3 Racer."""

from pathlib import Path
import sys

import pygame

from persistence import add_score, load_leaderboard, load_settings, save_settings
from racer import ASSET_DIR, RacerGame, SCREEN_HEIGHT, SCREEN_WIDTH, TOTAL_DISTANCE
from ui import Button, TextInput, draw_panel, draw_text


FPS = 60
WHITE = (245, 245, 245)
BLACK = (18, 20, 25)
YELLOW = (250, 210, 55)
GREEN = (65, 210, 120)
RED = (235, 75, 75)
CYAN = (80, 220, 235)


class RacerApp:
    def __init__(self):
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("TSIS 3 Racer")
        self.clock = pygame.time.Clock()
        self.running = True

        self.title_font = pygame.font.Font(None, 56)
        self.heading_font = pygame.font.Font(None, 38)
        self.button_font = pygame.font.Font(None, 30)
        self.text_font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)

        self.background = self._load_background()
        self.settings = load_settings()
        self.state = "menu"
        self.username = "Player"
        self.name_input = TextInput((70, 270, 260, 50))
        self.game = None
        self.last_result = None

        self.menu_buttons = {
            "play": Button(95, 245, 210, 48, "Play"),
            "leaderboard": Button(95, 305, 210, 48, "Leaderboard"),
            "settings": Button(95, 365, 210, 48, "Settings"),
            "quit": Button(95, 425, 210, 48, "Quit"),
        }
        self.back_button = Button(120, 525, 160, 45, "Back")
        self.start_button = Button(120, 350, 160, 48, "Start Race")
        self.retry_button = Button(55, 465, 135, 48, "Retry")
        self.home_button = Button(210, 465, 135, 48, "Main Menu")
        self.sound_button = Button(185, 230, 145, 44, "")
        self.color_button = Button(185, 300, 145, 44, "")
        self.difficulty_button = Button(185, 370, 145, 44, "")

    def _load_background(self):
        try:
            image = pygame.image.load(str(ASSET_DIR / "AnimatedStreet.png")).convert()
            return pygame.transform.smoothscale(image, (SCREEN_WIDTH, SCREEN_HEIGHT))
        except (pygame.error, FileNotFoundError):
            image = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            image.fill((40, 145, 75))
            pygame.draw.rect(image, (75, 78, 85), (50, 0, 300, 600))
            return image

    def _draw_background(self):
        self.screen.blit(self.background, (0, 0))
        shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        shade.fill((5, 8, 12, 145))
        self.screen.blit(shade, (0, 0))

    def _start_game(self):
        self.game = RacerGame(self.settings)
        self.state = "game"

    def _finish_game(self):
        self.last_result = {
            "reason": self.game.end_reason,
            "score": self.game.score,
            "distance": int(self.game.distance),
            "coins": self.game.coin_points,
        }
        add_score(self.username, self.game.score, self.game.distance)
        self.state = "game_over"

    def _cycle(self, current, choices):
        index = choices.index(current)
        return choices[(index + 1) % len(choices)]

    def _handle_menu(self, event):
        if self.menu_buttons["play"].is_clicked(event):
            self.name_input.text = "" if self.username == "Player" else self.username
            self.state = "username"
        elif self.menu_buttons["leaderboard"].is_clicked(event):
            self.state = "leaderboard"
        elif self.menu_buttons["settings"].is_clicked(event):
            self.state = "settings"
        elif self.menu_buttons["quit"].is_clicked(event):
            self.running = False

    def _handle_username(self, event):
        submitted = self.name_input.handle_event(event)
        if submitted:
            self.username = submitted
            self._start_game()
        elif self.start_button.is_clicked(event):
            self.username = self.name_input.text.strip() or "Player"
            self._start_game()
        elif self.back_button.is_clicked(event):
            self.state = "menu"

    def _handle_settings(self, event):
        changed = False
        if self.sound_button.is_clicked(event):
            self.settings["sound"] = not self.settings["sound"]
            changed = True
        elif self.color_button.is_clicked(event):
            self.settings["car_color"] = self._cycle(
                self.settings["car_color"], ["Red", "Blue", "Green", "Yellow"]
            )
            changed = True
        elif self.difficulty_button.is_clicked(event):
            self.settings["difficulty"] = self._cycle(
                self.settings["difficulty"], ["Easy", "Normal", "Hard"]
            )
            changed = True
        elif self.back_button.is_clicked(event):
            self.state = "menu"

        if changed:
            save_settings(self.settings)

    def _handle_game_over(self, event):
        if self.retry_button.is_clicked(event):
            self._start_game()
        elif self.home_button.is_clicked(event):
            self.state = "menu"

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.state == "game":
                self.state = "menu"
            elif self.state != "menu":
                self.state = "menu"
            return

        if self.state == "menu":
            self._handle_menu(event)
        elif self.state == "username":
            self._handle_username(event)
        elif self.state == "settings":
            self._handle_settings(event)
        elif self.state == "leaderboard":
            if self.back_button.is_clicked(event):
                self.state = "menu"
        elif self.state == "game_over":
            self._handle_game_over(event)
        elif self.state == "game" and self.game:
            self.game.handle_event(event)

    def update(self, dt):
        if self.state == "game" and self.game:
            self.game.update(dt)
            if self.game.finished:
                self._finish_game()

    def _draw_menu(self):
        self._draw_background()
        draw_panel(self.screen, pygame.Rect(45, 75, 310, 450))
        draw_text(self.screen, "RACER", self.title_font, WHITE, center=(200, 130))
        draw_text(self.screen, "TSIS 3", self.heading_font, CYAN, center=(200, 175))
        draw_text(
            self.screen,
            "Advanced Driving & Power-Ups",
            self.small_font,
            WHITE,
            center=(200, 207),
        )
        for button in self.menu_buttons.values():
            button.draw(self.screen, self.button_font)

    def _draw_username(self):
        self._draw_background()
        draw_panel(self.screen, pygame.Rect(40, 120, 320, 350))
        draw_text(self.screen, "Driver Name", self.heading_font, WHITE, center=(200, 175))
        draw_text(
            self.screen,
            "This name will be saved in the Top 10.",
            self.small_font,
            WHITE,
            center=(200, 220),
        )
        self.name_input.draw(self.screen, self.text_font)
        self.start_button.draw(self.screen, self.button_font)
        self.back_button.draw(self.screen, self.button_font)

    def _draw_settings(self):
        self._draw_background()
        draw_panel(self.screen, pygame.Rect(40, 95, 320, 400))
        draw_text(self.screen, "Settings", self.heading_font, WHITE, center=(200, 145))

        draw_text(self.screen, "Sound", self.text_font, WHITE, topleft=(75, 240))
        draw_text(self.screen, "Car color", self.text_font, WHITE, topleft=(75, 310))
        draw_text(self.screen, "Difficulty", self.text_font, WHITE, topleft=(75, 380))

        self.sound_button.text = "On" if self.settings["sound"] else "Off"
        self.color_button.text = self.settings["car_color"]
        self.difficulty_button.text = self.settings["difficulty"]
        self.sound_button.draw(self.screen, self.button_font)
        self.color_button.draw(self.screen, self.button_font)
        self.difficulty_button.draw(self.screen, self.button_font)
        self.back_button.draw(self.screen, self.button_font)

    def _draw_leaderboard(self):
        self._draw_background()
        draw_panel(self.screen, pygame.Rect(25, 50, 350, 500))
        draw_text(self.screen, "Top 10", self.heading_font, YELLOW, center=(200, 88))

        headers = ("#", "Name", "Score", "Distance")
        positions = (45, 80, 220, 300)
        for header, x in zip(headers, positions):
            draw_text(self.screen, header, self.small_font, CYAN, topleft=(x, 125))
        pygame.draw.line(self.screen, (120, 130, 145), (40, 150), (360, 150), 1)

        rows = load_leaderboard()
        if not rows:
            draw_text(self.screen, "No scores yet", self.text_font, WHITE, center=(200, 275))
        for index, row in enumerate(rows, start=1):
            y = 158 + (index - 1) * 34
            draw_text(self.screen, index, self.small_font, WHITE, topleft=(48, y))
            draw_text(self.screen, row["name"], self.small_font, WHITE, topleft=(80, y))
            draw_text(self.screen, row["score"], self.small_font, WHITE, topleft=(220, y))
            draw_text(self.screen, f'{row["distance"]}m', self.small_font, WHITE, topleft=(300, y))
        self.back_button.draw(self.screen, self.button_font)

    def _draw_game_over(self):
        self._draw_background()
        draw_panel(self.screen, pygame.Rect(45, 90, 310, 440))
        completed = self.last_result["distance"] >= TOTAL_DISTANCE
        title = "Race Complete!" if completed else "Game Over"
        title_color = GREEN if completed else RED
        draw_text(self.screen, title, self.heading_font, title_color, center=(200, 145))
        draw_text(self.screen, self.last_result["reason"], self.text_font, WHITE, center=(200, 190))

        results = (
            ("Driver", self.username),
            ("Score", self.last_result["score"]),
            ("Distance", f'{self.last_result["distance"]} / {TOTAL_DISTANCE} m'),
            ("Coins", self.last_result["coins"]),
        )
        for index, (label, value) in enumerate(results):
            y = 245 + index * 48
            draw_text(self.screen, label, self.text_font, CYAN, topleft=(85, y))
            value_image = self.text_font.render(str(value), True, WHITE)
            self.screen.blit(value_image, value_image.get_rect(topright=(315, y)))

        self.retry_button.draw(self.screen, self.button_font)
        self.home_button.draw(self.screen, self.button_font)

    def draw(self):
        if self.state == "menu":
            self._draw_menu()
        elif self.state == "username":
            self._draw_username()
        elif self.state == "settings":
            self._draw_settings()
        elif self.state == "leaderboard":
            self._draw_leaderboard()
        elif self.state == "game_over":
            self._draw_game_over()
        elif self.state == "game" and self.game:
            self.game.draw(self.screen)
            controls = self.small_font.render("Move: arrows or A / D   Esc: menu", True, WHITE)
            self.screen.blit(controls, controls.get_rect(midbottom=(200, 595)))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
        pygame.quit()
        return 0


if __name__ == "__main__":
    sys.exit(RacerApp().run())
