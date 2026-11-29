import pygame
import random

# Start Pygame
pygame.init()

# Window settings
size = (900, 600)
screen = pygame.display.set_mode(size)
pygame.display.set_caption("Snake Game")

clock = pygame.time.Clock()

# Grid settings
grid_size = 30

# Colors
background_color = (0, 0, 0)
snake_color = (0, 80, 255)
wall_color = (100, 100, 100)
text_color = (255, 255, 0)

# Fonts
score_font = pygame.font.Font(None, 30)
game_over_font = pygame.font.Font(None, 70)

# Snake starting position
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

# Food can have a weight of 1, 2 or 3
food_weight = 1
food_color = (255, 0, 0)

# Food disappears after 5 seconds
food_lifetime = 5000
food_spawn_time = 0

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

    # Calculate the new head position
    x = snake[0][0] + direction[0]
    y = snake[0][1] + direction[1]

    new_pos = [x, y]

    # Add a new head
    snake.insert(0, new_pos)

    # Check whether the snake ate the food
    if new_pos == food_pos:
        food_eaten = True

        # Heavier food gives more points
        score += food_weight * 10

        foods_count += 1
    else:
        # Remove the tail if food was not eaten
        snake.pop()


def make_food():
    """Generate food that is not on a wall or the snake."""

    global food_eaten
    global food_pos
    global food_weight
    global food_color
    global food_spawn_time

    current_time = pygame.time.get_ticks()

    # Check whether the food has existed for more than 5 seconds
    if (
        not food_eaten
        and current_time - food_spawn_time >= food_lifetime
    ):
        food_eaten = True

    # Create new food when food is eaten or its timer finishes
    if food_eaten:

        # All positions that are not walls or snake segments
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

        # Select a random position
        food_pos = random.choice(potential_places)

        # Select a random food weight
        food_weight = random.choice([1, 2, 3])

        # Give each food weight a different color
        if food_weight == 1:
            food_color = (255, 0, 0)       # Red
        elif food_weight == 2:
            food_color = (255, 165, 0)     # Orange
        else:
            food_color = (255, 0, 255)     # Purple

        # Remember when this food appeared
        food_spawn_time = current_time
        food_eaten = False

    # Heavier food is slightly bigger
    food_size = 12 + food_weight * 5

    # Center the food inside its grid cell
    food_x = food_pos[0] + (grid_size - food_size) // 2
    food_y = food_pos[1] + (grid_size - food_size) // 2

    # Draw the food
    pygame.draw.rect(
        screen,
        food_color,
        pygame.Rect(
            food_x,
            food_y,
            food_size,
            food_size
        )
    )


def check_collision():
    """Check wall and snake-body collisions."""

    head_x = snake[0][0]
    head_y = snake[0][1]

    # Check the left and right walls
    if head_x < grid_size or head_x >= size[0] - grid_size:
        return True

    # Check the top and bottom walls
    if head_y < grid_size or head_y >= size[1] - grid_size:
        return True

    # Check whether the head touched the body
    if snake[0] in snake[1:]:
        return True

    return False


def update_level():
    """Increase the level after every three foods."""

    global level, speed

    level = foods_count // 3 + 1

    # Increase speed by 2 for each level
    speed = 5 + (level - 1) * 2


# Main game loop
running = True

while running:

    # Check events
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and not game_over:

            # Prevent the snake from moving directly backwards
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

        # Generate, time and draw the food
        make_food()

        # Move the snake
        move_snake()

        # Check whether the snake crashed
        if check_collision():
            game_over = True

        # Update the level and speed
        update_level()

    else:
        # Display Game Over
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
    screen.blit(level_render, (170, 5))

    # Display the current food weight
    weight_render = score_font.render(
        "Food weight: " + str(food_weight),
        True,
        text_color
    )
    screen.blit(weight_render, (280, 5))

    # Calculate the food's remaining time
    if not game_over:
        elapsed_time = pygame.time.get_ticks() - food_spawn_time
        remaining_time = max(0, food_lifetime - elapsed_time) / 1000

        timer_render = score_font.render(
            "Timer: " + str(round(remaining_time, 1)),
            True,
            text_color
        )
        screen.blit(timer_render, (470, 5))

    # Update the display
    pygame.display.flip()

    # Control the snake's speed
    clock.tick(speed)

# Close Pygame
pygame.quit()