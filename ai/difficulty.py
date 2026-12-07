"""AI difficulty profiles. Difficulty changes reaction time, aggression,
defense, and accuracy -- not health."""
import random

from ai.behavior import PERSONALITY_PROFILES


class Difficulty:
    def __init__(self, name="normal"):
        table = {
            "easy":   dict(reaction=(0.45, 0.75), aggression=0.35, defense=0.30,
                          accuracy=0.55, spacing=1.15, special_cd_mult=2.0),
            "normal": dict(reaction=(0.28, 0.45), aggression=0.55, defense=0.45,
                          accuracy=0.75, spacing=1.0, special_cd_mult=1.4),
            "hard":   dict(reaction=(0.16, 0.30), aggression=0.72, defense=0.62,
                          accuracy=0.90, spacing=0.9, special_cd_mult=1.0),
            "expert": dict(reaction=(0.08, 0.18), aggression=0.88, defense=0.75,
                          accuracy=0.97, spacing=0.8, special_cd_mult=0.8),
        }
        d = table.get(name, table["normal"])
        self.name = name
        self.reaction = d["reaction"]
        self.aggression = d["aggression"]
        self.defense = d["defense"]
        self.accuracy = d["accuracy"]
        self.spacing = d["spacing"]
        self.special_cd_mult = d["special_cd_mult"]


def roll_range(rng, pair):
    return rng.uniform(*pair)
