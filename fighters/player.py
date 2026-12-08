"""Player fighter: keyboard-driven input and ability casting."""
import pygame

import settings as S
from fighters.fighter_base import FighterBase
from fighters.abilities import make_ability, ability_keys
from combat.combos import ComboTracker
from combat.attacks import COMBO_CHAIN


class Player(FighterBase):
    """P1 keys: A/D move, Shift run, W jump, S crouch, L light, K heavy,
    J dash, ; block, U/I/O/P abilities."""
    KEYS = {
        "left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_w,
        "crouch": pygame.K_s, "light": pygame.K_l, "heavy": pygame.K_k,
        "dash": pygame.K_j, "block": pygame.K_SEMICOLON,
        "a1": pygame.K_u, "a2": pygame.K_i, "a3": pygame.K_o, "a4": pygame.K_p,
    }

    def __init__(self, x=300, stats=None):
        super().__init__(x, hp=100, facing=1)
        self.sprite_kind = "player"
        self.stats = stats
        # Tracks the next light-attack combo step. It advances only while
        # the previous hit keeps the combo window alive.
        self.last_combo_step = 0
        if stats:
            self.level = stats.level
            self.max_hp = 100 + (stats.level - 1) * 5
            self.hp = self.max_hp
            self.weapon = stats.weapon
            for key in stats.unlocked_abilities:
                self.abilities[key] = make_ability(key, self)
        else:
            self.abilities = {k: make_ability(k, self) for k in ability_keys()[:2]}

    def handle_input(self, keys, match):
        if not self.can_act() or self.state in ("victory", "defeat"):
            return
        a1 = keys[self.KEYS["a1"]]
        a2 = keys[self.KEYS["a2"]]
        a3 = keys[self.KEYS["a3"]]
        a4 = keys[self.KEYS["a4"]]
        if a1 and self.abilities.get("teleport"):
            self.abilities["teleport"].cast(match)
        elif a2 and self.abilities.get("slash"):
            self.abilities["slash"].cast(match)
        elif a3 and self.abilities.get("awakening"):
            self.abilities["awakening"].cast(match)
        elif a4 and self.abilities.get("explosion"):
            self.abilities["explosion"].cast(match)

        if self.airborne:
            if keys[self.KEYS["light"]] and self.state in ("jump", "fall", "idle"):
                self.begin_attack("air_attack")
            return

        move = (1 if keys[self.KEYS["right"]] else 0) - (1 if keys[self.KEYS["left"]] else 0)
        running = pygame.key.get_mods() & pygame.KMOD_SHIFT
        blocking = keys[self.KEYS["block"]]

        if blocking and self.state not in ("attack", "dodge", "hit"):
            self.blocking_held = True
            if self.state not in ("block", "block_stun"):
                self.start_state("block")
                self.vx = 0.0
        else:
            self.blocking_held = False
            if self.state == "block":
                self.start_state("idle")

        if self.blocking_held:
            return

        if keys[self.KEYS["dash"]] and self.state not in ("attack", "dodge"):
            # Dash in the held movement direction; with no direction key,
            # dash forward in the direction the fighter is facing.
            dash_dir = move if move else self.facing
            self.facing = dash_dir
            self.vx = dash_dir * 420
            self.dodge_dir = dash_dir
            self.start_state("dodge")
            self.invuln = 0.3
            return

        if keys[self.KEYS["jump"]] and self.state not in ("attack", "dodge", "crouch",
                                                           "crouch_attack"):
            if not self.airborne:
                self.vy = -560
                self.airborne = True
                self.start_state("jump")
                match.game.audio.play("jump")
            return

        if keys[self.KEYS["crouch"]]:
            if self.state not in ("attack", "dodge", "jump", "fall"):
                if self.state != "crouch":
                    self.start_state("crouch")
                if keys[self.KEYS["light"]] and self.state_time > 0.1:
                    # Use the normal attack state so startup/active/recovery,
                    # hit detection, and recovery cleanup all run consistently.
                    self.begin_attack("crouch_attack")
            return

        if move != 0:
            self.facing = move
            self.vx = self._speed(running) * move
            if self.state in ("idle", "walk", "run"):
                self.start_state("run" if running else "walk")
            return

        if keys[self.KEYS["light"]]:
            self._light_attack(match)
            return
        if keys[self.KEYS["heavy"]]:
            if self.weapon and self.weapon.key != "fists":
                self.weapon_attack("heavy")
            else:
                self.begin_attack("heavy_kick")
            match.game.audio.play("swing")
            return

        if self.state in ("walk", "run", "crouch"):
            self.start_state("idle")
            self.vx = 0.0

    def _light_attack(self, match):
        combo = self.combo
        step = self.last_combo_step
        if self.weapon and self.weapon.key != "fists":
            self.weapon_attack("light")
            match.game.audio.play("swing")
            self.last_combo_step = min(2, step + 1)
            return
        key = COMBO_CHAIN[min(step, len(COMBO_CHAIN) - 1)]
        if self.begin_attack(key):
            match.game.audio.play("swing")
            self.last_combo_step = step + 1


    def update(self, dt, match, keys=None):
        if keys is not None:
            self.handle_input(keys, match)
        self.update_state_timers(dt)
        if self.state == "jump" and self.vy >= 0:
            self.start_state("fall")
        if self.followup_timer > 0:
            self.followup_timer -= dt
            if self.followup_timer <= 0 and self.ability_followup:
                self.begin_attack(self.ability_followup)
                self.ability_followup = None
        self.update_physics(dt)
        self.end_attack_if_done()
        self.combo.decay(dt)
        if self.combo.timer <= 0:
            self.last_combo_step = 0
