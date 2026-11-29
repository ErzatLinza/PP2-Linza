# Import libraries.
import pygame
import sys
import random
import time

from pygame.locals import *


# Start Pygame.
pygame.init()


# -------------------- Game settings --------------------

FPS = 60
clock = pygame.time.Clock()

SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600

SPEED = 5
SCORE = 0
COLLECTED_COINS = 0


# -------------------- Colors --------------------

BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 215, 0)


# -------------------- Screen and fonts --------------------

screen = pygame.display.set_mode(
    (SCREEN_WIDTH, SCREEN_HEIGHT)
)

pygame.display.set_caption("Racer")

font = pygame.font.SysFont("Verdana", 60)
small_font = pygame.font.SysFont("Verdana", 20)

game_over_text = font.render(
    "Game Over",
    True,
    BLACK
)


# Load the tutorial background and crash sound.
background = pygame.image.load("AnimatedStreet.png")
crash_sound = pygame.mixer.Sound("crash.wav")


# -------------------- Enemy class --------------------

class Enemy(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        # Load the enemy image from the tutorial.
        self.image = pygame.image.load("Enemy.png")

        # The rectangle stores its position.
        self.rect = self.image.get_rect()

        self.reset()

    def reset(self):
        # Place the enemy above the screen
        # at a random horizontal position.
        self.rect.center = (
            random.randint(40, SCREEN_WIDTH - 40),
            random.randint(-300, -80)
        )

    def move(self):
        global SCORE

        # Move the enemy down.
        self.rect.move_ip(0, SPEED)

        # If it leaves the screen, increase score
        # and place it at the top again.
        if self.rect.top > SCREEN_HEIGHT:
            SCORE += 1
            self.reset()


# -------------------- Player class --------------------

class Player(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        # Load the player image from the tutorial.
        self.image = pygame.image.load("Player.png")

        # The rectangle stores its position.
        self.rect = self.image.get_rect()

        self.rect.center = (160, 520)

    def move(self):
        # Check which keyboard keys are pressed.
        pressed_keys = pygame.key.get_pressed()

        # Move left.
        if pressed_keys[K_LEFT]:
            self.rect.move_ip(-5, 0)

        # Move right.
        if pressed_keys[K_RIGHT]:
            self.rect.move_ip(5, 0)

        # Keep the player inside the screen.
        if self.rect.left < 0:
            self.rect.left = 0

        if self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH


# -------------------- Coin class --------------------

class Coin(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()

        # Create a transparent coin surface.
        self.image = pygame.Surface(
            (30, 30),
            pygame.SRCALPHA
        )

        # Draw a yellow circle for the coin.
        pygame.draw.circle(
            self.image,
            YELLOW,
            (15, 15),
            15
        )

        self.rect = self.image.get_rect()

        self.reset()

    def reset(self):
        # A random negative Y-position makes the coin
        # appear after a random amount of time.
        self.rect.center = (
            random.randint(30, SCREEN_WIDTH - 30),
            random.randint(-600, -100)
        )

    def move(self):
        # Move the coin down the road.
        self.rect.move_ip(0, SPEED)

        # If the player misses it, generate it again.
        if self.rect.top > SCREEN_HEIGHT:
            self.reset()


# -------------------- Create objects --------------------

player = Player()
enemy = Enemy()
coin = Coin()


# Group containing enemy objects.
enemies = pygame.sprite.Group()
enemies.add(enemy)


# Group containing coin objects.
coins = pygame.sprite.Group()
coins.add(coin)


# Group containing everything that must be drawn.
all_sprites = pygame.sprite.Group()
all_sprites.add(player)
all_sprites.add(enemy)
all_sprites.add(coin)


# -------------------- Speed event --------------------

# This is from the tutorial.
# It increases the game speed every second.
INCREASE_SPEED = pygame.USEREVENT + 1

pygame.time.set_timer(
    INCREASE_SPEED,
    1000
)


# -------------------- Main game loop --------------------

while True:

    # Check all Pygame events.
    for event in pygame.event.get():

        # Increase speed every second.
        if event.type == INCREASE_SPEED:
            SPEED += 0.5

        # Close the game.
        if event.type == QUIT:
            pygame.quit()
            sys.exit()


    # Draw the tutorial background.
    screen.blit(background, (0, 0))


    # -------------------- Display score --------------------

    score_text = small_font.render(
        f"Score: {SCORE}",
        True,
        BLACK
    )

    screen.blit(score_text, (10, 10))


    # -------------------- Display coin counter --------------------

    coin_text = small_font.render(
        f"Coins: {COLLECTED_COINS}",
        True,
        BLACK
    )

    # Position it in the top-right corner.
    coin_text_rect = coin_text.get_rect(
        topright=(SCREEN_WIDTH - 10, 10)
    )

    screen.blit(coin_text, coin_text_rect)


    # -------------------- Move and draw sprites --------------------

    for entity in all_sprites:
        screen.blit(entity.image, entity.rect)
        entity.move()


    # -------------------- Coin collision --------------------

    # Check whether the player touches the coin.
    if pygame.sprite.spritecollideany(player, coins):

        COLLECTED_COINS += 1

        # Move the collected coin above the screen again.
        coin.reset()


    # -------------------- Enemy collision --------------------

    # Check whether the player touches the enemy.
    if pygame.sprite.spritecollideany(player, enemies):

        # Play the tutorial crash sound.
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


    # Update the screen.
    pygame.display.update()

    # Limit the game to 60 frames per second.
    clock.tick(FPS)