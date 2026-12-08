"""SHADOW STRIKER: Rise of the Warriors
Central settings and configuration constants.
"""
import os

# ----------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(PROJECT_ROOT, "assets")
SAVE_DIR = os.path.join(PROJECT_ROOT, "saves")
SAVE_FILE = os.path.join(SAVE_DIR, "progress.json")

# ----------------------------------------------------------------------
# Display
# ----------------------------------------------------------------------
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "SHADOW STRIKER: Rise of the Warriors"

# ----------------------------------------------------------------------
# Stage / arena
# ----------------------------------------------------------------------
GROUND_Y = 560          # baseline of the floor
ARENA_LEFT = 80
ARENA_RIGHT = 1200
STAGE_WIDTH = 1400      # wider than screen for camera panning
MATCH_TIME = 99          # seconds; 99 = untimed

# ----------------------------------------------------------------------
# Palette (Shadow Fight style dark palette)
# ----------------------------------------------------------------------
C_BLACK = (10, 10, 14)
C_DARK = (22, 22, 30)
C_DARKGREY = (44, 44, 54)
C_GREY = (90, 90, 100)
C_WHITE = (235, 235, 240)
C_RED = (200, 40, 40)
C_GREEN = (50, 190, 90)
C_DKRED = (120, 20, 20)
C_BLUE = (60, 120, 220)
C_GOLD = (230, 190, 60)
C_PURPLE = (150, 80, 220)
C_SHADOWBLUE = (70, 110, 190)
C_ENERGY = (90, 160, 255)
C_AWAKENED = (170, 60, 230)
C_GREEN = (50, 190, 90)

def lerp(a, b, t):
    return a + (b - a) * t
