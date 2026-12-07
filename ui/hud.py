"""In-match HUD: health bars, energy, abilities, timer, combo counter."""
import pygame

import settings as S
from engine import renderer as R
from fighters.abilities import ability_info
from combat.attacks import COMBO_CHAIN


class HUD:
    def __init__(self, match):
        self.m = match

    def draw(self, surf, audio=None):
        m = self.m
        self._bars(surf)
        self._abilities(surf, audio)
        self._timer(surf)
        self._combo(surf)
        self._messages(surf)

    # ------------------------------------------------------------------
    def _bars(self, surf):
        m = self.m
        p, e = m.player, m.enemy
        W, H = S.SCREEN_WIDTH, S.SCREEN_HEIGHT
        # player bar (left, fills right-to-left when damaged)
        R.bar(surf, 60, 40, 420, 26, p.hp / p.max_hp, S.C_GREEN
              if p.hp / p.max_hp > 0.3 else S.C_RED, right_align=False)
        # energy below
        R.bar(surf, 60, 72, 240, 10, p.energy / p.max_energy, S.C_ENERGY)
        # enemy bar (right, mirrored)
        if e:
            R.bar(surf, W - 480, 40, 420, 26, e.hp / e.max_hp, S.C_RED,
                  right_align=True)
            R.bar(surf, W - 300, 72, 240, 10, e.energy / e.max_energy,
                  S.C_PURPLE, right_align=True)
            name = e.name if e.name else "ENEMY"
            R.text(surf, name, 14, W - 480, 14, S.C_GREY, align="left")
        if e and e.is_boss:
            self._boss_bar(surf, e)

    def _boss_bar(self, surf, e):
        m = self.m
        W = S.SCREEN_WIDTH
        R.text(surf, e.name.upper(), 22, W // 2, 30, S.C_GOLD, align="center")
        R.bar(surf, W // 2 - 200, 52, 400, 14, e.hp / e.max_hp, S.C_DKRED)
        # phase markers
        for frac in (e._phase2, e._phase3):
            x = W // 2 - 200 + int(400 * frac)
            pygame.draw.line(surf, S.C_WHITE, (x, 52), (x, 66), 1)

    def _abilities(self, surf, audio=None):
        m = self.m
        p = m.player
        x = 60
        y = S.SCREEN_HEIGHT - 70
        labels = {"a1": "U", "a2": "I", "a3": "O", "a4": "P"}
        for key in ("a1", "a2", "a3", "a4"):
            abkey = ["teleport", "slash", "awakening", "explosion"][
                list(labels).index(key)]
            ab = p.abilities.get(abkey)
            info = ability_info(abkey)
            size = 48
            pygame.draw.rect(surf, S.C_DARK, (x, y, size, size), border_radius=6)
            if ab is None:
                pygame.draw.rect(surf, S.C_DARKGREY, (x, y, size, size), 1, border_radius=6)
                R.text(surf, "?", 18, x + size // 2, y + size // 2, S.C_GREY, align="center")
            else:
                col = S.C_ENERGY if ab.ready() else S.C_DARKGREY
                pygame.draw.rect(surf, col, (x, y, size, size), 2, border_radius=6)
                R.text(surf, info.key[:1].upper(), 16, x + size // 2, y + size // 2 - 4,
                       S.C_WHITE, align="center")
                R.text(surf, info.cost.__str__(), 10, x + size - 10, y + 4, S.C_GOLD,
                       align="left")
                if ab.cd_remaining > 0:
                    frac = ab.cd_remaining / info.cooldown
                    pygame.draw.rect(surf, (0, 0, 0, 0), (x, y, size, size))
                    sh = pygame.Surface((size, int(size * frac)), pygame.SRCALPHA)
                    sh.fill((0, 0, 0, 140))
                    surf.blit(sh, (x, y))
                R.text(surf, labels[key], 11, x + size + 8, y + 14, S.C_GREY,
                       align="left")
            x += 58

    def _timer(self, surf):
        m = self.m
        if m.time >= 99:
            return
        R.text(surf, "%d" % int(m.time), 28, S.SCREEN_WIDTH // 2, 20,
               S.C_WHITE, align="center")

    def _combo(self, surf):
        m = self.m
        p = m.player
        if p.combo.active:
            R.text(surf, "%d HITS" % p.combo.count, 24, 100, 130, S.C_GOLD,
                   align="left")
        e = m.enemy
        if e and e.combo.active:
            R.text(surf, "%d HITS" % e.combo.count, 18, S.SCREEN_WIDTH - 100, 130,
                   S.C_RED, align="right")

    def _messages(self, surf):
        m = self.m
        if m.msg_timer > 0 and m.msg:
            R.text(surf, m.msg, 20, S.SCREEN_WIDTH // 2, 90, S.C_GOLD,
                   align="center")
