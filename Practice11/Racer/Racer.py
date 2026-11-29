import pygame
import random
import sys
import time

from pathlib import Path
from pygame.locals import *


# Start Pygame.
pygame.init()


# Folder containing this Racer.py file.
# Images and sounds will be loaded from this folder.
BASE_DIR = Path(__file__).resolve().parent


# -------------------- Game settings --------------------

SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600
FPS = 60

# Starting speed of the enemy and coin.
SPEED = 5

# Number of enemies passed.
SCORE = 0

# Total points collected from weighted coins.
COIN_POINTS = 0

# Speed increases after every N coin points.
N = 5
NEXT_SPEED_INCREASE = N


# -------------------- Colors --------------------

BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 215, 0)


# -------------------- Screen and fonts --------------------

screen = pygame.display.set_mode(
    (SCREEN_WIDTH, SCREEN_HEIGHT)
)

pygame.display.set_caption("Racer")

clock = pygame.time.Clock()

large_font = pygame.font.SysFont("Verdana", 60)
small_font = pygame.font.SysFont("Verdana", 20)
coin_font = pygame.font.SysFont("Verdana", 15, bold=True)

game_over_text = large_font.render(
    "Game Over",
    True,
    BLACK
)


# -------------------- Load files --------------------

# Load the background from the Racer.py folder.
background = pygame.image.load(
    str(BASE_DIR / "AnimatedStreet.png")
)

# Load the crash sound from the Racer.py folder.
crash_sound = pygame.mixer.Sound(
    str(BASE_DIR / "crash.wav")
)


# -------------------- Enemy class --------------------

class Enemy(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        # Load the enemy car image.
        self.image = pygame.image.load(
            str(BASE_DIR / "Enemy.png")
        )

        # Create a rectangle for its position.
        self.rect = self.image.get_rect()

        self.reset()

    def reset(self):
        # Generate the enemy above the screen
        # at a random horizontal position.
        self.rect.center = (
            random.randint(80, SCREEN_WIDTH - 80),
            random.randint(-300, -80)
        )

    def move(self):
        global SCORE

        # Move the enemy down using the current speed.
        self.rect.move_ip(0, SPEED)

        # If the enemy leaves the screen,
        # increase score and generate it again.
        if self.rect.top > SCREEN_HEIGHT:
            SCORE += 1
            self.reset()


# -------------------- Player class --------------------

class Player(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        # Load the player car image.
        self.image = pygame.image.load(
            str(BASE_DIR / "Player.png")
        )

        # Create a rectangle for its position.
        self.rect = self.image.get_rect()

        # Starting position of the player.
        self.rect.center = (200, 520)

    def move(self):
        # Check which keyboard keys are pressed.
        pressed_keys = pygame.key.get_pressed()

        # Move left.
        if pressed_keys[K_LEFT]:
            self.rect.move_ip(-5, 0)

        # Move right.
        if pressed_keys[K_RIGHT]:
            self.rect.move_ip(5, 0)

        # Keep the player inside the road.
        if self.rect.left < 50:
            self.rect.left = 50

        if self.rect.right > 350:
            self.rect.right = 350


# -------------------- Coin class --------------------

class Coin(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        self.reset()

    def reset(self):
        # Give the new coin a random weight.
        # The coin can be worth 1, 2 or 3 points.
        self.weight = random.choice([1, 2, 3])

        # Create a transparent surface for the coin.
        self.image = pygame.Surface(
            (35, 35),
            pygame.SRCALPHA
        )

        # Draw a yellow circle.
        pygame.draw.circle(
            self.image,
            YELLOW,
            (17, 17),
            17
        )

        # Draw the coin's weight inside the circle.
        weight_text = coin_font.render(
            str(self.weight),
            True,
            BLACK
        )

        weight_rect = weight_text.get_rect(
            center=(17, 17)
        )

        self.image.blit(
            weight_text,
            weight_rect
        )

        # Create a rectangle for the coin.
        self.rect = self.image.get_rect()

        # Generate the coin above the screen.
        # A random negative Y-position makes it appear
        # after a random amount of time.
        self.rect.center = (
            random.randint(70, SCREEN_WIDTH - 70),
            random.randint(-600, -100)
        )

    def move(self):
        # Move the coin down using the current speed.
        self.rect.move_ip(0, SPEED)

        # If the player misses the coin,
        # generate a new one.
        if self.rect.top > SCREEN_HEIGHT:
            self.reset()


# -------------------- Create objects --------------------

player = Player()
enemy = Enemy()
coin = Coin()


# Group used for enemy collision.
enemies = pygame.sprite.Group()
enemies.add(enemy)


# Group used for coin collision.
coins = pygame.sprite.Group()
coins.add(coin)


# Group containing all objects that must be drawn.
all_sprites = pygame.sprite.Group()
all_sprites.add(player)
all_sprites.add(enemy)
all_sprites.add(coin)


# -------------------- Main game loop --------------------

while True:

    # Check all Pygame events.
    for event in pygame.event.get():

        # Close the game.
        if event.type == QUIT:
            pygame.quit()
            sys.exit()


    # Draw the road background.
    screen.blit(background, (0, 0))


    # -------------------- Display score --------------------

    score_text = small_font.render(
        f"Score: {SCORE}",
        True,
        BLACK
    )

    screen.blit(score_text, (10, 10))


    # -------------------- Display coin points --------------------

    coin_text = small_font.render(
        f"Coins: {COIN_POINTS}",
        True,
        BLACK
    )

    # Place the coin points in the top-right corner.
    coin_text_rect = coin_text.get_rect(
        topright=(SCREEN_WIDTH - 10, 10)
    )

    screen.blit(
        coin_text,
        coin_text_rect
    )


    # -------------------- Move and draw objects --------------------

    for entity in all_sprites:
        screen.blit(entity.image, entity.rect)
        entity.move()


    # -------------------- Coin collision --------------------

    # Check if the player touches the coin.
    if pygame.sprite.spritecollideany(player, coins):

        # Add the coin's weight to the total.
        COIN_POINTS += coin.weight

        # Increase speed every time the player reaches
        # another N points: 5, 10, 15, 20...
        while COIN_POINTS >= NEXT_SPEED_INCREASE:
            SPEED += 1
            NEXT_SPEED_INCREASE += N

        # Generate another coin with a new random weight.
        coin.reset()


    # -------------------- Enemy collision --------------------

    # Check if the player touches the enemy.
    if pygame.sprite.spritecollideany(player, enemies):

        # Play the crash sound.
        crash_sound.play()

        time.sleep(0.5)

        # Show the game-over screen.
        screen.fill(RED)

        screen.blit(
            game_over_text,
            (30, 250)
        )

        pygame.display.update()

        time.sleep(2)

        pygame.quit()
        sys.exit()


    # Update the game window.
    pygame.display.update()

    # Limit the game to 60 frames per second.
    clock.tick(FPS)