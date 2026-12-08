"""Small reusable Pygame user-interface helpers."""

import pygame


WHITE = (245, 245, 245)
BLACK = (20, 20, 20)
LIGHT_BLUE = (82, 160, 255)
DARK_BLUE = (36, 75, 130)
GRAY = (80, 86, 96)


def draw_text(surface, text, font, color, center=None, topleft=None):
    """Draw text using either a center or top-left position."""
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    if center is not None:
        rect.center = center
    elif topleft is not None:
        rect.topleft = topleft
    surface.blit(image, rect)
    return rect


def draw_panel(surface, rect, color=(18, 24, 34), alpha=225, radius=16):
    """Draw a translucent rounded panel."""
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill((0, 0, 0, 0))
    pygame.draw.rect(panel, (*color, alpha), panel.get_rect(), border_radius=radius)
    surface.blit(panel, rect.topleft)


class Button:
    """A keyboard/mouse-friendly menu button."""

    def __init__(self, x, y, width, height, text):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surface, font, selected=False):
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        color = LIGHT_BLUE if hovered or selected else DARK_BLUE
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=10)
        draw_text(surface, self.text, font, WHITE, center=self.rect.center)


class TextInput:
    """Simple text input used for the username screen."""

    def __init__(self, rect, max_length=12):
        self.rect = pygame.Rect(rect)
        self.text = ""
        self.max_length = max_length
        self.active = True

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if event.type != pygame.KEYDOWN or not self.active:
            return None
        if event.key == pygame.K_RETURN:
            return self.text.strip() or "Player"
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.unicode.isprintable() and len(self.text) < self.max_length:
            self.text += event.unicode
        return None

    def draw(self, surface, font):
        border = LIGHT_BLUE if self.active else GRAY
        pygame.draw.rect(surface, (245, 245, 245), self.rect, border_radius=8)
        pygame.draw.rect(surface, border, self.rect, 3, border_radius=8)
        shown = self.text or "Type your name"
        color = BLACK if self.text else (130, 130, 130)
        draw_text(surface, shown, font, color, topleft=(self.rect.x + 12, self.rect.y + 10))
