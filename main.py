"""SHADOW STRIKER: Rise of the Warriors -- entry point."""
import os
import sys

# keep project root importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

import settings as S
from engine.game import Game
from engine.audio import AudioManager
from progression.player_stats import PlayerStats
from ui.main_menu import MainMenu
from ui.battle import BattleScreen


def bootstrap(game):
    """Load save data, audio, and settings into the Game object."""
    game.stats = PlayerStats()
    game.settings = game.stats.data["settings"]
    game.audio = AudioManager()
    game.audio.set_volumes(game.settings["master_volume"],
                           game.settings["music_volume"],
                           game.settings["sfx_volume"])
    game.set_scene(MainMenu)


class BattleSceneAdapter:
    """Adapter so Game.set_scene can hand off a BattleScreen subclass."""
    pass


def main():
    game = Game()
    bootstrap(game)
    # re-bind set_scene for battle transitions
    def set_scene(scene, *args, **kwargs):
        game.scene = scene(game, *args, **kwargs)
    game.set_scene = set_scene
    game.set_scene(MainMenu)
    game.run()


if __name__ == "__main__":
    main()
