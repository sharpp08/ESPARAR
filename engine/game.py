"""Game engine: application loop, scene management, and shared services."""
import pygame

import settings as S


class Game:
    """Top-level controller: owns display, clock, scenes, and shared state."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.scene = None
        self.audio = None      # set up by engine/audio.AudioManager
        self.stats = None      # progression.stats.PlayerStats (or None)
        self.settings = {"master_volume": 80, "music_volume": 60, "sfx_volume": 80}

    def set_scene(self, scene, *args, **kwargs):
        self.scene = scene(self, *args, **kwargs)

    def run(self):
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000.0
            dt = min(dt, 1 / 30.0)  # clamp for stability
            self.scene.handle_events()
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()
        pygame.quit()
