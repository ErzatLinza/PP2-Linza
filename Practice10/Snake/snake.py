import pygame
import random

# Start Pygame
pygame.init()

# Window settings
size = (900, 600)
screen = pygame.display.set_mode(size)
pygame.display.set_caption("Snake Game")

clock = pygame.time.Clock()

# Grid and colors
grid_size = 30

background_color = (0, 0, 0)
snake_color = (0, 80, 255)
food_color = (255, 0, 0)
wall_color = (100, 100, 100)
text_color = (255, 255, 0)

# Text fonts
score_font = pygame.font.Font(None, 30)
game_over_font = pygame.font.Font(None, 70)

# Snake's starting position
# The first element is the snake's head
snake = [
    [90, 360],
    [90, 390],
    [90, 420]
]

# The snake initially moves upward
direction = [0, -grid_size]

# Food information
food_pos = []
food_eaten = True

# Game information
score = 0
foods_count = 0
level = 1
speed = 5

game_over = False


def draw_walls():
    """Draw walls around the playing area."""

    # Top wall
    pygame.draw.rect(
        screen,
        wall_color,
        (0, 0, size[0], grid_size)
    )

    # Bottom wall
    pygame.draw.rect(
        screen,
        wall_color,
        (0, size[1] - grid_size, size[0], grid_size)
    )

    # Left wall
    pygame.draw.rect(
        screen,
        wall_color,
        (0, 0, grid_size, size[1])
    )

    # Right wall
    pygame.draw.rect(
        screen,
        wall_color,
        (size[0] - grid_size, 0, grid_size, size[1])
    )


def draw_snake():
    """Draw every segment of the snake."""

    for segment in snake:
        pygame.draw.rect(
            screen,
            snake_color,
            pygame.Rect(
                segment[0],
                segment[1],
                grid_size - 1,
                grid_size - 1
            )
        )


def move_snake():
    """Move the snake and check whether it eats food."""

    global food_eaten, score, foods_count

    # Calculate the new position of the head
    x = snake[0][0] + direction[0]
    y = snake[0][1] + direction[1]

    new_pos = [x, y]

    # Add the new head to the beginning of the snake
    snake.insert(0, new_pos)

    # Check whether the snake ate the food
    if new_pos == food_pos:
        food_eaten = True
        score += 10
        foods_count += 1
    else:
        # Remove the tail if no food was eaten
        snake.pop()


def make_food():
    """Create food in a position that is not a wall or snake."""

    global food_eaten, food_pos

    if food_eaten:

        # Create a list of all available positions
        potential_places = [
            [x, y]
            for x in range(
                grid_size,
                size[0] - grid_size,
                grid_size
            )
            for y in range(
                grid_size,
                size[1] - grid_size,
                grid_size
            )
            if [x, y] not in snake
        ]

        # Select one random available position
        if potential_places:
            food_pos = random.choice(potential_places)
            food_eaten = False

    # Draw the food
    pygame.draw.rect(
        screen,
        food_color,
        pygame.Rect(
            food_pos[0],
            food_pos[1],
            grid_size,
            grid_size
        )
    )


def check_collision():
    """Check for wall collision and self-collision."""

    head_x = snake[0][0]
    head_y = snake[0][1]

    # Check collision with the left or right wall
    if head_x < grid_size or head_x >= size[0] - grid_size:
        return True

    # Check collision with the top or bottom wall
    if head_y < grid_size or head_y >= size[1] - grid_size:
        return True

    # Check whether the head touched the snake's body
    if snake[0] in snake[1:]:
        return True

    return False


def update_level():
    """Increase the level after every three foods."""

    global level, speed

    # Level 1 for 0–2 foods, level 2 for 3–5 foods, etc.
    level = foods_count // 3 + 1

    # Increase the speed by 2 for each new level
    speed = 5 + (level - 1) * 2


# Main game loop
running = True

while running:

    # Check keyboard and window events
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and not game_over:

            # The snake cannot immediately move in the opposite direction
            if (
                event.key == pygame.K_RIGHT
                and direction != [-grid_size, 0]
            ):
                direction = [grid_size, 0]

            elif (
                event.key == pygame.K_LEFT
                and direction != [grid_size, 0]
            ):
                direction = [-grid_size, 0]

            elif (
                event.key == pygame.K_UP
                and direction != [0, grid_size]
            ):
                direction = [0, -grid_size]

            elif (
                event.key == pygame.K_DOWN
                and direction != [0, -grid_size]
            ):
                direction = [0, grid_size]

    # Clear the previous frame
    screen.fill(background_color)

    # Draw the walls
    draw_walls()

    if not game_over:

        # Generate or draw the food
        make_food()

        # Move the snake
        move_snake()

        # Check whether the snake crashed
        if check_collision():
            game_over = True

        # Change level and speed when needed
        update_level()

    else:
        # Keep drawing the snake and food after losing
        make_food()

        # Display the Game Over message
        game_over_render = game_over_font.render(
            "GAME OVER",
            True,
            (255, 0, 0)
        )

        game_over_rect = game_over_render.get_rect(
            center=(size[0] // 2, size[1] // 2)
        )

        screen.blit(game_over_render, game_over_rect)

    # Draw the snake
    draw_snake()

    # Display score
    score_render = score_font.render(
        "Score: " + str(score),
        True,
        text_color
    )
    screen.blit(score_render, (45, 5))

    # Display level
    level_render = score_font.render(
        "Level: " + str(level),
        True,
        text_color
    )
    screen.blit(level_render, (180, 5))

    # Display current speed
    speed_render = score_font.render(
        "Speed: " + str(speed),
        True,
        text_color
    )
    screen.blit(speed_render, (300, 5))

    # Update the screen
    pygame.display.flip()

    # Control the game speed
    clock.tick(speed)

# Close Pygame
pygame.quit()