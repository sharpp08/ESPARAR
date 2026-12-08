"""AI-controlled enemy fighter."""
import settings as S
from fighters.fighter_base import FighterBase
from ai.behavior import AIController
from combat.weapons import Weapon
from fighters.abilities import make_ability


ENEMY_TYPES = {
    "thug": dict(hp=60, speed=0.9, personality="aggressive", level_mod=0,
                 name="Shadow Thug"),
    "kunoichi": dict(hp=55, speed=1.15, personality="fast", level_mod=0,
                    name="Kunoichi"),
    "spearman": dict(hp=70, speed=0.95, personality="balanced", weapon="spear",
                    level_mod=0, name="Spearman"),
    "bruiser": dict(hp=95, speed=0.8, personality="heavy", level_mod=1,
                   name="Brute"),
    "monk": dict(hp=75, speed=1.0, personality="defensive", level_mod=0,
                name="Wayward Monk"),
}


class Enemy(FighterBase):
    def __init__(self, x, enemy_type="thug", stats_level=1, weapon_key=None,
                 abilities=None):
        info = ENEMY_TYPES.get(enemy_type, ENEMY_TYPES["thug"])
        hp = info["hp"] + (stats_level - 1) * 6
        wkey = weapon_key or info.get("weapon", "fists")
        super().__init__(x, hp=hp, facing=-1,
                          weapon=Weapon(wkey, 0),
                          palette={}, scale=0.95 + 0.05 * info.get("speed", 1.0),
                          name=info["name"])
        self.sprite_kind = "enemy"
        self.enemy_type = enemy_type
        self.personality = info["personality"]
        self._speed_mult = info["speed"]
        if abilities:
            for k in abilities:
                self.abilities[k] = make_ability(k, self)
        self.controller = None

    def _speed(self, running):
        return super()._speed(running) * self._speed_mult

    def setup_controller(self, target, difficulty, is_boss=False, boss_phase=1):
        self.controller = AIController(
            self, target, difficulty, self.personality,
            is_boss=is_boss, boss_phase=boss_phase)

    def update(self, dt, match, keys=None):
        if self.controller is None:
            return
        self.controller.think(dt, match)
        self.update_state_timers(dt)
        if self.state == "jump" and self.vy >= 0:
            self.start_state("fall")
        self.update_physics(dt)
        self.end_attack_if_done()
        self.combo.decay(dt)

    def opponent_of(self, other):
        return None
