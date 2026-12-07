"""Boss fighters: unique styles, multi-phase combat, and special moves."""
import settings as S
from fighters.enemy import Enemy, ENEMY_TYPES
from combat.weapons import Weapon
from fighters.abilities import make_ability


class Boss(Enemy):
    """A boss reuses enemy AI with tuned difficulty + phase scaling."""
    BOSSES = {
        "iron_fist": dict(etype="bruiser", hp=260, name="Iron Fist",
                          phase2=0.66, phase3=0.33, abilities=["awakening"]),
        "shadow_duelist": dict(etype="kunoichi", hp=220, name="Shadow Duelist",
                               weapon="katana", phase2=0.66, phase3=0.33,
                               abilities=["teleport", "slash"]),
        "temple_guardian": dict(etype="monk", hp=300, name="Temple Guardian",
                                 weapon="spear", phase2=0.6, phase3=0.25,
                                 abilities=["explosion", "slash"]),
        "final_shadow": dict(etype="bruiser", hp=420, name="The Final Shadow",
                              weapon="shadow_blade", scale=1.3,
                              phase2=0.6, phase3=0.3,
                              abilities=["teleport", "slash", "awakening", "explosion"]),
    }

    def __init__(self, x, boss_key="iron_fist", stats_level=1):
        info = self.BOSSES[boss_key]
        self.boss_key = boss_key
        base = ENEMY_TYPES[info["etype"]]
        scale = info.get("scale", 1.15)
        super().__init__(x, info["etype"], weapon_key=info.get("weapon", "fists"))
        self.hp = float(info["hp"] + (stats_level - 1) * 15)
        self.max_hp = self.hp
        self.name = info["name"]
        self.scale = scale
        self.is_boss = True
        for k in info.get("abilities", []):
            self.abilities[k] = make_ability(k, self)
        self.phase = 1
        self._phase2 = info["phase2"]
        self._phase3 = info["phase3"]

    def check_phase(self):
        frac = self.hp / self.max_hp
        if frac <= self._phase3 and self.phase < 3:
            self.phase = 3
        elif frac <= self._phase2 and self.phase < 2:
            self.phase = 2

    def update(self, dt, match, keys=None):
        self.check_phase()
        if self.controller:
            self.controller.boss_phase = self.phase
        super().update(dt, match, keys)
