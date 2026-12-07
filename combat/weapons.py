"""Weapon definitions, unlock costs, and equipment data."""

# name -> properties used for display, damage scaling, and animation
WEAPONS = {
    "fists": {
        "name": "Bare Fists",
        "unlock_level": 1, "cost": 0,
        "desc": "Balanced strikes. No special effects.",
        "color": (180, 180, 190),
    },
    "katana": {
        "name": "Katana",
        "unlock_level": 2, "cost": 150,
        "desc": "Balanced speed and damage. Classic blade.",
        "color": (150, 200, 255),
    },
    "dual_blades": {
        "name": "Dual Blades",
        "unlock_level": 4, "cost": 400,
        "desc": "Very fast attacks. Great for long combos.",
        "color": (190, 160, 255),
    },
    "heavy_sword": {
        "name": "Heavy Sword",
        "unlock_level": 6, "cost": 700,
        "desc": "Slow, devastating strikes with heavy knockback.",
        "color": (255, 200, 120),
    },
    "spear": {
        "name": "Spear",
        "unlock_level": 5, "cost": 550,
        "desc": "Longest melee reach. Punishes greedy opponents.",
        "color": (170, 230, 170),
    },
    "gauntlets": {
        "name": "Gauntlets",
        "unlock_level": 7, "cost": 900,
        "desc": "Devastating close-range punches.",
        "color": (255, 150, 90),
    },
    "shadow_blade": {
        "name": "Shadow Blade",
        "unlock_level": 9, "cost": 1500,
        "desc": "Life drain on light hits; hex on heavy hits.",
        "color": (140, 90, 255),
    },
}

WEAPON_ORDER = ["fists", "katana", "dual_blades", "spear", "heavy_sword",
                "gauntlets", "shadow_blade"]


class Weapon:
    __slots__ = ("key", "upgrade")

    def __init__(self, key="fists", upgrade=0):
        self.key = key
        self.upgrade = upgrade

    @property
    def info(self):
        return WEAPONS[self.key]
