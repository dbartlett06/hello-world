import pygame

TEXT = (255, 255, 255)
MUTED = (150, 150, 150)
LINE = (255, 255, 255)
ACTIVE = (0, 150, 250)


def get_font():
    if not pygame.font.get_init():
        pygame.font.init()
    return pygame.font.Font(None, 28)


import pygame

class InputField:
    def __init__(self, x, y, width, label, icon=None, password=False, icon_offset=0):
        self.x = x
        self.y = y
        self.width = width
        self.label = label
        self.password = password
        self.icon = icon
        self.icon_offset = icon_offset

        self.text = ""
        self.active = False
        self.click_box = pygame.Rect(x, y - 25, width, 35)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.click_box.collidepoint(event.pos)

        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key not in (pygame.K_RETURN, pygame.K_TAB):
                if event.unicode.isprintable() and len(self.text) < 25:
                    self.text += event.unicode

    def draw(self, screen):
        font = get_font()

        # label / placeholder
        if self.text == "":
            label_img = font.render(self.label, True, MUTED)
            screen.blit(label_img, (self.x, self.y - 18))

        # underline
        color = ACTIVE if self.active else LINE
        pygame.draw.line(
            screen,
            color,
            (self.x, self.y),
            (self.x + self.width, self.y),
            2
        )

        # icon
        if self.icon:
            icon_padding = 3
            icon_x = self.x + self.width - self.icon.get_width() - icon_padding
            icon_y = self.y - self.icon.get_height() // 2 + self.icon_offset
            screen.blit(self.icon, (icon_x, icon_y))

        # user text
        shown = "*" * len(self.text) if self.password else self.text
        text_img = font.render(shown, True, TEXT)
        screen.blit(text_img, (self.x, self.y - 18))

class Button:
    def __init__(self, x, y, width, height, text):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.bg_color = (200, 200, 200)
        self.text_color = (0, 0, 0)

    def draw(self, screen, font):
        mouse_pos = pygame.mouse.get_pos()

    # colors
        base_color = (0, 0, 0)  
        border_color = (255, 255, 255)   
        hover_border = (180, 180, 180)   

    # hover effect
        if self.rect.collidepoint(mouse_pos):
            border_color = hover_border

    # draw rounded rectangle (filled background)
        pygame.draw.rect(screen, base_color, self.rect, border_radius=10)

    # draw border
        pygame.draw.rect(screen, border_color, self.rect, width=2, border_radius=10)

    # draw text
        text_surface = font.render(self.text, True, (255, 255, 255))
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

class PixelButton:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text

        self.font = pygame.font.Font(None, 24)

    def draw(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        hovered = self.rect.collidepoint(mouse_pos)

        outer_color = (70, 70, 70) if not hovered else (40, 40, 40)
        inner_color = (235, 235, 235)
        text_color = (20, 30, 70)

        pygame.draw.rect(screen, outer_color, self.rect, border_radius=8)

        inner_rect = self.rect.inflate(-4, -4)
        pygame.draw.rect(screen, inner_color, inner_rect, border_radius=8)

        text_surf = self.font.render(self.text, True, text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )
        #return action