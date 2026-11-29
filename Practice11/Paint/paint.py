from datetime import datetime
from pathlib import Path

import pygame

from tools import (
    BLACK,
    DARK_GRAY,
    LIGHT_GRAY,
    TOOLBAR_HEIGHT,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    clear_canvas,
    draw_button,
    draw_shape,
    flood_fill,
    random_color,
    spray,
)


pygame.init()

screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Paint Application")

canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT - TOOLBAR_HEIGHT))
canvas.fill(WHITE)

font = pygame.font.Font(None, 20)
text_font = pygame.font.SysFont("Arial", 30)
clock = pygame.time.Clock()

# All saved pictures go into the same folder.
save_folder = Path(__file__).parent / "saves"
save_folder.mkdir(exist_ok=True)

# Drawing-tool buttons
pencil_button = pygame.Rect(10, 8, 75, 35)
line_button = pygame.Rect(90, 8, 65, 35)
rectangle_button = pygame.Rect(160, 8, 95, 35)
circle_button = pygame.Rect(260, 8, 70, 35)
square_button = pygame.Rect(335, 8, 75, 35)
right_triangle_button = pygame.Rect(415, 8, 100, 35)
equilateral_button = pygame.Rect(520, 8, 100, 35)
rhombus_button = pygame.Rect(625, 8, 85, 35)
eraser_button = pygame.Rect(715, 8, 75, 35)
fill_button = pygame.Rect(795, 8, 65, 35)
text_button = pygame.Rect(865, 8, 65, 35)
clear_button = pygame.Rect(935, 8, 70, 35)
spray_button = pygame.Rect(1010, 8, 75, 35)

# Brush-size buttons
small_button = pygame.Rect(10, 55, 80, 35)
medium_button = pygame.Rect(95, 55, 90, 35)
large_button = pygame.Rect(190, 55, 80, 35)

# Color-selection buttons
color_buttons = [
    (pygame.Rect(310, 55, 35, 35), BLACK),
    (pygame.Rect(350, 55, 35, 35), (255, 0, 0)),
    (pygame.Rect(390, 55, 35, 35), (0, 180, 0)),
    (pygame.Rect(430, 55, 35, 35), (0, 100, 255)),
    (pygame.Rect(470, 55, 35, 35), (255, 220, 0)),
    (pygame.Rect(510, 55, 35, 35), (160, 50, 200)),
    (pygame.Rect(550, 55, 35, 35), (255, 120, 0)),
    (pygame.Rect(590, 55, 35, 35), (255, 100, 180)),
]

tool_buttons = [
    (pencil_button, "pencil"),
    (line_button, "line"),
    (rectangle_button, "rectangle"),
    (circle_button, "circle"),
    (square_button, "square"),
    (right_triangle_button, "right_triangle"),
    (equilateral_button, "equilateral_triangle"),
    (rhombus_button, "rhombus"),
    (eraser_button, "eraser"),
    (fill_button, "fill"),
    (text_button, "text"),
    (spray_button, "spray"),
]

tool_labels = {
    "pencil": "Pencil",
    "line": "Line",
    "rectangle": "Rectangle",
    "circle": "Circle",
    "square": "Square",
    "right_triangle": "Right Tri.",
    "equilateral_triangle": "Equil. Tri.",
    "rhombus": "Rhombus",
    "eraser": "Eraser",
    "fill": "Fill",
    "text": "Text",
    "spray": "Spray",
}

shape_tools = (
    "line",
    "rectangle",
    "circle",
    "square",
    "right_triangle",
    "equilateral_triangle",
    "rhombus",
)

current_tool = "pencil"
current_color = BLACK
brush_size = 2

drawing = False
start_position = None
previous_position = None

text_active = False
text_position = None
text_input = ""

symmetry = False
status_message = "Ctrl+S: Save   Ctrl+O: Load   Y: Symmetry"


def mirror(position):
    """Return the matching position on the other side of the canvas."""
    x, y = position
    return canvas.get_width() - 1 - x, y


def draw_freehand_dot(position, color):
    """Draw the first dot for the pencil or eraser."""
    radius = max(1, brush_size // 2)
    pygame.draw.circle(canvas, color, position, radius)

    if symmetry:
        pygame.draw.circle(canvas, color, mirror(position), radius)


def draw_freehand_line(old_position, new_position, color):
    """Draw a continuous pencil or eraser line."""
    pygame.draw.line(
        canvas, color, old_position, new_position, brush_size
    )

    if symmetry:
        pygame.draw.line(
            canvas,
            color,
            mirror(old_position),
            mirror(new_position),
            brush_size,
        )


def use_spray(position):
    """Spray at the mouse and, when enabled, at its mirrored position."""
    spray(canvas, position, current_color, brush_size * 3)

    if symmetry:
        spray(canvas, mirror(position), current_color, brush_size * 3)


done = False

while not done:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            done = True

        elif event.type == pygame.KEYDOWN:
            # Save the canvas with Ctrl+S.
            if event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = save_folder / f"painting_{timestamp}.png"
                pygame.image.save(canvas, str(filename))
                status_message = "Saved: " + filename.name

            # Load the most recently saved picture with Ctrl+O.
            elif event.key == pygame.K_o and event.mod & pygame.KMOD_CTRL:
                png_files = list(save_folder.glob("*.png"))

                if png_files:
                    latest_file = max(
                        png_files, key=lambda file: file.stat().st_mtime
                    )
                    loaded_image = pygame.image.load(str(latest_file)).convert()

                    if loaded_image.get_size() != canvas.get_size():
                        loaded_image = pygame.transform.scale(
                            loaded_image, canvas.get_size()
                        )

                    canvas.blit(loaded_image, (0, 0))
                    status_message = "Loaded: " + latest_file.name
                else:
                    status_message = "No saved PNG files found"

            # Type text after clicking the canvas with the Text tool.
            elif text_active:
                if event.key == pygame.K_RETURN:
                    if text_input:
                        permanent_text = text_font.render(
                            text_input, True, current_color
                        )
                        canvas.blit(permanent_text, text_position)

                    text_active = False
                    text_position = None
                    text_input = ""
                    status_message = "Text added"

                elif event.key == pygame.K_ESCAPE:
                    text_active = False
                    text_position = None
                    text_input = ""
                    status_message = "Text cancelled"

                elif event.key == pygame.K_BACKSPACE:
                    text_input = text_input[:-1]

                elif event.unicode.isprintable():
                    text_input += event.unicode

            # Other keyboard shortcuts
            elif event.key == pygame.K_r:
                current_color = random_color()
                status_message = "Random color selected"

            elif event.key == pygame.K_c:
                clear_canvas(canvas)
                status_message = "Canvas cleared"

            elif event.key == pygame.K_y:
                symmetry = not symmetry
                status_message = (
                    "Symmetry ON" if symmetry else "Symmetry OFF"
                )

            elif event.key == pygame.K_1:
                brush_size = 2

            elif event.key == pygame.K_2:
                brush_size = 5

            elif event.key == pygame.K_3:
                brush_size = 10

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            button_clicked = False

            # Select a drawing tool.
            for button, tool_name in tool_buttons:
                if button.collidepoint(event.pos):
                    current_tool = tool_name
                    text_active = False
                    text_input = ""
                    button_clicked = True

            # Clear the canvas.
            if clear_button.collidepoint(event.pos):
                clear_canvas(canvas)
                text_active = False
                text_input = ""
                status_message = "Canvas cleared"
                button_clicked = True

            # Select a brush size.
            if small_button.collidepoint(event.pos):
                brush_size = 2
                button_clicked = True
            elif medium_button.collidepoint(event.pos):
                brush_size = 5
                button_clicked = True
            elif large_button.collidepoint(event.pos):
                brush_size = 10
                button_clicked = True

            # Select a color.
            for button, color in color_buttons:
                if button.collidepoint(event.pos):
                    current_color = color
                    button_clicked = True

            # Use the selected tool inside the canvas.
            if not button_clicked and event.pos[1] >= TOOLBAR_HEIGHT:
                canvas_position = (
                    event.pos[0],
                    event.pos[1] - TOOLBAR_HEIGHT,
                )

                if current_tool == "fill":
                    flood_fill(canvas, canvas_position, current_color)
                    status_message = "Area filled"

                elif current_tool == "text":
                    text_active = True
                    text_position = canvas_position
                    text_input = ""
                    status_message = "Type text, then press Enter"

                else:
                    # Pencil, eraser, spray and shapes all begin here.
                    drawing = True
                    start_position = canvas_position
                    previous_position = canvas_position

                    if current_tool == "pencil":
                        draw_freehand_dot(canvas_position, current_color)

                    elif current_tool == "eraser":
                        draw_freehand_dot(canvas_position, WHITE)

                    elif current_tool == "spray":
                        # The old code used current_position before it existed.
                        # Starting with canvas_position fixes the spray bug.
                        use_spray(canvas_position)

        elif event.type == pygame.MOUSEMOTION and drawing:
            if event.pos[1] >= TOOLBAR_HEIGHT:
                current_position = (
                    event.pos[0],
                    event.pos[1] - TOOLBAR_HEIGHT,
                )

                if current_tool == "pencil":
                    draw_freehand_line(
                        previous_position, current_position, current_color
                    )
                    previous_position = current_position

                elif current_tool == "eraser":
                    draw_freehand_line(
                        previous_position, current_position, WHITE
                    )
                    previous_position = current_position

                elif current_tool == "spray":
                    use_spray(current_position)
                    previous_position = current_position

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if drawing:
                if event.pos[1] >= TOOLBAR_HEIGHT:
                    end_position = (
                        event.pos[0],
                        event.pos[1] - TOOLBAR_HEIGHT,
                    )

                    if current_tool in shape_tools:
                        draw_shape(
                            canvas,
                            current_tool,
                            start_position,
                            end_position,
                            current_color,
                            brush_size,
                        )

                drawing = False
                start_position = None
                previous_position = None

    # Draw the canvas and toolbar.
    screen.fill(LIGHT_GRAY)
    screen.blit(canvas, (0, TOOLBAR_HEIGHT))

    # Show a temporary preview while a shape is being dragged.
    if drawing and current_tool in shape_tools:
        mouse_position = pygame.mouse.get_pos()

        if mouse_position[1] >= TOOLBAR_HEIGHT:
            screen_start = (
                start_position[0],
                start_position[1] + TOOLBAR_HEIGHT,
            )
            draw_shape(
                screen,
                current_tool,
                screen_start,
                mouse_position,
                current_color,
                brush_size,
            )

    # Show text before it is permanently placed.
    if text_active and text_position is not None:
        preview_text = text_font.render(
            text_input + "|", True, current_color
        )
        screen.blit(
            preview_text,
            (text_position[0], text_position[1] + TOOLBAR_HEIGHT),
        )

    # Draw tool buttons.
    for button, tool_name in tool_buttons:
        draw_button(
            screen,
            button,
            tool_labels[tool_name],
            font,
            current_tool == tool_name,
        )

    draw_button(screen, clear_button, "Clear", font)

    # Draw brush-size buttons.
    draw_button(
        screen, small_button, "Small (1)", font, brush_size == 2
    )
    draw_button(
        screen, medium_button, "Medium (2)", font, brush_size == 5
    )
    draw_button(
        screen, large_button, "Large (3)", font, brush_size == 10
    )

    # Draw color-selection buttons.
    for button, color in color_buttons:
        pygame.draw.rect(screen, color, button)

        if color == current_color:
            border_color = WHITE
            border_width = 4
        else:
            border_color = DARK_GRAY
            border_width = 2

        pygame.draw.rect(screen, border_color, button, border_width)

    status_surface = font.render(status_message, True, BLACK)
    screen.blit(status_surface, (650, 64))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
