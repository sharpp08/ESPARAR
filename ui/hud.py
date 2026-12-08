"""Clean in-match HUD with readable status panels and working mouse controls."""
import pygame

import settings as S
from engine import renderer as R
from fighters.abilities import ability_info


ABILITY_ORDER = ("teleport", "slash", "awakening", "explosion")
ACTION_ORDER = ("LIGHT", "HEAVY", "DASH", "BLOCK")


class HUD:
    def __init__(self, match):
        self.m = match
        self.ability_rects = {}
        self.action_rects = {}
        self.hovered = None

    def _panel(self, surf, rect, fill=(12, 14, 22, 205), border=(105, 112, 132, 150)):
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(layer, fill, layer.get_rect(), border_radius=9)
        pygame.draw.rect(layer, border, layer.get_rect(), 1, border_radius=9)
        surf.blit(layer, rect.topleft)

    def _play_ui(self):
        audio = getattr(self.m.game, "audio", None)
        if audio:
            audio.play("ui")

    def _use_action(self, action):
        p = self.m.player
        if action == "LIGHT":
            p._light_attack(self.m)
        elif action == "HEAVY":
            if p.weapon and p.weapon.key != "fists":
                p.weapon_attack("heavy")
            else:
                p.begin_attack("heavy_kick")
            self.m.game.audio.play("swing")
        elif action == "DASH":
            if p.can_act() and p.state not in ("attack", "dodge"):
                p.vx = p.facing * -420
                p.start_state("dodge")
                p.invuln = 0.3
        elif action == "BLOCK":
            p.blocking_held = not p.blocking_held
            if p.blocking_held and p.can_act():
                p.start_state("block")
                p.vx = 0.0
            elif not p.blocking_held and p.state == "block":
                p.start_state("idle")

    def _use_ability(self, key):
        ability = self.m.player.abilities.get(key)
        if ability and ability.cast(self.m):
            self._play_ui()

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = None
            for key, rect in self.action_rects.items():
                if rect.collidepoint(event.pos):
                    self.hovered = ("action", key)
                    break
            if self.hovered is None:
                for key, rect in self.ability_rects.items():
                    if rect.collidepoint(event.pos):
                        self.hovered = ("ability", key)
                        break
            return False
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False

        for action, rect in self.action_rects.items():
            if rect.collidepoint(event.pos):
                self._use_action(action)
                self._play_ui()
                return True
        for key, rect in self.ability_rects.items():
            if rect.collidepoint(event.pos):
                self._use_ability(key)
                return True
        return False

    def draw(self, surf, audio=None):
        self.action_rects.clear()
        self.ability_rects.clear()
        self._draw_status(surf)
        self._draw_timer(surf)
        self._draw_combat_feedback(surf)
        self._draw_abilities(surf)
        self._draw_actions(surf)

    def _draw_status(self, surf):
        m = self.m
        p, e = m.player, m.enemy
        left = pygame.Rect(28, 22, 350, 76)
        right = pygame.Rect(S.SCREEN_WIDTH - 378, 22, 350, 76)
        self._panel(surf, left)
        self._panel(surf, right)

        R.text(surf, "PLAYER", 12, left.x + 14, left.y + 8, S.C_GREY)
        R.text(surf, "%d / %d" % (max(0, int(p.hp)), p.max_hp), 12,
               left.right - 14, left.y + 8, S.C_WHITE, align="right")
        R.bar(surf, left.x + 14, left.y + 29, left.w - 28, 13,
              p.hp / max(1, p.max_hp),
              S.C_GREEN if p.hp / max(1, p.max_hp) > 0.3 else S.C_RED,
              bg=(35, 27, 32), border=(75, 78, 90))
        R.text(surf, "ENERGY", 10, left.x + 14, left.y + 49, S.C_GREY)
        R.bar(surf, left.x + 78, left.y + 51, left.w - 92, 8,
              p.energy / max(1, p.max_energy), S.C_ENERGY,
              bg=(28, 31, 43), border=(65, 72, 92))

        if e:
            R.text(surf, e.name.upper() if e.name else "OPPONENT", 12,
                   right.x + 14, right.y + 8, S.C_GREY)
            R.text(surf, "%d / %d" % (max(0, int(e.hp)), e.max_hp), 12,
                   right.right - 14, right.y + 8, S.C_WHITE, align="right")
            R.bar(surf, right.x + 14, right.y + 29, right.w - 28, 13,
                  e.hp / max(1, e.max_hp), S.C_RED,
                  bg=(35, 27, 32), border=(75, 78, 90), right_align=True)
            R.text(surf, "ENERGY", 10, right.x + 14, right.y + 49, S.C_GREY)
            R.bar(surf, right.x + 78, right.y + 51, right.w - 92, 8,
                  e.energy / max(1, e.max_energy), S.C_PURPLE,
                  bg=(28, 31, 43), border=(65, 72, 92), right_align=True)

        if e and e.is_boss:
            self._draw_boss_bar(surf, e)

    def _draw_boss_bar(self, surf, enemy):
        x = S.SCREEN_WIDTH // 2 - 190
        y = 104
        R.text(surf, enemy.name.upper(), 12, S.SCREEN_WIDTH // 2, y - 5,
               S.C_GOLD, align="center")
        R.bar(surf, x, y + 14, 380, 10, enemy.hp / max(1, enemy.max_hp),
              S.C_DKRED, bg=(35, 27, 32), border=(125, 95, 55))
        for phase in (getattr(enemy, "_phase2", None),
                      getattr(enemy, "_phase3", None)):
            if phase is not None:
                px = x + int(380 * phase)
                pygame.draw.line(surf, S.C_WHITE, (px, y + 12), (px, y + 26), 1)

    def _draw_timer(self, surf):
        if self.m.time >= 99:
            return
        value = "%02d" % max(0, int(self.m.time))
        R.text(surf, value, 26, S.SCREEN_WIDTH // 2, 37,
               S.C_RED if self.m.time <= 10 else S.C_WHITE, align="center")

    def _draw_combat_feedback(self, surf):
        m = self.m
        if m.player.combo.active:
            R.text(surf, "%d HIT COMBO" % m.player.combo.count, 20,
                   42, 122, S.C_GOLD)
        if m.enemy and m.enemy.combo.active:
            R.text(surf, "%d HIT COMBO" % m.enemy.combo.count, 16,
                   S.SCREEN_WIDTH - 42, 122, S.C_RED, align="right")
        if m.msg_timer > 0 and m.msg:
            R.text(surf, m.msg, 19, S.SCREEN_WIDTH // 2, 142,
                   S.C_GOLD, align="center")

    def _draw_abilities(self, surf):
        p = self.m.player
        x0, y, size, gap = 28, S.SCREEN_HEIGHT - 88, 54, 8
        self._panel(surf, pygame.Rect(x0 - 8, y - 8,
                                     4 * size + 3 * gap + 16, size + 36),
                    fill=(10, 12, 19, 190))
        R.text(surf, "ABILITIES", 9, x0, y - 3, S.C_GREY)
        key_names = tuple(pygame.key.name(p.KEYS[key]).upper()
                          for key in ("a1", "a2", "a3", "a4"))
        short_names = ("TELE", "SLASH", "AWAK", "BLAST")
        for i, key in enumerate(ABILITY_ORDER):
            rect = pygame.Rect(x0 + i * (size + gap), y + 12, size, size)
            self.ability_rects[key] = rect
            ability = p.abilities.get(key)
            info = ability_info(key)
            available = ability is not None
            ready = available and ability.ready()
            hovered = self.hovered == ("ability", key)
            border = S.C_ENERGY if ready else (S.C_GOLD if hovered else S.C_DARKGREY)
            fill = (24, 34, 52, 235) if ready else (18, 20, 28, 225)
            self._panel(surf, rect, fill=fill, border=(*border, 230))
            if available:
                R.text(surf, key_names[i], 17, rect.centerx, rect.y + 9,
                       S.C_WHITE, align="center")
                R.text(surf, str(info.cost), 9, rect.right - 5, rect.bottom - 11,
                       S.C_GOLD, align="right")
                if ability.cd_remaining > 0:
                    frac = min(1.0, ability.cd_remaining / max(0.01, info.cooldown))
                    cover = pygame.Surface((size, int(size * frac)), pygame.SRCALPHA)
                    cover.fill((0, 0, 0, 145))
                    surf.blit(cover, (rect.x, rect.y))
                    R.text(surf, "%.1f" % ability.cd_remaining, 9,
                           rect.centerx, rect.centery, S.C_WHITE, align="center")
                elif p.energy < info.cost:
                    R.text(surf, "LOW", 9, rect.centerx, rect.bottom - 12,
                           S.C_RED, align="center")
            else:
                R.text(surf, "LOCK", 9, rect.centerx, rect.centery,
                       S.C_GREY, align="center")
            R.text(surf, short_names[i], 8, rect.centerx,
                   rect.bottom + 3, S.C_GREY, align="center")

    def _draw_actions(self, surf):
        p = self.m.player
        labels = (
            ("LIGHT", pygame.key.name(p.KEYS["light"]).upper()),
            ("HEAVY", pygame.key.name(p.KEYS["heavy"]).upper()),
            ("DASH", pygame.key.name(p.KEYS["dash"]).upper()),
            ("BLOCK", pygame.key.name(p.KEYS["block"]).upper()),
        )
        width, height, gap = 88, 42, 8
        total = len(labels) * width + (len(labels) - 1) * gap
        x0 = S.SCREEN_WIDTH - total - 28
        y = S.SCREEN_HEIGHT - height - 24
        self._panel(surf, pygame.Rect(x0 - 8, y - 8, total + 16, height + 16),
                    fill=(10, 12, 19, 190))
        for i, (label, key_hint) in enumerate(labels):
            rect = pygame.Rect(x0 + i * (width + gap), y, width, height)
            self.action_rects[label] = rect
            hovered = self.hovered == ("action", label)
            active = label == "BLOCK" and p.blocking_held
            fill = (58, 52, 30, 235) if active else (
                (47, 51, 66, 245) if hovered else (23, 26, 36, 230))
            border = S.C_GOLD if active or hovered else (85, 92, 110)
            pygame.draw.rect(surf, fill, rect, border_radius=7)
            pygame.draw.rect(surf, border, rect, 1, border_radius=7)
            R.text(surf, label, 11, rect.centerx, rect.y + 7,
                   S.C_WHITE, align="center")
            R.text(surf, "[%s]" % key_hint, 10, rect.centerx, rect.y + 23,
                   S.C_GOLD, align="center")
