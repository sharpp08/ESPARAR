"""Special abilities: energy-based active moves.
Each ability implements a uniform interface so new ones can be registered
in ABILITIES without touching the fighter code."""
import math

import settings as S
from combat.attacks import weapon_base


class Ability:
    key = ""
    name = ""
    cost = 0
    cooldown = 0.0
    desc = ""

    def __init__(self, fighter):
        self.fighter = fighter
        self.cd_remaining = 0.0

    def ready(self):
        return self.cd_remaining <= 0.0 and self.fighter.energy >= self.cost

    def update(self, dt):
        if self.cd_remaining > 0:
            self.cd_remaining -= dt

    def cast(self, match):
        """Returns True if the ability was consumed."""
        if not self.ready():
            return False
        self.fighter.energy -= self.cost
        self.cd_remaining = self.cooldown
        self.execute(match)
        return True

    def execute(self, match):
        raise NotImplementedError


class ShadowTeleport(Ability):
    key = "teleport"
    name = "Shadow Teleport"
    cost = 25
    cooldown = 4.0
    desc = "Vanish into smoke and strike from behind the enemy."

    def execute(self, match):
        f = self.fighter
        target = match.opponent_of(f)
        audio = match.game.audio
        match.fx.particles.emit(f.x, f.y - 40, 30, (40, 40, 55),
                                speed=(20, 70), life=(0.4, 0.8), size=(3, 7))
        audio.play("teleport")
        if target:
            behind = target.x - target.facing * 90
            f.x = max(S.ARENA_LEFT, min(S.ARENA_RIGHT, behind))
        else:
            f.x = max(S.ARENA_LEFT, min(S.ARENA_RIGHT, f.x + f.facing * -180))
        f.airborne = False
        f.y = S.GROUND_Y
        f.vy = 0.0
        f.state = "dodge"
        f.state_time = 0.0
        f.dodge_dir = 0
        match.fx.particles.emit(f.x, f.y - 40, 26, S.C_SHADOWBLUE,
                                speed=(30, 90), life=(0.3, 0.6), size=(2, 6))
        match.fx.shockwave(f.x, f.y - 40, 90, S.C_SHADOWBLUE, 0.4)
        f.ability_followup = "light_punch"
        f.followup_timer = 0.35
        match.camera.shake(5, 0.2)


class ShadowSlash(Ability):
    key = "slash"
    name = "Shadow Slash"
    cost = 35
    cooldown = 3.0
    desc = "Hurl a shadow energy wave at the enemy."

    def execute(self, match):
        f = self.fighter
        match.fx.projectiles.append(
            match.effects_projectile_class(
                f.x + f.facing * 40, f.y - 70, f.facing * 520, f,
                damage=18 + f.level * 2, kind="slash"))
        match.fx.impact_flash(f.x + f.facing * 40, f.y - 70, 24, S.C_ENERGY, 0.15)
        match.fx.particles.emit(f.x + f.facing * 30, f.y - 70, 18, S.C_ENERGY,
                                speed=(40, 120), life=(0.3, 0.5), size=(2, 5))
        match.game.audio.play("slash_cast")
        f.state = "attack"
        f.attack_key = "heavy_punch"
        f.state_time = 0.0
        f.attack_data = dict(weapon_base(f.weapon.key, "light"))
        f.attack_data["active"] = 0.12
        f.attack_data["startup"] = 0.12
        f.attack_data["recovery"] = 0.18
        f.hit_landed = False


class DarkAwakening(Ability):
    key = "awakening"
    name = "Dark Awakening"
    cost = 50
    cooldown = 12.0
    desc = "Unleash dark power: +50% damage, faster attacks and movement."

    def execute(self, match):
        f = self.fighter
        f.awakened = True
        f.awakened_time = 6.0
        match.fx.particles.emit(f.x, f.y - 50, 60, S.C_AWAKENED,
                                 speed=(30, 130), life=(0.5, 1.0), size=(3, 7))
        match.fx.shockwave(f.x, f.y - 50, 160, S.C_AWAKENED, 0.6)
        match.fx.impact_flash(f.x, f.y - 60, 50, S.C_AWAKENED, 0.25)
        match.game.audio.play("awakening")
        match.camera.shake(8, 0.4)


class ShadowExplosion(Ability):
    key = "explosion"
    name = "Shadow Explosion"
    cost = 70
    cooldown = 10.0
    desc = "A shadow burst that damages and knocks away nearby enemies."

    def execute(self, match):
        f = self.fighter
        targets = [match.opponent_of(f)]
        if getattr(match, "extra_enemies", None):
            targets += list(match.extra_enemies)
        for t in targets:
            if t is None or t.dead:
                continue
            dist = abs(t.x - f.x)
            if dist < 320:
                dmg = max(6, int((34 - dist * 0.07) * (1 + f.level * 0.03)))
                if f.awakened:
                    dmg = int(dmg * 1.5)
                t.take_damage(dmg, f, knockback=520,
                              direction=(1 if t.x >= f.x else -1),
                              projectile=True)
                match.fx.particles.emit(t.x, t.y - 50, 20, S.C_AWAKENED,
                                        speed=(80, 220), life=(0.3, 0.6))
        match.fx.shockwave(f.x, f.y - 40, 300, S.C_AWAKENED, 0.7)
        match.fx.impact_flash(f.x, f.y - 40, 90, S.C_AWAKENED, 0.25)
        match.fx.particles.emit(f.x, f.y - 40, 120, S.C_AWAKENED,
                                 speed=(60, 260), life=(0.4, 0.9), size=(3, 8))
        match.game.audio.play("explosion")
        match.camera.shake(14, 0.6)


_ABILITY_CLASSES = [ShadowTeleport, ShadowSlash, DarkAwakening, ShadowExplosion]

def make_ability(key, fighter):
    for cls in _ABILITY_CLASSES:
        if cls.key == key:
            return cls(fighter)
    return None


def ability_keys():
    return [cls.key for cls in _ABILITY_CLASSES]


def ability_info(key):
    for cls in _ABILITY_CLASSES:
        if cls.key == key:
            return cls
    return None
