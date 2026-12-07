"""Base fighter: procedural stickman rendering, physics, state machine,
and attack execution shared by player, enemies, and bosses."""
import math

import pygame

import settings as S
from combat import attacks as atk_mod
from combat.damage import compute_damage, roll_critical, clamp_hp
from combat.combos import ComboTracker
from combat.hitbox import hurtbox, attack_hitbox
from engine.collision import aabb_overlap
from combat.weapons import Weapon


class FighterBase:
    def __init__(self, x, hp=100, facing=1, weapon=None, palette=None,
                 scale=1.0, is_boss=False, name=""):
        self.x = float(x)
        self.y = float(S.GROUND_Y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = facing
        self.hp = float(hp)
        self.max_hp = float(hp)
        self.airborne = False
        self.dead = False

        self.state = "idle"
        self.state_time = 0.0
        self.anim_time = 0.0

        self.weapon = weapon or Weapon("fists")
        self.palette = palette or {}
        self.scale = scale
        self.is_boss = is_boss
        self.name = name

        self.level = 1
        self.energy = 0.0
        self.max_energy = 100.0

        self.combo = ComboTracker()
        self.block_stun = 0.0
        self.hit_stun = 0.0
        self.invuln = 0.0
        self.awakened = False
        self.awakened_time = 0.0
        self.abilities = {}

        self.attack_data = None
        self.attack_key = None
        self.hit_landed = False
        self.hit_shake = 0.0
        self.ability_followup = None
        self.followup_timer = 0.0
        self.knockback_dir = 0
        self.walk_phase = 0.0
        self.land_timer = 0.0
        self.dodge_dir = 0
        self.dash_speed = 0.0
        self.blocking_held = False
        self.flash_timer = 0.0

    def _speed(self, running):
        base = 170.0 if running else 95.0
        if self.awakened:
            base *= 1.25
        return base

    def face(self, other):
        if other is not None:
            self.facing = 1 if other.x >= self.x else -1

    def can_act(self):
        return self.hit_stun <= 0 and self.block_stun <= 0 and not self.dead

    def start_state(self, state, data=None):
        self.state = state
        self.state_time = 0.0
        if data:
            self.attack_data = data


    # ------------------------------------------------------------------
    def begin_attack(self, key):
        """Begin an attack by catalog key. Returns True if started."""
        if not self.can_act() or self.state in ("attack", "hit", "block_stun",
                                                  "dodge", "knockback",
                                                  "victory", "defeat"):
            return False
        data = atk_mod.ATTACKS.get(key)
        if data is None:
            return False
        self.attack_key = key
        self.attack_data = dict(data)
        self.hit_landed = False
        self.start_state("attack")
        return True

    def weapon_attack(self, slot):
        """slot is 'light' or 'heavy'."""
        if not self.can_act() or self.state in ("attack", "hit", "block_stun",
                                                  "dodge", "knockback",
                                                  "victory", "defeat"):
            return False
        data = atk_mod.weapon_base(self.weapon.key, slot)
        self.attack_key = "weapon_" + slot
        self.attack_data = dict(data)
        self.hit_landed = False
        self.start_state("attack")
        return True

    def attack_total(self):
        d = self.attack_data or {}
        return d.get("startup", 0) + d.get("active", 0) + d.get("recovery", 0)

    def in_hit_window(self):
        if self.state != "attack" or not self.attack_data:
            return False
        t = self.state_time
        su = self.attack_data["startup"]
        return su <= t < su + self.attack_data["active"]

    def hitbox_now(self):
        if not self.in_hit_window():
            return None
        return attack_hitbox(self, self.attack_data)


    # ------------------------------------------------------------------
    def take_damage(self, raw, attacker=None, blocked=False, counter=False,
                    knockback=None, direction=None, projectile=False):
        if self.dead or self.invuln > 0:
            return 0
        critical = roll_critical()
        dmg = compute_damage(raw, attacker, self, blocked, counter, critical)
        kb = knockback if knockback is not None else 220
        if direction is None:
            if attacker is not None:
                direction = 1 if self.x >= attacker.x else -1
            else:
                direction = 1
        if blocked:
            self.block_stun = 0.25
            self.start_state("block_stun")
            self.vx = direction * kb * 0.25
            self.hp -= dmg
            return dmg
        self.hp -= dmg
        self.hit_stun = max(0.2, (kb / 300.0) * 0.5)
        self.vx = direction * kb
        self.knockback_dir = direction
        if kb >= 340:
            self.vy = -160
            self.airborne = True
            self.start_state("knockback")
        else:
            self.start_state("hit")
        self.flash_timer = 0.12
        self.hit_shake = kb / 60.0
        self.combo.reset()
        self.ability_followup = None
        self.followup_timer = 0.0
        return dmg


    # ------------------------------------------------------------------
    def update_physics(self, dt):
        if self.airborne or self.vy < 0:
            self.vy += 1400 * dt
        if self.state in ("hit", "knockback", "block_stun"):
            decay = 8.0 if self.state == "block_stun" else 5.0
            self.vx *= max(0.0, 1.0 - decay * dt)
        self.x += self.vx * dt
        if self.airborne:
            self.y += self.vy * dt
            if self.y >= S.GROUND_Y:
                self.y = S.GROUND_Y
                self.vy = 0.0
                self.airborne = False
                if self.state in ("knockback", "jump", "fall"):
                    self.start_state("land")
                    self.land_timer = 0.12
        self.x = max(S.ARENA_LEFT, min(S.ARENA_RIGHT, self.x))
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if self.invuln > 0:
            self.invuln -= dt

    def update_state_timers(self, dt):
        self.state_time += dt
        self.anim_time += dt
        if self.block_stun > 0:
            self.block_stun -= dt
        if self.hit_stun > 0:
            self.hit_stun -= dt
        if self.awakened:
            self.awakened_time -= dt
            if self.awakened_time <= 0:
                self.awakened = False
        for ab in self.abilities.values():
            ab.update(dt)

    def end_attack_if_done(self):
        if self.state == "attack":
            if self.state_time >= self.attack_total():
                self.attack_data = None
                self.attack_key = None
                self.start_state("idle")
        elif self.state == "land":
            if self.state_time >= self.land_timer:
                self.start_state("idle")
        elif self.state == "dodge":
            if self.state_time >= 0.3:
                self.start_state("idle")
        elif self.state in ("hit", "knockback"):
            if self.hit_stun <= 0 and not self.airborne:
                self.start_state("idle")
        elif self.state == "block_stun":
            if self.block_stun <= 0:
                self.start_state("idle")

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)
