"""Core gameplay for TSIS 3 Racer.

The menu and other screens live in main.py. This module contains the player,
coins, traffic, hazards, road events, power-ups, scoring, and race logic.
"""

import math
import random
from pathlib import Path

import pygame


SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600
ROAD_LEFT = 50
ROAD_RIGHT = 350
LANES = (100, 200, 300)
TOTAL_DISTANCE = 5000
ASSET_DIR = Path(__file__).resolve().parent / "assets"

WHITE = (245, 245, 245)
BLACK = (20, 20, 20)
RED = (225, 55, 55)
BLUE = (50, 115, 240)
GREEN = (50, 190, 105)
YELLOW = (250, 205, 45)
ORANGE = (245, 135, 35)
PURPLE = (175, 90, 230)
CYAN = (50, 225, 235)
GRAY = (95, 98, 105)

CAR_COLORS = {
    "Red": (235, 55, 55),
    "Blue": (45, 105, 245),
    "Green": (45, 190, 90),
    "Yellow": (245, 195, 40),
}

DIFFICULTY = {
    "Easy": {"speed": 0.88, "spawn": 1.18, "density": 0},
    "Normal": {"speed": 1.00, "spawn": 1.00, "density": 1},
    "Hard": {"speed": 1.13, "spawn": 0.82, "density": 2},
}


def load_image(name, size, fallback_color):
    """Load an asset, with a simple fallback if a file is unavailable."""
    path = ASSET_DIR / name
    try:
        image = pygame.image.load(str(path)).convert_alpha()
        return pygame.transform.smoothscale(image, size)
    except (pygame.error, FileNotFoundError):
        image = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(image, fallback_color, image.get_rect(), border_radius=8)
        pygame.draw.rect(image, WHITE, image.get_rect(), 2, border_radius=8)
        return image


def make_colored_car(base_image, color):
    """Recolor the blue/red body pixels while preserving windows and lights."""
    image = base_image.copy()
    for x in range(image.get_width()):
        for y in range(image.get_height()):
            pixel = image.get_at((x, y))
            red_body = pixel.r > pixel.g * 1.35 and pixel.r > pixel.b * 1.35
            blue_body = pixel.b > pixel.r * 1.4 and pixel.b > pixel.g * 1.4
            if pixel.a and (red_body or blue_body):
                brightness = max(0.45, max(pixel.r, pixel.g, pixel.b) / 255)
                image.set_at((x, y), (*[int(c * brightness) for c in color], pixel.a))
    return image


class Player(pygame.sprite.Sprite):
    def __init__(self, car_color):
        super().__init__()
        base = load_image("Player.png", (48, 86), RED)
        self.image = make_colored_car(base, CAR_COLORS.get(car_color, RED))
        self.rect = self.image.get_rect(center=(LANES[1], 525))
        self.speed = 310

    def update(self, dt):
        keys = pygame.key.get_pressed()
        direction = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )
        self.rect.x += round(direction * self.speed * dt)
        self.rect.clamp_ip(pygame.Rect(ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, SCREEN_HEIGHT))


class Coin(pygame.sprite.Sprite):
    """Practice 11 weighted coin: value 1, 2, or 3."""

    def __init__(self, lane, y):
        super().__init__()
        self.weight = random.choices([1, 2, 3], weights=[55, 30, 15])[0]
        self.image = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.circle(self.image, YELLOW, (17, 17), 16)
        pygame.draw.circle(self.image, (255, 240, 120), (17, 17), 16, 3)
        font = pygame.font.Font(None, 24)
        number = font.render(str(self.weight), True, BLACK)
        self.image.blit(number, number.get_rect(center=(17, 17)))
        self.rect = self.image.get_rect(center=(lane, y))

    def update(self, dt, speed):
        self.rect.y += round(speed * dt)


class TrafficCar(pygame.sprite.Sprite):
    def __init__(self, lane, y, extra_speed=0):
        super().__init__()
        self.image = load_image("Enemy.png", (48, 86), BLUE)
        self.rect = self.image.get_rect(center=(lane, y))
        self.extra_speed = extra_speed

    def update(self, dt, speed):
        self.rect.y += round((speed + self.extra_speed) * dt)


class Obstacle(pygame.sprite.Sprite):
    """Static road hazard: barrier crashes; oil and potholes slow the car."""

    def __init__(self, lane, y, kind=None):
        super().__init__()
        self.kind = kind or random.choice(("barrier", "oil", "pothole"))
        self.image = pygame.Surface((74, 38), pygame.SRCALPHA)

        if self.kind == "barrier":
            pygame.draw.rect(self.image, (235, 235, 235), (2, 7, 70, 25), border_radius=4)
            for x in range(5, 68, 20):
                pygame.draw.line(self.image, RED, (x, 30), (x + 17, 8), 7)
        elif self.kind == "oil":
            pygame.draw.ellipse(self.image, (25, 25, 28), (3, 8, 68, 24))
            pygame.draw.ellipse(self.image, (55, 55, 62), (16, 12, 25, 8))
        else:
            pygame.draw.ellipse(self.image, (42, 42, 45), (4, 5, 66, 29))
            pygame.draw.ellipse(self.image, (12, 12, 14), (16, 10, 42, 18))

        self.rect = self.image.get_rect(center=(lane, y))

    def update(self, dt, speed):
        self.rect.y += round(speed * dt)


class RoadEvent(pygame.sprite.Sprite):
    """Occasional moving barrier, speed bump, or boost strip."""

    def __init__(self, lane, y, kind=None):
        super().__init__()
        self.kind = kind or random.choice(("moving_barrier", "speed_bump", "boost_strip"))
        width = 82 if self.kind == "moving_barrier" else 88
        self.image = pygame.Surface((width, 34), pygame.SRCALPHA)

        if self.kind == "moving_barrier":
            pygame.draw.rect(self.image, ORANGE, (1, 5, width - 2, 24), border_radius=4)
            for x in range(8, width - 4, 22):
                pygame.draw.line(self.image, WHITE, (x, 7), (x + 16, 27), 6)
            self.horizontal_speed = random.choice((-85, 85))
        elif self.kind == "speed_bump":
            pygame.draw.rect(self.image, YELLOW, (1, 8, width - 2, 18), border_radius=8)
            for x in range(4, width, 20):
                pygame.draw.rect(self.image, BLACK, (x, 8, 10, 18))
            self.horizontal_speed = 0
        else:
            pygame.draw.rect(self.image, CYAN, (1, 3, width - 2, 28), border_radius=5)
            pygame.draw.polygon(self.image, WHITE, [(32, 27), (44, 7), (56, 27), (44, 21)])
            self.horizontal_speed = 0

        self.rect = self.image.get_rect(center=(lane, y))

    def update(self, dt, speed):
        self.rect.y += round(speed * dt)
        if self.kind == "moving_barrier":
            self.rect.x += round(self.horizontal_speed * dt)
            if self.rect.left <= ROAD_LEFT or self.rect.right >= ROAD_RIGHT:
                self.horizontal_speed *= -1
                self.rect.clamp_ip(pygame.Rect(ROAD_LEFT, -200, ROAD_RIGHT - ROAD_LEFT, 900))


class PowerUp(pygame.sprite.Sprite):
    COLORS = {"Nitro": ORANGE, "Shield": CYAN, "Repair": GREEN}
    LETTERS = {"Nitro": "N", "Shield": "S", "Repair": "R"}

    def __init__(self, lane, y, kind=None, now=0):
        super().__init__()
        self.kind = kind or random.choice(("Nitro", "Shield", "Repair"))
        self.spawn_time = now
        self.lifetime = 8.0
        self.image = pygame.Surface((42, 42), pygame.SRCALPHA)
        color = self.COLORS[self.kind]
        pygame.draw.circle(self.image, color, (21, 21), 20)
        pygame.draw.circle(self.image, WHITE, (21, 21), 20, 3)
        font = pygame.font.Font(None, 30)
        letter = font.render(self.LETTERS[self.kind], True, BLACK)
        self.image.blit(letter, letter.get_rect(center=(21, 21)))
        self.rect = self.image.get_rect(center=(lane, y))

    def update(self, dt, speed):
        self.rect.y += round(speed * dt)


class RacerGame:
    """One playable race. main.py creates a new instance for each retry."""

    def __init__(self, settings):
        self.settings = settings.copy()
        self.difficulty = DIFFICULTY[self.settings["difficulty"]]
        self.player = Player(self.settings["car_color"])
        self.background = self._load_background()
        self.background_y = 0.0

        self.coins = []
        self.traffic = []
        self.obstacles = []
        self.road_events = []
        self.powerups = []

        self.coin_points = 0
        self.distance = 0.0
        self.bonus_score = 0
        self.traffic_passed = 0
        self.elapsed = 0.0

        self.active_power = None
        self.power_end = 0.0
        self.slow_until = 0.0
        self.track_boost_until = 0.0
        self.finished = False
        self.end_reason = ""

        self.coin_timer = 0.2
        self.traffic_timer = 0.7
        self.obstacle_timer = 1.8
        self.event_timer = 5.5
        self.powerup_timer = 7.0

        self.small_font = pygame.font.Font(None, 23)
        self.tiny_font = pygame.font.Font(None, 19)
        self.crash_sound = self._load_sound()

    def _load_background(self):
        path = ASSET_DIR / "AnimatedStreet.png"
        try:
            image = pygame.image.load(str(path)).convert()
            return pygame.transform.smoothscale(image, (SCREEN_WIDTH, SCREEN_HEIGHT))
        except (pygame.error, FileNotFoundError):
            image = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            image.fill((35, 145, 70))
            pygame.draw.rect(image, (72, 74, 82), (ROAD_LEFT, 0, 300, 600))
            return image

    def _load_sound(self):
        if not self.settings["sound"] or not pygame.mixer.get_init():
            return None
        try:
            return pygame.mixer.Sound(str(ASSET_DIR / "crash.wav"))
        except (pygame.error, FileNotFoundError):
            return None

    @property
    def progress(self):
        return min(1.0, self.distance / TOTAL_DISTANCE)

    @property
    def score(self):
        # Score combines coins, distance, passed traffic, and power-up bonuses.
        return self.coin_points * 100 + int(self.distance) + self.traffic_passed * 25 + self.bonus_score

    @property
    def world_speed(self):
        # Keeps Practice 11's speed increase after each 5 collected coin points.
        coin_speed = (self.coin_points // 5) * 18
        progress_speed = self.progress * 100
        speed = (245 + coin_speed + progress_speed) * self.difficulty["speed"]
        if self.elapsed < self.slow_until:
            speed *= 0.58
        if self.active_power == "Nitro" and self.elapsed < self.power_end:
            speed *= 1.38
        if self.elapsed < self.track_boost_until:
            speed *= 1.22
        return speed

    def handle_event(self, event):
        """Allow A/D as well as arrow keys for lane movement."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_a, pygame.K_LEFT):
                self.player.rect.x -= 18
            elif event.key in (pygame.K_d, pygame.K_RIGHT):
                self.player.rect.x += 18

    def _spawn_rect_is_safe(self, rect):
        """Do not spawn on the player or on another object."""
        if rect.inflate(25, 140).colliderect(self.player.rect):
            return False
        objects = self.coins + self.traffic + self.obstacles + self.road_events + self.powerups
        return not any(rect.inflate(8, 35).colliderect(item.rect) for item in objects)

    def _safe_lane(self, y, size=(50, 70), attempts=10):
        for _ in range(attempts):
            lane = random.choice(LANES)
            rect = pygame.Rect(0, 0, *size)
            rect.center = (lane, y)
            if self._spawn_rect_is_safe(rect):
                return lane
        return None

    def _spawn_coin(self):
        lane = self._safe_lane(-40, (34, 34))
        if lane is not None:
            self.coins.append(Coin(lane, -40))

    def _spawn_traffic(self):
        max_cars = 1 + self.difficulty["density"] + int(self.progress * 3)
        if len(self.traffic) >= max_cars:
            return
        lane = self._safe_lane(-95, (48, 86))
        if lane is not None:
            extra = random.randint(-25, 40)
            self.traffic.append(TrafficCar(lane, -95, extra))

    def _spawn_hazard_wave(self):
        """Block some lanes while always leaving at least one safe path."""
        safe_lane = random.choice(LANES)
        available = [lane for lane in LANES if lane != safe_lane]
        count = 1 if self.progress < 0.35 else random.choice((1, 2))
        for lane in random.sample(available, count):
            rect = pygame.Rect(0, 0, 74, 38)
            rect.center = (lane, -45)
            if self._spawn_rect_is_safe(rect):
                self.obstacles.append(Obstacle(lane, -45))

    def _spawn_road_event(self):
        kind = random.choice(("moving_barrier", "speed_bump", "boost_strip"))
        lane = self._safe_lane(-55, (88, 34))
        if lane is not None:
            self.road_events.append(RoadEvent(lane, -55, kind))

    def _spawn_powerup(self):
        lane = self._safe_lane(-50, (42, 42))
        if lane is not None:
            self.powerups.append(PowerUp(lane, -50, now=self.elapsed))

    def _reset_spawn_timer(self, kind):
        # Intervals shrink as distance grows, creating difficulty scaling.
        scale = self.difficulty["spawn"] * (1.0 - self.progress * 0.38)
        ranges = {
            "coin": (1.1, 2.0),
            "traffic": (1.4, 2.5),
            "obstacle": (2.0, 3.4),
            "event": (5.0, 8.0),
            "powerup": (7.0, 11.0),
        }
        low, high = ranges[kind]
        return random.uniform(low, high) * scale

    def _update_spawning(self, dt):
        self.coin_timer -= dt
        self.traffic_timer -= dt
        self.obstacle_timer -= dt
        self.event_timer -= dt
        self.powerup_timer -= dt

        if self.coin_timer <= 0:
            self._spawn_coin()
            self.coin_timer = self._reset_spawn_timer("coin")
        if self.traffic_timer <= 0:
            self._spawn_traffic()
            self.traffic_timer = self._reset_spawn_timer("traffic")
        if self.obstacle_timer <= 0:
            self._spawn_hazard_wave()
            self.obstacle_timer = self._reset_spawn_timer("obstacle")
        if self.event_timer <= 0:
            self._spawn_road_event()
            self.event_timer = self._reset_spawn_timer("event")
        if self.powerup_timer <= 0:
            self._spawn_powerup()
            self.powerup_timer = self._reset_spawn_timer("powerup")

    def _end_race(self, reason):
        if self.active_power == "Shield":
            self.active_power = None
            self.power_end = 0
            self.bonus_score += 75
            return False
        if self.crash_sound:
            self.crash_sound.play()
        self.finished = True
        self.end_reason = reason
        return True

    def _collect_powerup(self, powerup):
        self.bonus_score += 100
        if powerup.kind == "Nitro":
            self.active_power = "Nitro"
            self.power_end = self.elapsed + 4.0
        elif powerup.kind == "Shield":
            self.active_power = "Shield"
            self.power_end = math.inf
        else:
            # Repair is instant: clear the closest road obstacle/traffic object.
            dangerous = self.obstacles + self.road_events + self.traffic
            if dangerous:
                closest = max(dangerous, key=lambda item: item.rect.y)
                for group in (self.obstacles, self.road_events, self.traffic):
                    if closest in group:
                        group.remove(closest)
                        break
            self.bonus_score += 100

    def _collisions(self):
        player = self.player.rect.inflate(-10, -8)

        for coin in self.coins[:]:
            if player.colliderect(coin.rect):
                self.coin_points += coin.weight
                self.coins.remove(coin)

        for powerup in self.powerups[:]:
            if player.colliderect(powerup.rect):
                self._collect_powerup(powerup)
                self.powerups.remove(powerup)

        for car in self.traffic[:]:
            if player.colliderect(car.rect.inflate(-8, -6)):
                self.traffic.remove(car)
                if self._end_race("Traffic collision"):
                    return

        for obstacle in self.obstacles[:]:
            if player.colliderect(obstacle.rect):
                self.obstacles.remove(obstacle)
                if obstacle.kind == "barrier":
                    if self._end_race("Barrier collision"):
                        return
                else:
                    self.slow_until = max(self.slow_until, self.elapsed + 2.5)
                    self.bonus_score = max(0, self.bonus_score - 25)

        for event in self.road_events[:]:
            if player.colliderect(event.rect):
                self.road_events.remove(event)
                if event.kind == "moving_barrier":
                    if self._end_race("Moving barrier collision"):
                        return
                elif event.kind == "speed_bump":
                    self.slow_until = max(self.slow_until, self.elapsed + 1.8)
                else:
                    self.track_boost_until = self.elapsed + 2.0
                    self.bonus_score += 150

    def update(self, dt):
        if self.finished:
            return

        self.elapsed += dt
        if self.active_power == "Nitro" and self.elapsed >= self.power_end:
            self.active_power = None

        self.player.update(dt)
        self._update_spawning(dt)
        speed = self.world_speed
        self.background_y = (self.background_y + speed * dt) % SCREEN_HEIGHT

        for item in self.coins + self.traffic + self.obstacles + self.road_events + self.powerups:
            item.update(dt, speed)

        for car in self.traffic[:]:
            if car.rect.top > SCREEN_HEIGHT:
                self.traffic.remove(car)
                self.traffic_passed += 1

        self.coins = [item for item in self.coins if item.rect.top <= SCREEN_HEIGHT]
        self.obstacles = [item for item in self.obstacles if item.rect.top <= SCREEN_HEIGHT]
        self.road_events = [item for item in self.road_events if item.rect.top <= SCREEN_HEIGHT]
        self.powerups = [
            item for item in self.powerups
            if item.rect.top <= SCREEN_HEIGHT and self.elapsed - item.spawn_time < item.lifetime
        ]

        self._collisions()
        self.distance = min(TOTAL_DISTANCE, self.distance + speed * dt * 0.18)
        if self.distance >= TOTAL_DISTANCE and not self.finished:
            self.finished = True
            self.end_reason = "Finish reached!"
            self.bonus_score += 1000

    def _draw_hud(self, surface):
        panel = pygame.Surface((400, 74), pygame.SRCALPHA)
        panel.fill((10, 12, 18, 205))
        surface.blit(panel, (0, 0))

        score = self.small_font.render(f"Score {self.score}", True, WHITE)
        coins = self.small_font.render(f"Coins {self.coin_points}", True, YELLOW)
        distance = self.tiny_font.render(
            f"Distance {int(self.distance)} m   Left {int(TOTAL_DISTANCE - self.distance)} m",
            True,
            WHITE,
        )
        surface.blit(score, (10, 8))
        surface.blit(coins, (285, 8))
        surface.blit(distance, (10, 35))

        bar = pygame.Rect(10, 58, 380, 8)
        pygame.draw.rect(surface, (70, 74, 82), bar, border_radius=4)
        fill = bar.copy()
        fill.width = int(bar.width * self.progress)
        pygame.draw.rect(surface, GREEN, fill, border_radius=4)

        status = ""
        if self.active_power == "Nitro":
            status = f"NITRO {max(0, self.power_end - self.elapsed):.1f}s"
        elif self.active_power == "Shield":
            status = "SHIELD: 1 HIT"
        elif self.elapsed < self.slow_until:
            status = f"SLOWED {self.slow_until - self.elapsed:.1f}s"
        elif self.elapsed < self.track_boost_until:
            status = f"BOOST STRIP {self.track_boost_until - self.elapsed:.1f}s"

        if status:
            label = self.tiny_font.render(status, True, CYAN if "SHIELD" in status else ORANGE)
            box = label.get_rect(topright=(390, 78))
            backing = box.inflate(12, 8)
            pygame.draw.rect(surface, (20, 22, 28), backing, border_radius=6)
            surface.blit(label, box)

    def draw(self, surface):
        y = int(self.background_y)
        surface.blit(self.background, (0, y))
        surface.blit(self.background, (0, y - SCREEN_HEIGHT))

        for item in self.obstacles + self.road_events + self.coins + self.powerups + self.traffic:
            surface.blit(item.image, item.rect)
        surface.blit(self.player.image, self.player.rect)
        self._draw_hud(surface)
