"""Shared UI widgets and base screens."""
import pygame

import settings as S
from engine import renderer as R


class Button:
    def __init__(self, x, y, w, h, label, action, key_hint=None, small=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label = label
        self.action = action
        self.key_hint = key_hint
        self.small = small
        self.hovered = False

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)

    def contains(self, pos):
        return self.rect.collidepoint(pos)

    def draw(self, surf):
        size = 20 if not self.small else 16
        f = R.font(size)
        label = self.label + ("   [" + self.key_hint + "]" if self.key_hint else "")
        img = f.render(label, True, S.C_WHITE)
        text_w = img.get_width()
        self.w = text_w + 26
        self.x = max(0, min(self.x, S.SCREEN_WIDTH - self.w - 8))
        color = S.C_DARK if not self.hovered else S.C_DARKGREY
        if self.hovered:
            color = S.C_GREY
        pygame.draw.rect(surf, color, self.rect, border_radius=6)
        pygame.draw.rect(surf, S.C_GOLD if self.hovered else S.C_GREY,
                         self.rect, 1, border_radius=6)
        surf.blit(img, (self.x + 13, self.y + (self.h - img.get_height()) // 2))

    def handle(self, event, mouse_pos):
        self.hovered = self.contains(mouse_pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 \
                and self.contains(event.pos):
            self.action()
            return True
        return False

    def keyboard_nav(self, focused):
        return self


class Menu:
    """A list of vertical buttons centered on screen."""

    def __init__(self, title, items, small=False):
        self.title = title
        self.items = items  # list of (label, action, key_hint)
        self.buttons = []
        # rebuild() clamps the current focus, so initialize it first.
        self.focus = 0
        self.rebuild()

    def rebuild(self):
        self.buttons = []
        x = S.SCREEN_WIDTH // 2 - 210
        y = 210
        for i, (label, action, hint) in enumerate(self.items):
            b = Button(x, y, 420, 42, label, action, hint, small=False)
            self.buttons.append(b)
            y += 50
        self.focus = max(0, min(self.focus, len(self.buttons) - 1))

    def handle_events(self, events, mouse_pos):
        for b in self.buttons:
            b.hovered = False
        for ev in events:
            if ev.type == pygame.MOUSEMOTION:
                for b in self.buttons:
                    b.hovered = b.contains(ev.pos)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for b in self.buttons:
                    if b.contains(ev.pos):
                        b.action()
                        return True
        return False

    def keyboard(self, key):
        if not self.buttons:
            return False
        if key == pygame.K_UP:
            self.focus = (self.focus - 1) % len(self.buttons)
            self._play("ui_move")
            return True
        if key == pygame.K_DOWN:
            self.focus = (self.focus + 1) % len(self.buttons)
            self._play("ui_move")
            return True
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            self.buttons[self.focus].action()
            self._play("ui")
            return True
        if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self._play("ui_back")
        return False

    def _play(self, name):
        a = getattr(getattr(self, "audio", None), "play", None)
        if a:
            a(name)

    def draw(self, surf, audio=None):
        self.audio = audio
        f = R.font(42)
        img = f.render(self.title, True, S.C_GOLD)
        surf.blit(img, img.get_rect(center=(S.SCREEN_WIDTH // 2, 120)))
        pygame.draw.line(surf, S.C_GREY, (S.SCREEN_WIDTH // 2 - 160, 155),
                         (S.SCREEN_WIDTH // 2 + 160, 155), 2)
        for i, b in enumerate(self.buttons):
            b.hovered = b.hovered or i == self.focus
            b.draw(surf)


class Screen:
    """Base scene screen. Scenes implement handle_events/update/draw."""

    def __init__(self, game):
        self.game = game
        self.done = False

    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.game.running = False
