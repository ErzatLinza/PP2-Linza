"""Pygame screens and advanced Snake gameplay for TSIS 4."""

from array import array
import copy
import math
import random

import pygame

from config import (
    FOOD_LIFETIME_MS,
    FOODS_PER_LEVEL,
    FPS,
    GRID_SIZE,
    HEIGHT,
    PLAY_BOTTOM,
    PLAY_LEFT,
    PLAY_RIGHT,
    PLAY_TOP,
    POISON_LIFETIME_MS,
    POWERUP_EFFECT_MS,
    POWERUP_LIFETIME_MS,
    START_SPEED,
    WIDTH,
    load_settings,
    save_settings,
)


# Colors used by menus and gameplay
BACKGROUND = (15, 19, 28)
PANEL = (27, 34, 48)
PANEL_LIGHT = (42, 52, 70)
WHITE = (238, 242, 247)
MUTED = (160, 171, 190)
ACCENT = (68, 156, 255)
GREEN = (66, 196, 114)
RED = (230, 73, 89)
ORANGE = (244, 160, 61)
WALL = (93, 103, 120)
GRID_COLOR = (35, 43, 57)

COLOR_CHOICES = [
    (0, 120, 255),
    (35, 200, 110),
    (246, 190, 52),
    (190, 85, 255),
    (245, 90, 145),
    (235, 235, 235),
]

POWERUP_INFO = {
    "boost": {"color": (255, 190, 50), "letter": "B", "name": "Speed boost"},
    "slow": {"color": (90, 205, 255), "letter": "S", "name": "Slow motion"},
    "shield": {"color": (100, 230, 150), "letter": "H", "name": "Shield"},
}


class TonePlayer:
    """Generate tiny sound effects with Pygame; no external asset is needed."""

    def __init__(self):
        self.cache = {}
        self.ready = pygame.mixer.get_init() is not None

    def play(self, frequency, duration_ms=90, volume=0.18):
        if not self.ready:
            return

        key = (frequency, duration_ms, volume)
        try:
            if key not in self.cache:
                sample_rate = 44_100
                length = int(sample_rate * duration_ms / 1000)
                amplitude = int(32_767 * volume)
                samples = array(
                    "h",
                    (
                        int(amplitude * math.sin(2 * math.pi * frequency * i / sample_rate))
                        for i in range(length)
                    ),
                )
                self.cache[key] = pygame.mixer.Sound(buffer=samples.tobytes())
            self.cache[key].play()
        except pygame.error:
            self.ready = False


class Button:
    """Small reusable Pygame button."""

    def __init__(self, x, y, width, height, text):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text

    def contains(self, position):
        return self.rect.collidepoint(position)

    def draw(self, surface, font, mouse_position, enabled=True):
        hovered = enabled and self.rect.collidepoint(mouse_position)
        color = ACCENT if hovered else PANEL_LIGHT
        if not enabled:
            color = (55, 61, 72)

        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, (90, 110, 140), self.rect, 2, border_radius=10)
        label_color = WHITE if enabled else MUTED
        label = font.render(self.text, True, label_color)
        surface.blit(label, label.get_rect(center=self.rect.center))


class SnakeGame:
    """One playable session. It contains no menu or database code."""

    def __init__(self, settings):
        self.settings = settings
        self.snake = []
        self.direction = (0, -GRID_SIZE)
        self.next_direction = self.direction
        self.food = None
        self.poison = None
        self.powerup = None
        self.obstacles = set()
        self.score = 0
        self.level = 1
        self.foods_eaten = 0
        self.personal_best = 0
        self.username = ""
        self.speed_effect = None
        self.effect_ends_at = 0
        self.shield_active = False
        self.next_poison_spawn = 0
        self.next_powerup_spawn = 0
        self.last_move_at = 0
        self.end_reason = ""
        self.event_message = ""
        self.event_message_until = 0

    def reset(self, username, personal_best):
        now = pygame.time.get_ticks()
        center_x = (WIDTH // 2 // GRID_SIZE) * GRID_SIZE
        center_y = (HEIGHT // 2 // GRID_SIZE) * GRID_SIZE

        self.snake = [
            (center_x, center_y),
            (center_x, center_y + GRID_SIZE),
            (center_x, center_y + GRID_SIZE * 2),
        ]
        self.direction = (0, -GRID_SIZE)
        self.next_direction = self.direction
        self.food = None
        self.poison = None
        self.powerup = None
        self.obstacles = set()
        self.score = 0
        self.level = 1
        self.foods_eaten = 0
        self.personal_best = personal_best
        self.username = username
        self.speed_effect = None
        self.effect_ends_at = 0
        self.shield_active = False
        self.next_poison_spawn = now
        self.next_powerup_spawn = now + random.randint(4_000, 6_000)
        self.last_move_at = now
        self.end_reason = ""
        self.event_message = ""
        self.event_message_until = 0

        self._spawn_food(now)
        self._spawn_poison(now)

    def change_direction(self, direction):
        """Queue a direction unless it would reverse into the snake's neck."""
        opposite = (-self.direction[0], -self.direction[1])
        if direction != opposite:
            self.next_direction = direction

    def current_speed(self):
        base_speed = START_SPEED + (self.level - 1) * 2
        if self.speed_effect == "boost":
            return base_speed + 5
        if self.speed_effect == "slow":
            return max(3, base_speed - 3)
        return base_speed

    def update(self, now):
        """Update timers and perform a grid movement when its interval arrives."""
        if self.speed_effect and now >= self.effect_ends_at:
            self.speed_effect = None

        if self.food and now - self.food["spawned_at"] >= FOOD_LIFETIME_MS:
            self._spawn_food(now)

        if self.poison and now - self.poison["spawned_at"] >= POISON_LIFETIME_MS:
            self.poison = None
            self.next_poison_spawn = now + random.randint(3_000, 6_000)
        elif self.poison is None and now >= self.next_poison_spawn:
            self._spawn_poison(now)

        if self.powerup and now - self.powerup["spawned_at"] >= POWERUP_LIFETIME_MS:
            self.powerup = None
            self.next_powerup_spawn = now + random.randint(4_000, 7_000)
        elif self.powerup is None and now >= self.next_powerup_spawn:
            self._spawn_powerup(now)

        movement_interval = 1000 / self.current_speed()
        if now - self.last_move_at >= movement_interval:
            self.last_move_at = now
            return self._move(now)
        return True

    def _move(self, now):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        collision = self._collision_type(new_head)
        if collision in ("wall", "self") and self.shield_active:
            # The shield is consumed and the unsafe move is cancelled.
            self.shield_active = False
            safe_direction = self._find_safe_direction()
            if safe_direction is None:
                self.end_reason = "No safe path remained"
                return False
            self.direction = safe_direction
            self.next_direction = safe_direction
            self._show_event("Shield saved you!", now)
            return True

        if collision:
            names = {"wall": "Wall collision", "self": "Self collision", "obstacle": "Obstacle collision"}
            self.end_reason = names[collision]
            return False

        self.snake.insert(0, new_head)
        ate_food = self.food is not None and new_head == self.food["position"]

        if ate_food:
            weight = self.food["weight"]
            self.score += weight
            self.foods_eaten += 1
            self.food = None
            self._show_event(f"+{weight} points", now)

            new_level = self.foods_eaten // FOODS_PER_LEVEL + 1
            if new_level != self.level:
                self.level = new_level
                self._generate_obstacles()
                self._show_event(f"Level {self.level}!", now)

            self._spawn_food(now)
        else:
            self.snake.pop()

        if self.poison and new_head == self.poison["position"]:
            self.poison = None
            self.next_poison_spawn = now + random.randint(4_000, 7_000)
            for _ in range(2):
                if self.snake:
                    self.snake.pop()
            self._show_event("Poison: -2 segments", now)
            if len(self.snake) <= 1:
                self.end_reason = "The poison made the snake too short"
                return False

        if self.powerup and new_head == self.powerup["position"]:
            kind = self.powerup["kind"]
            self.powerup = None
            self.next_powerup_spawn = now + random.randint(5_000, 8_000)
            if kind == "shield":
                self.shield_active = True
            else:
                self.speed_effect = kind
                self.effect_ends_at = now + POWERUP_EFFECT_MS
            self._show_event(POWERUP_INFO[kind]["name"], now)

        return True

    def _collision_type(self, position):
        x, y = position
        if x < PLAY_LEFT or x >= PLAY_RIGHT or y < PLAY_TOP or y >= PLAY_BOTTOM:
            return "wall"
        if position in self.obstacles:
            return "obstacle"
        # Moving into the current tail is safe because the tail moves away.
        if position in self.snake[:-1]:
            return "self"
        return None

    def _find_safe_direction(self):
        opposite = (-self.direction[0], -self.direction[1])
        directions = [(GRID_SIZE, 0), (-GRID_SIZE, 0), (0, GRID_SIZE), (0, -GRID_SIZE)]
        random.shuffle(directions)
        for direction in directions:
            if direction == opposite:
                continue
            candidate = (
                self.snake[0][0] + direction[0],
                self.snake[0][1] + direction[1],
            )
            if self._collision_type(candidate) is None:
                return direction
        return None

    def _blocked_positions(self):
        blocked = set(self.snake) | self.obstacles
        for item in (self.food, self.poison, self.powerup):
            if item:
                blocked.add(item["position"])
        return blocked

    def _random_free_cell(self):
        blocked = self._blocked_positions()
        free_cells = [
            (x, y)
            for x in range(PLAY_LEFT, PLAY_RIGHT, GRID_SIZE)
            for y in range(PLAY_TOP, PLAY_BOTTOM, GRID_SIZE)
            if (x, y) not in blocked
        ]
        return random.choice(free_cells) if free_cells else None

    def _spawn_food(self, now):
        position = self._random_free_cell()
        if position is None:
            return
        weight = random.choices([1, 2, 3], weights=[70, 25, 5], k=1)[0]
        colors = {1: (245, 82, 82), 2: (255, 165, 50), 3: (218, 75, 255)}
        self.food = {
            "position": position,
            "weight": weight,
            "color": colors[weight],
            "spawned_at": now,
        }

    def _spawn_poison(self, now):
        position = self._random_free_cell()
        if position:
            self.poison = {"position": position, "spawned_at": now}

    def _spawn_powerup(self, now):
        position = self._random_free_cell()
        if position:
            self.powerup = {
                "position": position,
                "kind": random.choice(list(POWERUP_INFO)),
                "spawned_at": now,
            }

    def _generate_obstacles(self):
        """Regenerate safe blocks on every level from level 3 onward."""
        self.obstacles.clear()
        if self.level < 3:
            return

        head_x, head_y = self.snake[0]
        protected = set(self.snake)
        for item in (self.food, self.poison, self.powerup):
            if item:
                protected.add(item["position"])

        # Protect a 3x3 area around the head so blocks cannot surround it.
        for dx in (-GRID_SIZE, 0, GRID_SIZE):
            for dy in (-GRID_SIZE, 0, GRID_SIZE):
                protected.add((head_x + dx, head_y + dy))

        candidates = [
            (x, y)
            for x in range(PLAY_LEFT, PLAY_RIGHT, GRID_SIZE)
            for y in range(PLAY_TOP, PLAY_BOTTOM, GRID_SIZE)
            if (x, y) not in protected
        ]
        random.shuffle(candidates)
        target_count = min(4 + (self.level - 3) * 2, 18)

        for candidate in candidates:
            if len(self.obstacles) >= target_count:
                break
            self.obstacles.add(candidate)
            if self._safe_neighbor_count() < 2 or self._reachable_ratio() < 0.70:
                self.obstacles.remove(candidate)

    def _safe_neighbor_count(self):
        head_x, head_y = self.snake[0]
        count = 0
        for dx, dy in ((GRID_SIZE, 0), (-GRID_SIZE, 0), (0, GRID_SIZE), (0, -GRID_SIZE)):
            position = (head_x + dx, head_y + dy)
            x, y = position
            if (
                PLAY_LEFT <= x < PLAY_RIGHT
                and PLAY_TOP <= y < PLAY_BOTTOM
                and position not in self.obstacles
                and position not in self.snake[1:]
            ):
                count += 1
        return count

    def _reachable_ratio(self):
        """Breadth-first search rejects obstacle layouts that trap the head."""
        start = self.snake[0]
        queue = [start]
        visited = {start}
        directions = ((GRID_SIZE, 0), (-GRID_SIZE, 0), (0, GRID_SIZE), (0, -GRID_SIZE))

        while queue:
            x, y = queue.pop(0)
            for dx, dy in directions:
                neighbor = (x + dx, y + dy)
                nx, ny = neighbor
                if (
                    PLAY_LEFT <= nx < PLAY_RIGHT
                    and PLAY_TOP <= ny < PLAY_BOTTOM
                    and neighbor not in self.obstacles
                    and neighbor not in visited
                ):
                    visited.add(neighbor)
                    queue.append(neighbor)

        total_cells = (
            ((PLAY_RIGHT - PLAY_LEFT) // GRID_SIZE)
            * ((PLAY_BOTTOM - PLAY_TOP) // GRID_SIZE)
            - len(self.obstacles)
        )
        return len(visited) / max(1, total_cells)

    def _show_event(self, message, now):
        self.event_message = message
        self.event_message_until = now + 1_400


class SnakeApplication:
    """Own the window, screens, database calls, settings, and current session."""

    def __init__(self, database):
        self.database = database
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("TSIS 4 - Snake Game")
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.Font(None, 24)
        self.font = pygame.font.Font(None, 30)
        self.font_large = pygame.font.Font(None, 58)
        self.font_title = pygame.font.Font(None, 76)
        self.settings = load_settings()
        self.pending_settings = copy.deepcopy(self.settings)
        self.game = SnakeGame(self.settings)
        self.tones = TonePlayer()
        self.running = True
        self.state = "menu"
        self.username = ""
        self.username_active = True
        self.menu_message = ""
        self.save_message = ""
        self.leaderboard_rows = []

        center_x = WIDTH // 2 - 150
        self.menu_buttons = {
            "play": Button(center_x, 280, 300, 48, "Play"),
            "leaderboard": Button(center_x, 340, 300, 48, "Leaderboard"),
            "settings": Button(center_x, 400, 300, 48, "Settings"),
            "quit": Button(center_x, 460, 300, 48, "Quit"),
        }
        self.game_over_buttons = {
            "retry": Button(center_x, 405, 300, 50, "Retry"),
            "menu": Button(center_x, 470, 300, 50, "Main Menu"),
        }
        self.back_button = Button(30, 530, 170, 45, "Back")
        self.save_settings_button = Button(center_x, 500, 300, 50, "Save & Back")

    def run(self):
        while self.running:
            now = pygame.time.get_ticks()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self._handle_event(event)

            if self.state == "playing" and not self.game.update(now):
                self._finish_game()

            self._draw(now)
            pygame.display.flip()
            self.clock.tick(FPS)

    def _handle_event(self, event):
        if self.state == "menu":
            self._handle_menu_event(event)
        elif self.state == "playing":
            self._handle_game_event(event)
        elif self.state == "game_over":
            self._handle_game_over_event(event)
        elif self.state == "leaderboard":
            self._handle_leaderboard_event(event)
        elif self.state == "settings":
            self._handle_settings_event(event)

    def _handle_menu_event(self, event):
        input_rect = pygame.Rect(WIDTH // 2 - 210, 185, 420, 50)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.username_active = input_rect.collidepoint(event.pos)
            for action, button in self.menu_buttons.items():
                if button.contains(event.pos):
                    if action == "play":
                        self._start_game()
                    elif action == "leaderboard":
                        self._open_leaderboard()
                    elif action == "settings":
                        self.pending_settings = copy.deepcopy(self.settings)
                        self.state = "settings"
                    elif action == "quit":
                        self.running = False

        if event.type == pygame.KEYDOWN and self.username_active:
            if event.key == pygame.K_BACKSPACE:
                self.username = self.username[:-1]
            elif event.key == pygame.K_RETURN:
                self._start_game()
            elif event.unicode.isprintable() and len(self.username) < 50:
                self.username += event.unicode

    def _handle_game_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        directions = {
            pygame.K_RIGHT: (GRID_SIZE, 0),
            pygame.K_d: (GRID_SIZE, 0),
            pygame.K_LEFT: (-GRID_SIZE, 0),
            pygame.K_a: (-GRID_SIZE, 0),
            pygame.K_UP: (0, -GRID_SIZE),
            pygame.K_w: (0, -GRID_SIZE),
            pygame.K_DOWN: (0, GRID_SIZE),
            pygame.K_s: (0, GRID_SIZE),
        }
        if event.key in directions:
            self.game.change_direction(directions[event.key])
        elif event.key == pygame.K_ESCAPE:
            self.state = "menu"

    def _handle_game_over_event(self, event):

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_r, pygame.K_RETURN):
                self._start_game()
            elif event.key == pygame.K_ESCAPE:
                self.state = "menu"

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.game_over_buttons["retry"].contains(event.pos):
                self._start_game()
            elif self.game_over_buttons["menu"].contains(event.pos):
                self.state = "menu"

    def _handle_leaderboard_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = "menu"

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.contains(event.pos):
                self.state = "menu"

    def _handle_settings_event(self, event):
        grid_rect = pygame.Rect(330, 155, 240, 48)
        sound_rect = pygame.Rect(330, 220, 240, 48)

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = "menu"
            return
        
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        if grid_rect.collidepoint(event.pos):
            self.pending_settings["grid_overlay"] = not self.pending_settings["grid_overlay"]
        elif sound_rect.collidepoint(event.pos):
            self.pending_settings["sound"] = not self.pending_settings["sound"]

        for index, color in enumerate(COLOR_CHOICES):
            swatch = pygame.Rect(245 + index * 72, 330, 52, 52)
            if swatch.collidepoint(event.pos):
                self.pending_settings["snake_color"] = list(color)

        if self.save_settings_button.contains(event.pos):
            self.settings = copy.deepcopy(self.pending_settings)
            save_settings(self.settings)
            self.game.settings = self.settings
            self.state = "menu"
            self.menu_message = "Settings saved"
            self._play_tone(650)

    def _start_game(self):
        clean_username = self.username.strip()
        if not clean_username:
            self.menu_message = "Enter a username before playing."
            self.username_active = True
            self._play_tone(180)
            return

        self.username = clean_username
        best = self.database.get_personal_best(clean_username)
        self.game.reset(clean_username, best)
        self.state = "playing"
        self.menu_message = ""
        self._play_tone(520)

    def _finish_game(self):
        
        self.game.personal_best = max(self.game.personal_best, self.game.score)
        saved = self.database.save_result(
            self.game.username,
            self.game.score,
            self.game.level,
        )

        self.save_message = "Result saved to PostgreSQL" if saved else "Result not saved: " + self.database.last_error
        self.state = "game_over"
        self._play_tone(150, 220)

    def _open_leaderboard(self):
        self.leaderboard_rows = self.database.get_top_scores(10)
        self.state = "leaderboard"

    def _play_tone(self, frequency, duration=90):
        if self.settings["sound"]:
            self.tones.play(frequency, duration)

    def _draw(self, now):
        self.screen.fill(BACKGROUND)
        if self.state == "menu":
            self._draw_menu()
        elif self.state == "playing":
            self._draw_game(now)
        elif self.state == "game_over":
            self._draw_game_over()
        elif self.state == "leaderboard":
            self._draw_leaderboard()
        elif self.state == "settings":
            self._draw_settings()

    def _draw_centered(self, text, font, color, y):
        rendered = font.render(text, True, color)
        self.screen.blit(rendered, rendered.get_rect(center=(WIDTH // 2, y)))

    def _draw_menu(self):
        mouse = pygame.mouse.get_pos()
        self._draw_centered("SNAKE", self.font_title, WHITE, 80)
        self._draw_centered("TSIS 4: Database & Advanced Gameplay", self.font, MUTED, 125)

        label = self.font_small.render("Username", True, MUTED)
        self.screen.blit(label, (WIDTH // 2 - 210, 160))
        input_rect = pygame.Rect(WIDTH // 2 - 210, 185, 420, 50)
        pygame.draw.rect(self.screen, PANEL, input_rect, border_radius=8)
        border = ACCENT if self.username_active else PANEL_LIGHT
        pygame.draw.rect(self.screen, border, input_rect, 2, border_radius=8)
        shown_name = self.username if self.username else "Type your name here..."
        name_color = WHITE if self.username else MUTED
        name_surface = self.font.render(shown_name, True, name_color)
        self.screen.blit(name_surface, (input_rect.x + 14, input_rect.y + 13))

        if self.menu_message:
            self._draw_centered(self.menu_message, self.font_small, ORANGE, 255)
        elif not self.database.available:
            self._draw_centered("Database offline - gameplay is still available", self.font_small, ORANGE, 255)

        for button in self.menu_buttons.values():
            button.draw(self.screen, self.font, mouse)

    def _draw_game(self, now):
        game = self.game

        # Play area and optional grid overlay
        pygame.draw.rect(
            self.screen,
            (12, 16, 22),
            (PLAY_LEFT, PLAY_TOP, PLAY_RIGHT - PLAY_LEFT, PLAY_BOTTOM - PLAY_TOP),
        )
        if self.settings["grid_overlay"]:
            for x in range(PLAY_LEFT, PLAY_RIGHT + 1, GRID_SIZE):
                pygame.draw.line(self.screen, GRID_COLOR, (x, PLAY_TOP), (x, PLAY_BOTTOM))
            for y in range(PLAY_TOP, PLAY_BOTTOM + 1, GRID_SIZE):
                pygame.draw.line(self.screen, GRID_COLOR, (PLAY_LEFT, y), (PLAY_RIGHT, y))

        # Arena border
        pygame.draw.rect(self.screen, WALL, (0, GRID_SIZE, WIDTH, GRID_SIZE))
        pygame.draw.rect(self.screen, WALL, (0, PLAY_BOTTOM, WIDTH, GRID_SIZE))
        pygame.draw.rect(self.screen, WALL, (0, GRID_SIZE, GRID_SIZE, HEIGHT - GRID_SIZE))
        pygame.draw.rect(self.screen, WALL, (PLAY_RIGHT, GRID_SIZE, GRID_SIZE, HEIGHT - GRID_SIZE))

        # Obstacles
        for x, y in game.obstacles:
            rect = pygame.Rect(x + 2, y + 2, GRID_SIZE - 4, GRID_SIZE - 4)
            pygame.draw.rect(self.screen, (125, 86, 62), rect, border_radius=4)
            pygame.draw.line(self.screen, (173, 120, 78), rect.topleft, rect.bottomright, 3)
            pygame.draw.line(self.screen, (173, 120, 78), rect.topright, rect.bottomleft, 3)

        # Weighted normal food
        if game.food:
            x, y = game.food["position"]
            weight = game.food["weight"]
            size = 12 + weight * 5
            food_rect = pygame.Rect(
                x + (GRID_SIZE - size) // 2,
                y + (GRID_SIZE - size) // 2,
                size,
                size,
            )
            pygame.draw.ellipse(self.screen, game.food["color"], food_rect)
            weight_text = self.font_small.render(str(weight), True, WHITE)
            self.screen.blit(weight_text, weight_text.get_rect(center=food_rect.center))

        # Poison food
        if game.poison:
            x, y = game.poison["position"]
            poison_rect = pygame.Rect(x + 5, y + 5, GRID_SIZE - 10, GRID_SIZE - 10)
            pygame.draw.rect(self.screen, (135, 25, 38), poison_rect, border_radius=5)
            pygame.draw.line(self.screen, WHITE, poison_rect.topleft, poison_rect.bottomright, 3)
            pygame.draw.line(self.screen, WHITE, poison_rect.topright, poison_rect.bottomleft, 3)

        # Temporary power-up item
        if game.powerup:
            x, y = game.powerup["position"]
            info = POWERUP_INFO[game.powerup["kind"]]
            center = (x + GRID_SIZE // 2, y + GRID_SIZE // 2)
            pygame.draw.circle(self.screen, info["color"], center, 12)
            label = self.font_small.render(info["letter"], True, BACKGROUND)
            self.screen.blit(label, label.get_rect(center=center))

        # Snake, with a lighter head
        snake_color = tuple(self.settings["snake_color"])
        for index, (x, y) in enumerate(game.snake):
            color = tuple(min(255, component + 45) for component in snake_color) if index == 0 else snake_color
            pygame.draw.rect(
                self.screen,
                color,
                (x + 1, y + 1, GRID_SIZE - 2, GRID_SIZE - 2),
                border_radius=6,
            )

        effect_text = ""
        if game.speed_effect:
            seconds = max(0, game.effect_ends_at - now) / 1000
            effect_text = f"{POWERUP_INFO[game.speed_effect]['name']} {seconds:.1f}s"
        elif game.shield_active:
            effect_text = "Shield ready"

        hud = (
            f"Player: {game.username}    Score: {game.score}    Level: {game.level}    "
            f"Best: {game.personal_best}    Speed: {game.current_speed()}"
        )
        hud_surface = self.font_small.render(hud, True, WHITE)
        self.screen.blit(hud_surface, (12, 6))
        if effect_text:
            effect_surface = self.font_small.render(effect_text, True, GREEN)
            self.screen.blit(effect_surface, (WIDTH - effect_surface.get_width() - 12, 35))

        if game.event_message and now < game.event_message_until:
            message = self.font.render(game.event_message, True, WHITE)
            box = message.get_rect(center=(WIDTH // 2, 82)).inflate(24, 12)
            pygame.draw.rect(self.screen, PANEL, box, border_radius=8)
            self.screen.blit(message, message.get_rect(center=box.center))

    def _draw_game_over(self):
        mouse = pygame.mouse.get_pos()
        self._draw_centered("GAME OVER", self.font_title, RED, 100)
        self._draw_centered(self.game.end_reason, self.font, ORANGE, 155)
        self._draw_centered(f"Final score: {self.game.score}", self.font_large, WHITE, 225)
        self._draw_centered(f"Level reached: {self.game.level}", self.font, WHITE, 275)
        self._draw_centered(f"Personal best: {self.game.personal_best}", self.font, GREEN, 315)

        save_color = GREEN if self.database.available else ORANGE
        self._draw_centered(self.save_message, self.font_small, save_color, 360)
        for button in self.game_over_buttons.values():
            button.draw(self.screen, self.font, mouse)

    def _draw_leaderboard(self):
        mouse = pygame.mouse.get_pos()
        self._draw_centered("TOP 10 LEADERBOARD", self.font_large, WHITE, 55)

        columns = [(60, "Rank"), (145, "Username"), (440, "Score"), (555, "Level"), (680, "Date")]
        pygame.draw.rect(self.screen, PANEL_LIGHT, (45, 95, 810, 40), border_radius=6)
        for x, title in columns:
            self.screen.blit(self.font.render(title, True, WHITE), (x, 104))

        if self.leaderboard_rows:
            for rank, row in enumerate(self.leaderboard_rows, start=1):
                username, score, level, date = row
                y = 140 + (rank - 1) * 36
                if rank % 2 == 0:
                    pygame.draw.rect(self.screen, PANEL, (45, y, 810, 34))
                values = [str(rank), str(username)[:20], str(score), str(level), str(date)]
                for (x, _), value in zip(columns, values):
                    self.screen.blit(self.font_small.render(value, True, WHITE), (x, y + 8))
        else:
            message = "No saved games yet."
            if not self.database.available:
                message = "Database unavailable: " + self.database.last_error
            self._draw_centered(message, self.font_small, ORANGE, 190)

        self.back_button.draw(self.screen, self.font, mouse)

    def _draw_settings(self):
        mouse = pygame.mouse.get_pos()
        self._draw_centered("SETTINGS", self.font_large, WHITE, 70)

        grid_rect = pygame.Rect(330, 155, 240, 48)
        sound_rect = pygame.Rect(330, 220, 240, 48)
        for rect, label, value in (
            (grid_rect, "Grid overlay", self.pending_settings["grid_overlay"]),
            (sound_rect, "Sound", self.pending_settings["sound"]),
        ):
            pygame.draw.rect(self.screen, ACCENT if rect.collidepoint(mouse) else PANEL_LIGHT, rect, border_radius=8)
            state = "ON" if value else "OFF"
            text = self.font.render(f"{label}: {state}", True, WHITE)
            self.screen.blit(text, text.get_rect(center=rect.center))

        self._draw_centered("Snake color", self.font, WHITE, 300)
        selected = tuple(self.pending_settings["snake_color"])
        for index, color in enumerate(COLOR_CHOICES):
            swatch = pygame.Rect(245 + index * 72, 330, 52, 52)
            pygame.draw.rect(self.screen, color, swatch, border_radius=8)
            border_color = WHITE if color == selected else PANEL_LIGHT
            border_width = 4 if color == selected else 2
            pygame.draw.rect(self.screen, border_color, swatch, border_width, border_radius=8)

        self._draw_centered("Click a toggle or color, then save.", self.font_small, MUTED, 425)
        self.save_settings_button.draw(self.screen, self.font, mouse)

