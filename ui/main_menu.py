"""Main menu and sub-menus: play modes, equipment, abilities, upgrades,
settings, and stats."""
import pygame

import settings as S
from ui.framework import Menu, Button
from engine import renderer as R
from combat.weapons import WEAPONS, WEAPON_ORDER
from fighters.abilities import ability_keys, ability_info
from progression.save_manager import level_progress


class MainMenu:
    """Top-level hub scene."""

    def __init__(self, game):
        self.game = game
        self.stats = game.stats
        self.audio = game.audio
        self.sub = None
        self.menu = None
        self.difficulty = "normal"
        self._equip_buttons = []
        self._ability_buttons = []
        self._back_button = Button(24, S.SCREEN_HEIGHT - 62, 150, 38, "BACK", self._back, small=True)
        self._build_menu()

    def _build_menu(self):
        self.menu = Menu("SHADOW STRIKER", [
            ("STORY MODE", lambda: self._goto("story"), "ENTER"),
            ("SURVIVAL MODE", lambda: self._goto("survival"), ""),
            ("BOSS RUSH", lambda: self._goto("boss_rush"), ""),
            ("VERSUS (vs AI)", lambda: self._goto("versus"), ""),
            ("EQUIPMENT", lambda: self._goto("equipment"), ""),
            ("ABILITIES", lambda: self._goto("abilities"), ""),
            ("UPGRADES & STATS", lambda: self._goto("upgrades"), ""),
            ("SETTINGS", lambda: self._goto("settings"), ""),
            ("EXIT", self._quit, ""),
        ])

    def _goto(self, where):
        self.audio.play("ui")
        if where in ("story", "survival", "boss_rush", "versus"):
            self._start_battle(where)
        else:
            self.sub = where
            self.audio.play("ui_move")

    def _quit(self):
        self.game.running = False

    def _back(self):
        self.audio.play("ui_back")
        self.sub = None
        self._build_menu()

    def _unlock_ability(self, key, required_level):
        if key in self.stats.unlocked_abilities:
            self.audio.play("ui")
            return
        if self.stats.level >= required_level:
            self.stats.unlock_ability(key)
            self.stats.save()
            self.audio.play("levelup")
        else:
            self.audio.play("ui_back")

    def _set_volume_from_click(self, key, mouse_x):
        value = int(max(0, min(1, (mouse_x - 420) / 200.0)) * 100)
        self.stats.data["settings"][key] = value
        self.stats.save()
        if self.game.audio:
            s = self.stats.data["settings"]
            self.game.audio.set_volumes(s["master_volume"], s["music_volume"],
                                        s["sfx_volume"])

    def _start_battle(self, mode):
        stage = self.stats.campaign_stage if mode == "story" else 0
        from ui.battle import BattleScreen
        self.game.set_scene(BattleScreen, mode=mode, stage_id=stage,
                            difficulty=self.difficulty)

    # ------------------------------------------------------------------
    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.game.running = False
            if self.sub:
                self._sub_events(ev)
            else:
                if ev.type == pygame.KEYDOWN and ev.key != pygame.K_ESCAPE:
                    self.menu.keyboard(ev.key)
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self.game.running = False
                elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                    self.menu.handle_events([ev], ev.pos)

    def _sub_events(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.audio.play("ui_back")
                self.sub = None
                self._build_menu()
                return
            if self.sub == "equipment" and ev.key in (pygame.K_1, pygame.K_2,
                                                       pygame.K_3, pygame.K_4,
                                                       pygame.K_5, pygame.K_6,
                                                       pygame.K_7):
                self._equip(ev.key - pygame.K_1)
            if self.sub == "settings" and ev.key in (pygame.K_UP, pygame.K_DOWN,
                                                     pygame.K_LEFT, pygame.K_RIGHT,
                                                     pygame.K_w, pygame.K_s,
                                                     pygame.K_a, pygame.K_d):
                self._adjust_setting(ev.key)
        if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            pos = getattr(ev, "pos", pygame.mouse.get_pos())
            if self._back_button.handle(ev, pos):
                return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if self.sub == "equipment":
                    for i, button in enumerate(self._equip_buttons):
                        if button.contains(pos):
                            self._equip(i)
                            return
                elif self.sub == "abilities":
                    for button in self._ability_buttons:
                        if button.contains(pos):
                            button.action()
                            return
                elif self.sub == "settings":
                    for i, key in enumerate(("master_volume", "music_volume", "sfx_volume")):
                        if pygame.Rect(420, 144 + i * 46, 200, 18).collidepoint(pos):
                            self._set_volume_from_click(key, pos[0])
                            self.audio.play("ui")
                            return

    def _equip(self, idx):
        if idx >= len(WEAPON_ORDER):
            return
        key = WEAPON_ORDER[idx]
        if key in self.stats.weapons_unlocked:
            self.stats.set_weapon(key)
            self.stats.save()
            self.audio.play("levelup")
        else:
            info = WEAPONS[key]
            if self.stats.level >= info["unlock_level"]:
                if self.stats.unlock_weapon(key, info["cost"]):
                    self.stats.set_weapon(key)
                    self.stats.save()
                    self.audio.play("levelup")
            else:
                self.audio.play("ui_back")

    def _adjust_setting(self, key):
        s = self.stats.data["settings"]
        step = 10
        if key in (pygame.K_UP, pygame.K_w):
            s["master_volume"] = min(100, s["master_volume"] + step)
        elif key in (pygame.K_DOWN, pygame.K_s):
            s["master_volume"] = max(0, s["master_volume"] - step)
        elif key in (pygame.K_LEFT, pygame.K_a):
            s["music_volume"] = max(0, s["music_volume"] - step)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            s["music_volume"] = min(100, s["music_volume"] + step)
        self.stats.save()
        if self.game.audio:
            self.game.audio.set_volumes(s["master_volume"], s["music_volume"],
                                        s["sfx_volume"])
        self.audio.play("ui")

    # ------------------------------------------------------------------
    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill(S.C_BLACK)
        self._draw_decor(screen)
        if not self.sub:
            self.menu.draw(screen, self.audio)
            self._draw_footer(screen)
            return
        if self.sub == "equipment":
            self._draw_equipment(screen)
        elif self.sub == "abilities":
            self._draw_abilities(screen)
        elif self.sub == "upgrades":
            self._draw_upgrades(screen)
        elif self.sub == "settings":
            self._draw_settings(screen)
        self._back_button.draw(screen)

    def _draw_footer(self, screen):
        R.text(screen,
               "Move A/D  Run SHIFT  Jump W  Crouch S  Light L  Heavy K  "
               "Dash J  Block ;   Abilities U I O P",
               13, S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT - 28, S.C_DARKGREY,
               align="center")

    def _draw_decor(self, screen):
        vig = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(40):
            pygame.draw.rect(vig, (0, 0, 0, int(i * 1.5)),
                             (i, i, S.SCREEN_WIDTH - i * 2, S.SCREEN_HEIGHT - i * 2))
        screen.blit(vig, (0, 0))
        R.text(screen, "LV %d   Coins %d" % (self.stats.level, self.stats.coins),
               16, S.SCREEN_WIDTH - 16, 16, S.C_GOLD, align="right")

    # ------------------------------------------------------------------
    def _draw_equipment(self, screen):
        R.text(screen, "EQUIPMENT", 34, S.SCREEN_WIDTH // 2, 70, S.C_GOLD, align="center")
        x0 = 100
        y0 = 140
        self._equip_buttons = []
        for i, key in enumerate(WEAPON_ORDER):
            info = WEAPONS[key]
            unlocked = key in self.stats.weapons_unlocked
            equipped = self.stats.data["equipped_weapon"] == key
            col = S.C_GREY if not unlocked else (S.C_GOLD if equipped else S.C_WHITE)
            t1 = R.font(18).render("%d. %s" % (i + 1, info["name"]), True, col)
            if not unlocked:
                sub = "LOCKED - reach LV %d" % info["unlock_level"]
            elif equipped:
                sub = "EQUIPPED"
            else:
                sub = "%s  -  %d coins" % (info["desc"][:30], info["cost"])
            t2 = R.font(12).render(sub, True, S.C_GREY)
            w = min(500, max(t1.get_width(), t2.get_width()) + 50)
            rect = pygame.Rect(x0, y0 + i * 62, w, 50)
            pygame.draw.rect(screen, S.C_DARK, rect, border_radius=6)
            pygame.draw.rect(screen, S.C_GOLD if equipped else S.C_DARKGREY,
                             rect, 2 if equipped else 1, border_radius=6)
            screen.blit(t1, (rect.x + 14, rect.y + 8))
            screen.blit(t2, (rect.x + 14, rect.y + 28))
            pygame.draw.rect(screen, info["color"],
                             (rect.x + rect.w - 22, rect.y + 12, 8, 24))
            self._equip_buttons.append(
                Button(rect.x, rect.y, rect.w, rect.h, "",
                       lambda i=i: self._equip(i)))
        R.text(screen, "Press number keys to unlock/equip.  ESC back.", 14,
               S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT - 30, S.C_GREY, align="center")

    def _draw_abilities(self, screen):
        R.text(screen, "ABILITIES", 34, S.SCREEN_WIDTH // 2, 70, S.C_GOLD,
               align="center")
        y = 145
        self._ability_buttons = []
        for i, key in enumerate(ability_keys()):
            info = ability_info(key)
            unlocked = key in self.stats.unlocked_abilities
            col = S.C_GREY if not unlocked else S.C_WHITE
            label = "%s  -  %d energy, %.1fs CD" % (info.name, info.cost, info.cooldown)
            card = pygame.Rect(140, y - 8, 650, 66)
            pygame.draw.rect(screen, S.C_DARK, card, border_radius=6)
            pygame.draw.rect(screen, S.C_GOLD if unlocked else S.C_DARKGREY, card, 1, border_radius=6)
            R.text(screen, label, 18, 160, y, col, align="left")
            R.text(screen, info.desc, 13, 160, y + 24, S.C_GREY, align="left")
            status = "UNLOCKED" if unlocked else "CLICK TO UNLOCK  |  LV %d" % (i + 1)
            R.text(screen, status, 12, 760, y + 18,
                   S.C_GOLD if unlocked else S.C_ENERGY, align="right")
            self._ability_buttons.append(Button(card.x, card.y, card.w, card.h, "",
                lambda k=key, level=i + 1: self._unlock_ability(k, level)))
            y += 76

    def _draw_upgrades(self, screen):
        R.text(screen, "UPGRADES & STATS", 34, S.SCREEN_WIDTH // 2, 70, S.C_GOLD,
               align="center")
        s = self.stats
        cur, _, need = s.xp, 0, 0
        from progression.save_manager import xp_in_level
        cur, lvl, need = xp_in_level(s.xp)
        R.bar(screen, 200, 130, 400, 14, cur / need, S.C_ENERGY)
        R.text(screen, "Level %d   (%d / %d XP)" % (s.level, cur, need), 16,
               200, 110, S.C_WHITE, align="left")
        R.text(screen, "Coins: %d" % s.coins, 16, 200, 160, S.C_GOLD, align="left")
        R.text(screen, "Equipped: %s" % WEAPONS[s.data["equipped_weapon"]]["name"],
               16, 200, 185, S.C_WHITE, align="left")
        st = s.data["stats"]
        y = 240
        for ln in ("Matches: %d" % st.get("matches", 0),
                   "Wins: %d   Losses: %d" % (st.get("wins", 0), st.get("losses", 0)),
                   "Kills: %d   Bosses defeated: %d" %
                   (st.get("kills", 0), st.get("bosses_defeated", 0)),
                   "Max combo: %d" % st.get("max_combo", 0),
                   "Story progress: stage %d / 8" % s.campaign_stage):
            R.text(screen, ln, 16, 200, y, S.C_GREY, align="left")
            y += 26
        R.text(screen, "ESC back", 14, S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT - 30,
               S.C_GREY, align="center")

    def _draw_settings(self, screen):
        R.text(screen, "SETTINGS", 34, S.SCREEN_WIDTH // 2, 70, S.C_GOLD,
               align="center")
        s = self.stats.data["settings"]
        y = 150
        for label, key in (("MASTER VOLUME", "master_volume"),
                           ("MUSIC VOLUME", "music_volume"),
                           ("SFX VOLUME", "sfx_volume")):
            val = s[key]
            R.text(screen, label, 18, 200, y, S.C_WHITE, align="left")
            pygame.draw.rect(screen, S.C_DARKGREY, (420, y - 6, 200, 18), border_radius=5)
            R.bar(screen, 420, y - 6, 200, 18, val / 100.0, S.C_ENERGY)
            R.text(screen, "%d%%" % val, 16, 640, y, S.C_GREY, align="left")
            R.text(screen, "CLICK BAR TO ADJUST", 10, 520, y + 20, S.C_DARKGREY, align="center")
            y += 46


