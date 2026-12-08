"""AI behavior: personalities + decision-making state machine."""
import random
import math

import settings as S


PERSONALITY_PROFILES = {
    "balanced":   dict(attack_range=220, aggression_mod=0.0,  defense_mod=0.0,
                       prefer=["light_punch", "front_kick", "heavy_punch", "heavy_kick"]),
    "aggressive": dict(attack_range=180, aggression_mod=0.3,  defense_mod=-0.2,
                       prefer=["light_punch", "light_punch", "heavy_punch", "heavy_kick"]),
    "defensive":  dict(attack_range=240, aggression_mod=-0.3, defense_mod=0.45,
                       prefer=["heavy_kick", "front_kick", "light_punch"]),
    "fast":       dict(attack_range=190, aggression_mod=0.15, defense_mod=0.1,
                       prefer=["light_punch", "light_punch", "front_kick", "combo_2"]),
    "heavy":      dict(attack_range=260, aggression_mod=0.05, defense_mod=0.15,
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
            self.decide(dist, face_dir, match)
            self.decision_timer = 0.12 + random.random() * 0.18
        self.execute(dt, match, dist)


    def decide(self, dist, face_dir, match):
        f = self.f
        t = self.target
        rng = random.random
        p = self.profile
        aggr = min(1.0, self.diff.aggression + p.get("aggression_mod", 0)
                   + (0.25 if self.is_boss else 0.0) * (self.boss_phase - 1))
        defend = min(1.0, self.diff.defense + p.get("defense_mod", 0))
        reach = p["attack_range"] * self.diff.spacing
        in_range = dist <= reach
        player_attacking = t.state == "attack" and t.in_hit_window()

        if player_attacking and rng() < defend * 1.6 and f.can_act():
            self.pending = ("block", 0.4 + rng() * 0.3)
            self.decision_timer = self.reaction_base
            return

        if (player_attacking
                and t.state_time < (t.attack_data or {}).get("startup", 0.2)
                and rng() < 0.3):
            self.pending = ("counter", None)
            self.decision_timer = self.reaction_base
            return

        if rng() < 0.25:
            self.strafe_dir = -1 if rng() < 0.5 else 1

        if in_range and rng() < aggr:
            choice = pick_attack(p, dist, self.boss_phase, rng=random)
            self.pending = (choice, None)
            self.decision_timer = self.reaction_base + rng() * 0.2
            return

        if self.special_timer <= 0 and f.energy >= 40 and f.abilities:
            ab = random.choice(list(f.abilities.keys()))
            a = f.abilities[ab]
            if a and a.ready():
                self.pending = ("special", ab)
                self.special_timer = 5.0 / self.diff.special_cd_mult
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
            if rng() < 0.3:
                self.pending = ("retreat", None)
            elif rng() < 0.2:
                self.pending = ("strafe", None)
            else:
                self.pending = ("idle", None)
        self.decision_timer = 0.12 + rng() * 0.2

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
                if kind == "light_punch" and f.weapon and f.weapon.key != "fists" \
                        and random.random() < 0.5:
                    f.weapon_attack("light")
                else:
                    f.begin_attack(kind)
                match.game.audio.play("swing")
            return
        if kind == "counter":
            self.pending = None
            if f.can_act():
                f.start_state("block")
                f.vx = 0.0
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
    if boss_phase >= 3 and rng() < 0.35:
        return "heavy_kick"
    if dist > 100:
        return rng.choice(["front_kick", "heavy_kick", "heavy_punch"])
    return rng.choice(prefer)
