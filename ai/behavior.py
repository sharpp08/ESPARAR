"""AI behavior: personalities + decision-making state machine."""
import random
import math

import settings as S


PERSONALITY_PROFILES = {
    # Attack ranges are kept close to the actual 100px melee hitbox so the
    # enemy does not swing repeatedly from outside contact distance.
    "balanced":   dict(attack_range=132, aggression_mod=0.05, defense_mod=0.0,
                       prefer=["light_punch", "front_kick", "heavy_punch", "heavy_kick"]),
    "aggressive": dict(attack_range=126, aggression_mod=0.28, defense_mod=-0.12,
                       prefer=["light_punch", "light_punch", "heavy_punch", "heavy_kick"]),
    "defensive":  dict(attack_range=145, aggression_mod=-0.12, defense_mod=0.30,
                       prefer=["heavy_kick", "front_kick", "light_punch"]),
    "fast":       dict(attack_range=130, aggression_mod=0.18, defense_mod=0.05,
                       prefer=["light_punch", "light_punch", "front_kick", "combo_2"]),
    "heavy":      dict(attack_range=155, aggression_mod=0.10, defense_mod=0.10,
                       prefer=["heavy_kick", "heavy_punch", "front_kick"]),
}


class AIController:
    """Drives an enemy fighter by issuing the same primitives the player
    uses (begin_attack, states, vx)."""

    def __init__(self, fighter, target, difficulty, personality="balanced",
                 is_boss=False, boss_phase=1):
        self.f = fighter
        self.target = target
        self.diff = difficulty
        self.profile = dict(PERSONALITY_PROFILES.get(personality, PERSONALITY_PROFILES["balanced"]))
        self.is_boss = is_boss
        self.boss_phase = boss_phase
        self.decision_timer = 0.0
        self.pending = None
        self.strafe_dir = 1
        self.reaction_base = random.uniform(*difficulty.reaction)
        self.special_timer = 3.0 / difficulty.special_cd_mult
        self.block_until = 0.0

    def think(self, dt, match):
        f = self.f
        t = self.target
        if f.dead or t is None or t.dead:
            f.vx = 0.0
            return
        self.decision_timer -= dt
        self.special_timer -= dt
        dist = abs(t.x - f.x)
        face_dir = 1 if t.x >= f.x else -1
        if self.decision_timer <= 0:
            # decide() assigns the next delay, including the difficulty-based
            # reaction time for defensive and counter decisions.
            self.decide(dist, face_dir, match)
        self.execute(dt, match, dist)


    def decide(self, dist, face_dir, match):
        f = self.f
        t = self.target
        rng = random.random
        p = self.profile
        phase_pressure = 0.12 * (self.boss_phase - 1) if self.is_boss else 0.0
        aggr = max(0.0, min(1.0, self.diff.aggression
                   + p.get("aggression_mod", 0) + phase_pressure))
        defend = max(0.0, min(1.0, self.diff.defense + p.get("defense_mod", 0)))
        reach = p["attack_range"] * self.diff.spacing
        in_range = dist <= reach
        player_attacking = t.state == "attack"
        attack_data = t.attack_data or {}
        player_telegraph = (player_attacking
                            and t.state_time < attack_data.get("startup", 0.2))
        player_active = player_attacking and t.in_hit_window()

        # Read the startup animation as a telegraph. The old check required
        # the player to be both in the active hit window and before startup,
        # making the counter response impossible.
        if player_active and rng() < defend * 1.25 and f.can_act():
            self.pending = ("block", 0.32 + rng() * 0.22)
            self.decision_timer = self.reaction_base
            return

        if player_telegraph and rng() < min(0.55, 0.12 + defend * 0.45) and f.can_act():
            self.pending = ("counter", None)
            self.decision_timer = self.reaction_base
            return

        if rng() < 0.35:
            self.strafe_dir = -1 if rng() < 0.5 else 1

        # Bosses become more willing to press their advantage as phases rise.
        attack_chance = min(0.96, aggr + (0.08 if self.is_boss and self.boss_phase >= 2 else 0.0))
        if in_range and rng() < attack_chance:
            choice = pick_attack(p, dist, self.boss_phase, rng=random)
            self.pending = (choice, None)
            self.decision_timer = self.reaction_base + rng() * 0.12
            return

        if self.special_timer <= 0 and f.energy >= 35 and f.abilities:
            ready = [key for key, ability in f.abilities.items()
                     if ability and ability.ready()]
            # Use close-range bursts when near; use ranged slash while closing.
            if ready:
                preferred = [key for key in ready
                             if (key in ("explosion", "teleport") and dist < 300)
                             or (key == "slash" and dist >= 180)
                             or key == "awakening"]
                ab = random.choice(preferred or ready)
                self.pending = ("special", ab)
                self.special_timer = 4.2 / self.diff.special_cd_mult
                self.decision_timer = self.reaction_base
                return

        if not in_range:
            if dist > reach * 1.5:
                self.pending = ("approach", None)
            elif dist > reach:
                if rng() < 0.5:
                    self.pending = ("approach", None)
                elif rng() < 0.3:
                    self.pending = ("strafe", None)
                elif rng() < 0.15:
                    self.pending = ("jump", None)
                else:
                    self.pending = ("idle", None)
            else:
                # between reach and 1.5*reach: mostly approach
                if rng() < 0.6:
                    self.pending = ("approach", None)
                elif rng() < 0.3:
                    self.pending = ("strafe", None)
                else:
                    self.pending = ("idle", None)
        else:
            # Stay engaged: small repositioning is preferable to long idle gaps.
            roll = rng()
            if roll < 0.12 and defend > 0.55:
                self.pending = ("block", 0.22 + rng() * 0.18)
            elif roll < 0.34:
                self.pending = ("retreat", None)
            elif roll < 0.62:
                self.pending = ("strafe", None)
            else:
                self.pending = ("approach", None)
        self.decision_timer = 0.10 + rng() * 0.14

    def execute(self, dt, match, dist):
        f = self.f
        t = self.target
        face_dir = 1 if t.x >= f.x else -1
        action = self.pending
        if action is None:
            f.vx = 0.0
            if f.can_act() and f.state in ("walk", "run", "idle", "crouch"):
                f.start_state("idle")
            return
        kind = action[0]
        if kind in ("light_punch", "heavy_punch", "front_kick", "heavy_kick",
                    "combo_2", "combo_3", "crouch_attack", "air_attack"):
            self.pending = None
            if f.can_act() and f.state != "attack":
                f.facing = face_dir
                started = False
                if kind == "light_punch" and f.weapon and f.weapon.key != "fists":
                    started = f.weapon_attack("light")
                else:
                    started = f.begin_attack(kind)
                if started:
                    match.game.audio.play("swing")
            return
        if kind == "counter":
            self.pending = None
            if f.can_act():
                f.facing = face_dir
                f.vx = 0.0
                f.begin_attack("light_punch")
            return
        if kind == "special":
            self.pending = None
            ab = f.abilities.get(action[1])
            if ab and ab.ready():
                ab.cast(match)
            return
        if kind == "block":
            if f.can_act() and f.state not in ("attack", "block_stun"):
                f.start_state("block")
                f.vx = 0.0
            dur = action[1]
            f.state_time += 0
            if f.state_time >= dur:
                self.pending = None
            return
        if kind in ("approach", "retreat", "strafe"):
            f.facing = face_dir
            speed = f._speed(False)
            if kind == "approach":
                f.vx = speed * face_dir
            elif kind == "retreat":
                f.vx = -speed * face_dir
            else:
                f.vx = speed * face_dir * self.strafe_dir * 0.6
            if f.state in ("idle", "walk", "run"):
                f.start_state("walk")
            # Keep the movement command active until the next AI decision.
            # Clearing it here made the enemy move for only one frame every
            # 0.12-0.30 seconds, which looked like completely inactive AI.
            return
        if kind == "jump":
            self.pending = None
            if f.can_act() and not f.airborne:
                f.vy = -560
                f.airborne = True
                f.start_state("jump")
            return
        if kind == "idle":
            f.vx = 0.0
            if f.state in ("walk", "run"):
                f.start_state("idle")
            self.pending = None



def pick_attack(profile, dist, boss_phase, rng=random):
    prefer = profile["prefer"]
    if boss_phase >= 3 and rng.random() < 0.35:
        return "heavy_kick"
    if dist > 100:
        return rng.choice(["front_kick", "heavy_kick", "heavy_punch"])
    return rng.choice(prefer)
