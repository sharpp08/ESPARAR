"""Battle scene: runs a Match, draws stage + fighters + HUD, handles
pause and end-of-match transitions."""
import random

import pygame

import settings as S
from combat.match import Match
from ui.hud import HUD
from fighters import stickman
from engine import renderer as R
from fighters.boss import Boss
from ui.framework import Button


def make_background(stage_id):
    key = stage_id % 4
    g = pygame.Surface((S.STAGE_WIDTH, S.SCREEN_HEIGHT))
    palettes = [
        ((24, 22, 34), (44, 40, 60), "dojo"),
        ((20, 28, 40), (40, 56, 80), "temple"),
        ((30, 24, 24), (56, 40, 40), "arena"),
        ((18, 22, 38), (36, 44, 70), "mountain"),
    ]
    base, accent, kind = palettes[key]
    g.fill(base)
    mx = random.randint(200, S.STAGE_WIDTH - 200)
    pygame.draw.circle(g, (200, 200, 220), (mx, 130), 40)
    pygame.draw.circle(g, base, (mx + 14, 120), 34)
    for i in range(8):
        x = i * 200 + random.randint(-60, 60)
        h = random.randint(120, 300)
        w = random.randint(60, 140)
        pygame.draw.rect(g, accent, (x, S.GROUND_Y - h, w, h))
    if kind == "dojo":
        for i in range(5):
            x = 120 + i * 280
            pygame.draw.rect(g, (18, 18, 26), (x, S.GROUND_Y - 320, 26, 320))
            pygame.draw.ellipse(g, (30, 28, 44), (x - 70, S.GROUND_Y - 360, 170, 80))
    elif kind == "temple":
        for i in range(4):
            x = 150 + i * 330
            pygame.draw.polygon(g, (14, 14, 22),
                                [(x, S.GROUND_Y), (x + 90, S.GROUND_Y - 260),
                                 (x + 180, S.GROUND_Y)])
    elif kind == "arena":
        for i in range(6):
            x = 100 + i * 220
            pygame.draw.rect(g, (20, 16, 18), (x, S.GROUND_Y - 200, 40, 200))
    else:
        pts = [(0, S.GROUND_Y)]
        for i in range(12):
            pts.append((i * 120, S.GROUND_Y - random.randint(60, 260)))
        pts.append((S.STAGE_WIDTH, S.GROUND_Y))
        pygame.draw.polygon(g, (14, 16, 28), pts)
    pygame.draw.rect(g, (12, 12, 16), (0, S.GROUND_Y, S.STAGE_WIDTH,
                                        S.SCREEN_HEIGHT - S.GROUND_Y))
    pygame.draw.line(g, (70, 70, 90), (0, S.GROUND_Y), (S.STAGE_WIDTH, S.GROUND_Y), 2)
    for i in range(0, S.STAGE_WIDTH, 90):
        pygame.draw.line(g, (34, 34, 44), (i, S.GROUND_Y + 4),
                         (i + 60, S.SCREEN_HEIGHT), 1)
    # Ambient particles are updated in-place by BattleScreen.update(),
    # so each particle must be mutable rather than a tuple.
    ambient = [[random.uniform(0, S.STAGE_WIDTH),
                random.uniform(0, S.GROUND_Y - 40), random.uniform(4, 9)]
               for _ in range(40)]
    return g, ambient


class BattleScreen:
    """A full battle + result flow scene."""

    def __init__(self, game, mode="versus", stage_id=0, difficulty="normal"):
        self.game = game
        self.mode = mode
        self.stage_id = stage_id
        self.difficulty = difficulty
        self.match = Match(game, mode, stage_id, difficulty, stats=game.stats)
        self.hud = HUD(self.match)
        self.bg_surf, self.ambient = make_background(stage_id)
        self.show_result = False
        self._result = None
        self._rewards = (0, 0)
        self.end_timer = 0.0
        self.pause_settings = False
        cx = S.SCREEN_WIDTH // 2
        self.pause_buttons = [
            Button(cx - 110, 330, 220, 42, "RESUME", self._resume),
            Button(cx - 110, 382, 220, 42, "RESTART", self._restart),
            Button(cx - 110, 434, 220, 42, "SETTINGS", self._open_pause_settings),
            Button(cx - 110, 486, 220, 42, "MAIN MENU", self._finish),
        ]
        self.result_button = Button(cx - 125, 540, 250, 44, "CONTINUE", self._finish)

    def _resume(self):
        self.match.state = "fight"
        self.pause_settings = False

    def _open_pause_settings(self):
        self.pause_settings = True

    def _adjust_pause_volume(self, key, delta):
        values = self.game.stats.data["settings"]
        values[key] = max(0, min(100, values[key] + delta))
        self.game.stats.save()
        if self.game.audio:
            self.game.audio.set_volumes(values["master_volume"],
                                        values["music_volume"],
                                        values["sfx_volume"])

    def _pause_volume_controls(self):
        rows = []
        for i, key in enumerate(("master_volume", "music_volume", "sfx_volume")):
            y = 340 + i * 58
            rows.append((pygame.Rect(S.SCREEN_WIDTH // 2 - 170, y, 42, 34), key, -5))
            rows.append((pygame.Rect(S.SCREEN_WIDTH // 2 + 128, y, 42, 34), key, 5))
        return rows


    # ------------------------------------------------------------------
    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.game.running = False
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if self.show_result:
                        self._finish()
                    elif self.match.state == "paused":
                        if self.pause_settings:
                            self.pause_settings = False
                        else:
                            self._resume()
                    elif self.match.state == "fight":
                        self.match.state = "paused"
                elif ev.key == pygame.K_r and self.match.state == "paused":
                    self._restart()
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE) and self.show_result:
                    self._finish()
            if self.show_result and ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                self.result_button.handle(ev, getattr(ev, "pos", pygame.mouse.get_pos()))
            elif self.match.state == "fight" and not self.show_result:
                self.hud.handle_event(ev)
            elif self.match.state == "paused" and ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                if self.pause_settings:
                    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                        for rect, key, delta in self._pause_volume_controls():
                            if rect.collidepoint(ev.pos):
                                self._adjust_pause_volume(key, delta)
                                break
                else:
                    for button in self.pause_buttons:
                        if button.handle(ev, getattr(ev, "pos", pygame.mouse.get_pos())):
                            break

    def _restart(self):
        m = self.match
        newm = Match(self.game, m.mode, m.stage_id, m.diff_name,
                     stats=self.game.stats)
        self.match.__dict__.update(newm.__dict__)
        self.hud = HUD(self.match)
        self.show_result = False
        self.pause_settings = False
        self.bg_surf, self.ambient = make_background(self.stage_id)

    def _finish(self):
        # Return through the game's scene manager; Game exposes set_scene(),
        # not set_menu(). Campaign progress is already saved when the result
        # screen is first entered in update(), so do not advance it twice.
        from ui.main_menu import MainMenu
        self.game.set_scene(MainMenu)

    # ------------------------------------------------------------------
    def update(self, dt):
        m = self.match
        if not self.show_result:
            m.update(dt)
            if m.state == "over":
                self.show_result = True
                self._result = m.result
                self._rewards = m.post_victory_rewards() if m.result == "win" else (0, 0)
                if self.mode == "story" and m.result == "win":
                    self.game.stats.advance_campaign(self.stage_id + 1)
                    self.game.stats.save()
                self.end_timer = 0.8
        else:
            self.end_timer -= dt
        for p in self.ambient:
            p[0] += 4 * dt
            if p[0] > S.STAGE_WIDTH:
                p[0] = 0
                p[1] = random.uniform(0, S.GROUND_Y - 40)

    def draw(self, screen):
        m = self.match
        cam_x, cam_y = m.camera.sx, m.camera.sy
        screen.blit(self.bg_surf, (-cam_x, -cam_y))
        for p in self.ambient:
            pygame.draw.circle(screen, (120, 120, 160),
                               (int(p[0] - cam_x), int(p[1] - cam_y)), 2)
        for f in ([m.enemy, m.player] if m.enemy else [m.player]):
            if f:
                stickman.draw_fighter(screen, f, cam_x, cam_y)
        m.fx.draw(screen, cam_x, cam_y)
        self.hud.draw(screen, self.game.audio)
        if m.state == "paused":
            self._draw_pause(screen)
        if self.show_result and self.end_timer <= 0:
            self._draw_result(screen)

    def _draw_pause(self, screen):
        overlay = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        R.text(screen, "PAUSED", 40, S.SCREEN_WIDTH // 2, 245, S.C_GOLD, align="center")
        if self.pause_settings:
            values = self.game.stats.data["settings"]
            R.text(screen, "AUDIO SETTINGS", 22, S.SCREEN_WIDTH // 2, 295,
                   S.C_WHITE, align="center")
            for rect, key, delta in self._pause_volume_controls():
                pygame.draw.rect(screen, S.C_DARK, rect, border_radius=5)
                pygame.draw.rect(screen, S.C_GOLD, rect, 1, border_radius=5)
                R.text(screen, "-" if delta < 0 else "+", 16, rect.centerx,
                       rect.centery, S.C_WHITE, align="center")
                if delta < 0:
                    R.text(screen, "%s  %d%%" % (key.split("_")[0].upper(),
                           values[key]), 14, rect.right + 12, rect.centery,
                           S.C_WHITE, align="left")
            R.text(screen, "Click +/- to adjust  |  ESC back", 14,
                   S.SCREEN_WIDTH // 2, 545, S.C_GREY, align="center")
        else:
            for button in self.pause_buttons:
                button.draw(screen)
            R.text(screen, "ESC resume", 13, S.SCREEN_WIDTH // 2, 550,
                   S.C_GREY, align="center")

    def _draw_result(self, screen):
        m = self.match
        overlay = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))
        win = self._result == "win"
        col = S.C_GOLD if win else S.C_RED
        R.text(screen, m.announcer, 56, S.SCREEN_WIDTH // 2, 240, col, align="center")
        y = 320
        if win:
            R.text(screen, "+%d XP      +%d coins" % self._rewards, 20,
                   S.SCREEN_WIDTH // 2, y, S.C_WHITE, align="center")
            y += 34
            R.text(screen, "Best combo: %d" % m.max_combo_seen, 18,
                   S.SCREEN_WIDTH // 2, y, S.C_GREY, align="center")
            y += 30
            if self.mode == "story":
                R.text(screen, "Story progress saved.", 16,
                       S.SCREEN_WIDTH // 2, y, S.C_GREY, align="center")
            if self.mode == "boss_rush" and self.stage_id >= 3:
                R.text(screen, "ALL BOSSES DEFEATED!", 24,
                       S.SCREEN_WIDTH // 2, y + 30, S.C_GOLD, align="center")
        else:
            R.text(screen, "Better luck next time.", 18, S.SCREEN_WIDTH // 2, y,
                   S.C_GREY, align="center")
        self.result_button.draw(screen)
        R.text(screen, "ENTER / CLICK TO CONTINUE", 12, S.SCREEN_WIDTH // 2, 600,
               S.C_GREY, align="center")
