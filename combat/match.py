"""Match controller: runs a single fight between two fighters with
hitbox resolution, energy, projectiles, bosses, and multiple game modes."""
import random

import settings as S
from engine.camera import Camera
from engine.effects import EffectLayer, Projectile
from fighters.player import Player
from fighters.enemy import Enemy, ENEMY_TYPES
from fighters.boss import Boss
from combat.hitbox import hurtbox
from engine.collision import aabb_overlap
from ai.difficulty import Difficulty


MODES = ("story", "survival", "boss_rush", "versus")


class Match:
    def __init__(self, game, mode="versus", stage_id=0, difficulty="normal",
                 stats=None, boss_keys=None):
        self.game = game
        self.mode = mode
        self.stage_id = stage_id
        self.diff_name = difficulty
        self.difficulty = Difficulty(difficulty)
        self.stats = stats

        self.player = None
        self.enemy = None
        self.extra_enemies = []
        self.wave = 1
        self.between_waves = 0.0
        self.rounds = 0
        self.wave_reward_timer = 0.0

        self.camera = Camera(S.STAGE_WIDTH)
        self.fx = EffectLayer()
        self.fx.projectiles = []  # shared list reference
        self.effects_projectile_class = Projectile
        self.time = float(S.MATCH_TIME)
        self.state = "fight"      # fight | round_end | paused | over
        self.result = None        # "win" | "lose" | None
        self.msg = ""
        self.msg_timer = 0.0
        self.hitstop = 0.0
        self.slowmo = 0.0
        self.reward_xp = 0
        self.reward_coins = 0
        self.max_combo_seen = 0
        self.boss_keys = boss_keys
        self.boss_queue = list(boss_keys or [])
        self.boss_index = 0
        self.last_dt = 1 / 60
        self.winner = None
        self.announcer = ""
        self._stage_spec = {}
        self._setup_fighters()

    # ------------------------------------------------------------------
    def opponent_of(self, f):
        if f is self.player:
            return self.enemy
        return self.player

    def _spawn_story_fighter(self):
        stages = [
            dict(etype="thug", diff="easy", reward=(40, 30),
                 desc="A thug blocks the dojo entrance."),
            dict(etype="kunoichi", diff="easy", reward=(50, 40),
                 desc="A kunoichi guards the training yard."),
            dict(etype="spearman", diff="normal", reward=(70, 60),
                 desc="The spearman stands between you and the temple."),
            dict(etype="monk", diff="normal", reward=(80, 70),
                 desc="The Wayward Monk will not yield his ground."),
            dict(etype="boss", boss_key="iron_fist", diff="hard", reward=(150, 150),
                 desc="IRON FIST guards the sanctum."),
            dict(etype="boss", boss_key="shadow_duelist", diff="hard", reward=(200, 200),
                 desc="The Shadow Duelist demands your blade."),
            dict(etype="boss", boss_key="temple_guardian", diff="expert", reward=(260, 260),
                 desc="The Temple Guardian awakens."),
            dict(etype="boss", boss_key="final_shadow", diff="expert", reward=(500, 500),
                 desc="The Final Shadow awaits at the summit."),
        ]
        idx = min(self.stage_id, len(stages) - 1)
        s = stages[idx]
        self.reward_xp, self.reward_coins = s["reward"]
        self.msg = s["desc"]
        self.msg_timer = 3.5
        return s

    def _setup_fighters(self):
        px, ex = 400, 950
        self.player = Player(px, stats=self.stats)
        if self.mode == "story":
            s = self._spawn_story_fighter()
            self._stage_spec = s
            self._make_enemy_from_spec(s)
        elif self.mode == "survival":
            self.enemy = self._make_wave_enemy()
        elif self.mode == "boss_rush":
            self.enemy = self._make_boss_rush_enemy()
        else:  # versus
            self.enemy = self._make_versus_enemy()
        self._wire_enemy()

    # ------------------------------------------------------------------
    def _make_versus_enemy(self):
        types = ["thug", "kunoichi", "spearman", "bruiser", "monk"]
        et = random.choice(types)
        e = Enemy(950, enemy_type=et, stats_level=1)
        e.max_hp = e.hp
        return e

    def _make_wave_enemy(self):
        pool = ["thug", "kunoichi", "spearman", "monk", "bruiser"]
        et = pool[min(self.wave - 1, len(pool) - 1)] if self.wave <= len(pool) \
            else random.choice(pool[2:])
        lvl = 1 + (self.wave - 1)
        diff = "easy" if self.wave <= 2 else ("normal" if self.wave <= 4
                                               else ("hard" if self.wave <= 7
                                                     else "expert"))
        e = Enemy(950, enemy_type=et, stats_level=lvl,
                  abilities=["slash"] if self.wave >= 3 else [])
        e.hp = e.hp + (self.wave - 1) * 8
        e.max_hp = e.hp
        e._difficulty_name = diff
        return e

    def _make_boss_rush_enemy(self):
        boss_keys = ["iron_fist", "shadow_duelist", "temple_guardian", "final_shadow"]
        key = boss_keys[min(self.boss_index, len(boss_keys) - 1)]
        b = Boss(950, boss_key=key, stats_level=1)
        b._difficulty_name = self.diff_name
        return b

    def _make_enemy_from_spec(self, s):
        if s.get("boss_key"):
            b = Boss(950, boss_key=s["boss_key"], stats_level=1)
            b._difficulty_name = s["diff"]
            self.enemy = b
        else:
            lvl = 1 + self.stage_id
            e = Enemy(950, enemy_type=s["etype"], stats_level=lvl,
                      abilities=["slash"] if lvl >= 3 else [])
            e._difficulty_name = s["diff"]
            self.enemy = e

    def _wire_enemy(self):
        e = self.enemy
        if e is None:
            return
        diff = getattr(e, "_difficulty_name", self.diff_name)
        e.setup_controller(self.player, Difficulty(diff),
                           is_boss=(isinstance(e, Boss)))


    # ------------------------------------------------------------------
    def update(self, dt):
        self.last_dt = dt
        if self.state in ("paused", "over"):
            return
        if self.hitstop > 0:
            self.hitstop -= dt
            self._fx_and_camera(dt)
            return
        sdt = dt * (0.35 if self.slowmo > 0 else 1.0)
        if self.slowmo > 0:
            self.slowmo -= dt
        self._update_fighters(sdt)
        self._resolve_hits(sdt)
        self._fx_and_camera(sdt)
        self._update_timers(dt)

    def _update_fighters(self, dt):
        import pygame
        keys = pygame.key.get_pressed()
        self.player.update(dt, self, keys)
        if self.enemy:
            self.enemy.update(dt, self)
        for e in self.extra_enemies:
            e.update(dt, self)

    def _fx_and_camera(self, dt):
        self.camera.follow(self.player, self.enemy or self.player)
        self.camera.update(dt)
        fighters = [f for f in [self.player, self.enemy] + self.extra_enemies if f]
        self.fx.update(dt, fighters, self.camera.shake)

    def _resolve_hits(self, dt):
        # Resolve attacks in both directions for the primary fighters.
        # Without the enemy -> player pair, enemy attacks animate but never
        # reach the damage pipeline.
        pairs = [(self.player, self.enemy), (self.enemy, self.player)]
        for e in self.extra_enemies:
            pairs.append((e, self.player))
            pairs.append((self.player, e))
        for att, defn in pairs:
            if not att or not defn or att.dead or defn.dead:
                continue
            hb = att.hitbox_now()
            if hb is None or att.hit_landed:
                continue
            target_hb = hurtbox(defn)
            if aabb_overlap(hb, target_hb):
                self._apply_hit(att, defn, hb)
                att.hit_landed = True

    def _apply_hit(self, att, defn, hb):
        d = att.attack_data or {}
        # combo scaling: consecutive hits by the same attacker scale up slightly
        combo = att.combo.multiplier()
        raw = d.get("damage", 5) * combo
        # block detection: defender is actively blocking or was just hit into block_stun
        blocked = defn.state in ("block", "block_stun", "crouch_block")
        # counter: defender started blocking within 0.18s of being threatened
        counter = defn.state == "block" and defn.state_time < 0.18 and not blocked
        if blocked:
            chip = max(1, int(d.get("block", 1)))
            dmg = defn.take_damage(chip, attacker=att, blocked=True,
                                    knockback=d.get("knockback"))
            audio = self.game.audio
            audio.play("block")
            att.energy = min(att.max_energy, att.energy + 4)
            self.fx.particles.emit(hb[0] + (att.facing * 20), defn.y - 60, 10,
                                    S.C_GREY, speed=(20, 60), life=(0.2, 0.4))
            return
        # clean hit
        critical = True  # will be rolled in take_damage via roll_critical
        from combat.damage import roll_critical as _rc
        was_crit = _rc()
        dmg = defn.take_damage(raw, attacker=att, blocked=False, counter=counter,
                                knockback=d.get("knockback"))
        audio = self.game.audio
        if counter:
            audio.play("counter")
            self.msg = "COUNTER!"
            self.msg_timer = 0.8
        att.combo.register_hit(att.attack_key, self.last_dt)
        self.max_combo_seen = max(self.max_combo_seen, att.combo.count)
        att.energy = min(att.max_energy, att.energy + d.get("energy", 8))
        if att.awakened:
            att.energy = min(att.max_energy, att.energy + 4)
        audio.play("heavy_hit" if d.get("knockback", 0) >= 300 else "light_hit")
        self.fx.impact_flash(hb[0] + hb[2] / 2, defn.y - 60, 30,
                             S.C_GOLD if was_crit else S.C_WHITE, 0.1)
        self.fx.particles.emit(hb[0] + hb[2] / 2, defn.y - 60,
                               14 if not was_crit else 24,
                               S.C_GOLD if was_crit else S.C_WHITE,
                               speed=(60, 180), life=(0.2, 0.5))
        self.camera.shake(3 + d.get("knockback", 100) / 120, 0.15)
        self.hitstop = 0.05 if not d.get("finisher") else 0.12
        if d.get("finisher"):
            self.slowmo = 0.35
        special = d.get("special")
        if special == "life_steal":
            att.heal(dmg * 0.5)
            self.fx.particles.emit(att.x, att.y - 60, 8, (120, 220, 120),
                                   speed=(20, 60), life=(0.3, 0.5))
        elif special == "hex":
            defn.energy = max(0.0, defn.energy - 15)
        if defn.hp <= 0:
            defn.hp = 0.0
            defn.dead = True
            defn.start_state("defeat")
            self._on_fighter_ko(att, defn)

    def _on_fighter_ko(self, winner, loser):
        audio = self.game.audio
        audio.play("ko")
        self.camera.shake(10, 0.5)
        self.slowmo = 0.5
        self.fx.particles.emit(loser.x, loser.y - 60, 40, (60, 60, 80),
                                speed=(40, 120), life=(0.4, 0.9))
        self.rounds += 1
        if loser is self.player:
            self.state = "over"
            self.result = "lose"
            self.winner = self.enemy
            self.announcer = "DEFEAT"
            if self.stats:
                self.stats.record_loss()
                self.stats.save()
        else:
            if self.stats:
                self.stats.record_kill()
                if isinstance(loser, Boss):
                    self.stats.record_boss()
            self.state = "over"
            self.result = "win"
            self.winner = self.player
            self.announcer = "VICTORY"
            self.player.start_state("victory")

    def _update_timers(self, dt):
        if self.msg_timer > 0:
            self.msg_timer -= dt

    def post_victory_rewards(self):
        """Award XP/coins for a won match. Call from the scene."""
        if self.result == "win" and self.stats:
            bonus = 1.5 if self.mode == "boss_rush" else (
                1.0 + 0.1 * self.wave if self.mode == "survival" else 1.0)
            xp = int(self.reward_xp * bonus)
            coins = int(self.reward_coins * bonus)
            self.stats.gain_xp(xp)
            self.stats.gain_coins(coins)
            self.stats.data["stats"]["max_combo"] = max(
                self.stats.data["stats"].get("max_combo", 0), self.max_combo_seen)
            self.stats.save()
            return xp, coins
        return 0, 0

    def _next_boss(self):
        order = ["iron_fist", "shadow_duelist", "temple_guardian", "final_shadow"]
        self.boss_index += 1
        if self.boss_index < len(order):
            self._make_boss_rush_enemy()
            self._wire_enemy()
            self.player.hp = min(self.player.max_hp, self.player.hp + 40)
            self.state = "fight"
            self.msg = order[self.boss_index].replace("_", " ").upper()
            self.msg_timer = 2.0
        else:
            self.state = "over"
            self.result = "win"
            self.announcer = "BOSS RUSH CLEARED"

