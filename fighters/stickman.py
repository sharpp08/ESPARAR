"""Procedural stickman rendering.  Every pose is generated from simple
joint math so animation is smooth, asset-free, and sprite-ready."""
import math

import pygame

import settings as S
from fighters import sprite_renderer

BODY = (16, 16, 20)


def _skeleton(fighter):
    """Return joint points in stage coords (feet-relative offsets)."""
    f = fighter
    st = f.state
    t = f.state_time
    sc = f.scale
    p = f.walk_phase
    facing = f.facing

    hip = [0, -46 * sc]
    chest = [0, -74 * sc]
    head = [0, -96 * sc]
    foot_l = [-14 * sc, 0]
    foot_r = [14 * sc, 0]
    knee_l = [-10 * sc, -23 * sc]
    knee_r = [10 * sc, -23 * sc]
    hand_l = [-22 * sc, -44 * sc]
    hand_r = [22 * sc, -44 * sc]
    elbow_l = [-14 * sc, -58 * sc]
    elbow_r = [14 * sc, -58 * sc]

    def lerp(a, b, k):
        return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]

    if st in ("walk", "run"):
        k = math.sin(p)
        foot_l = lerp([-18 * sc, 0], [18 * sc, -8 * sc], (k + 1) / 2)
        foot_r = lerp([18 * sc, 0], [-18 * sc, -8 * sc], (k + 1) / 2)
        knee_l = lerp([-14 * sc, -24 * sc], [8 * sc, -20 * sc], (k + 1) / 2)
        knee_r = lerp([14 * sc, -24 * sc], [-8 * sc, -20 * sc], (k + 1) / 2)
        hand_l = lerp([-24 * sc, -40 * sc], [20 * sc, -52 * sc], (k + 1) / 2)
        hand_r = lerp([24 * sc, -40 * sc], [-20 * sc, -52 * sc], (k + 1) / 2)
        if st == "run":
            chest = [facing * 4 * sc, -76 * sc]
            head = [facing * 5 * sc, -98 * sc]

    elif st in ("crouch", "crouch_block"):
        hip = [0, -34 * sc]
        chest = [facing * 4 * sc, -54 * sc]
        head = [facing * 5 * sc, -72 * sc]
        knee_l = [-16 * sc, -18 * sc]
        knee_r = [16 * sc, -18 * sc]
        hand_l = [-20 * sc, -30 * sc]
        hand_r = [20 * sc, -34 * sc]

    elif st == "jump":
        foot_l = [-8 * sc, -18 * sc]
        foot_r = [12 * sc, -24 * sc]
        knee_l = [-14 * sc, -30 * sc]
        knee_r = [14 * sc, -32 * sc]
        hand_l = [-26 * sc, -78 * sc]
        hand_r = [26 * sc, -70 * sc]
        elbow_l = [-18 * sc, -62 * sc]
        elbow_r = [18 * sc, -60 * sc]

    elif st == "fall":
        foot_l = [-12 * sc, -8 * sc]
        foot_r = [16 * sc, -12 * sc]
        hand_l = [-28 * sc, -84 * sc]
        hand_r = [28 * sc, -84 * sc]

    elif st in ("hit", "knockback"):
        k = min(1.0, t / 0.2)
        chest = [-facing * 14 * sc * k, -70 * sc]
        head = [-facing * 20 * sc * k, -88 * sc]
        hand_l = [-facing * 30 * sc, -50 * sc]
        hand_r = [-facing * 24 * sc, -62 * sc]
        foot_l = [-facing * 22 * sc * k, 0]

    elif st in ("block", "block_stun"):
        hand_r = [facing * 16 * sc, -68 * sc]
        hand_l = [facing * 12 * sc, -56 * sc]
        elbow_r = [facing * 22 * sc, -52 * sc]
        elbow_l = [facing * 18 * sc, -46 * sc]
        chest = [facing * 4 * sc, -72 * sc]

    elif st == "dodge":
        k = math.sin(min(1.0, t / 0.3) * math.pi)
        chest = [-facing * 18 * sc * k, -72 * sc + 10 * sc * k]
        head = [-facing * 24 * sc * k, -90 * sc + 10 * sc * k]

    elif st == "victory":
        hand_r = [facing * 14 * sc, -100 * sc]
        hand_l = [-facing * 20 * sc, -40 * sc]

    elif st == "defeat":
        chest = [-facing * 20 * sc, -50 * sc]
        head = [-facing * 30 * sc, -64 * sc]
        foot_l = [-24 * sc, 0]
        hand_l = [-30 * sc, -20 * sc]
        hand_r = [24 * sc, -24 * sc]

    elif st == "attack":
        d = f.attack_data or {}
        startup = max(0.01, d.get("startup", 0.1))
        active = max(0.01, d.get("active", 0.1))
        recovery = max(0.01, d.get("recovery", 0.0))
        total = startup + active + recovery
        key = f.attack_key or "light_punch"

        # Separate anticipation, impact, and follow-through so each attack
        # has readable motion without changing its actual hit window.
        if t < startup:
            wind = min(1.0, t / startup)
            wind = wind * wind * (3.0 - 2.0 * wind)
            impact = 0.0
        elif t < startup + active:
            wind = 1.0
            impact = min(1.0, (t - startup) / active)
            impact = impact * impact * (3.0 - 2.0 * impact)
        else:
            wind = 1.0
            impact = 1.0
        recover = max(0.0, min(1.0, (t - startup - active) / recovery))
        recover = recover * recover * (3.0 - 2.0 * recover)

        if key == "crouch_attack":
            hip = [0, -31 * sc]
            chest = [-facing * 5 * sc, -51 * sc]
            head = [-facing * 7 * sc, -69 * sc]
            hand_l = [-18 * sc, -26 * sc]
            hand_r = [facing * 25 * sc, -27 * sc]
            elbow_r = [facing * 13 * sc, -35 * sc]
            foot_r = lerp([14 * sc, 0], [facing * 66 * sc, -5 * sc], impact)
            knee_r = lerp([10 * sc, -23 * sc], [facing * 38 * sc, -10 * sc], impact)
        elif key in ("light_punch", "combo_2"):
            # Fast jab: compact guard, small shoulder turn, then a sharp
            # straight punch and quick recoil. The off-hand stays protecting.
            guard = [facing * 14 * sc, -54 * sc]
            hand_l = lerp([-22 * sc, -44 * sc], [-facing * 10 * sc, -54 * sc], wind)
            hand_r = lerp([facing * 18 * sc, -51 * sc],
                          [facing * 61 * sc, -58 * sc], impact)
            hand_r = lerp(hand_r, [facing * 18 * sc, -51 * sc], recover)
            elbow_r = lerp([facing * 10 * sc, -58 * sc],
                           [facing * 34 * sc, -59 * sc], impact)
            elbow_r = lerp(elbow_r, [facing * 10 * sc, -58 * sc], recover)
            chest = [facing * (2 + 4 * impact - 2 * recover) * sc, -74 * sc]
            head = [facing * (2 + 2 * impact - 2 * recover) * sc, -96 * sc]
        elif key in ("heavy_punch", "combo_3"):
            # Heavy overhead strike: pull the fist back and high, rotate the
            # torso, then drive the arm down and forward with a longer recoil.
            hand_r = lerp([facing * 18 * sc, -52 * sc],
                          [facing * 2 * sc, -103 * sc], wind)
            hand_r = lerp(hand_r, [facing * 68 * sc, -66 * sc], impact)
            hand_r = lerp(hand_r, [facing * 18 * sc, -52 * sc], recover)
            elbow_r = lerp([facing * 10 * sc, -58 * sc],
                           [facing * 30 * sc, -91 * sc], wind)
            elbow_r = lerp(elbow_r, [facing * 38 * sc, -75 * sc], impact)
            elbow_r = lerp(elbow_r, [facing * 10 * sc, -58 * sc], recover)
            chest = [facing * (-5 * wind + 8 * impact - 2 * recover) * sc, -76 * sc]
            head = [facing * (-6 * wind + 3 * impact) * sc, -97 * sc]
            hand_l = [facing * -20 * sc, -50 * sc]
        elif key == "front_kick":
            foot_r = lerp([14 * sc, 0], [facing * 56 * sc, -34 * sc], impact)
            knee_r = lerp([10 * sc, -23 * sc], [facing * 34 * sc, -34 * sc], impact)
        elif key == "heavy_kick":
            # Heavy kick: visibly chamber the knee, then snap the leg high
            # toward the opponent and hold the extended impact before recoil.
            chamber_knee = [facing * 25 * sc, -55 * sc]
            chamber_foot = [facing * 12 * sc, -24 * sc]
            strike_knee = [facing * 39 * sc, -45 * sc]
            strike_foot = [facing * 78 * sc, -58 * sc]
            knee_r = lerp([10 * sc, -23 * sc], chamber_knee, wind)
            foot_r = lerp([14 * sc, 0], chamber_foot, wind)
            knee_r = lerp(knee_r, strike_knee, impact)
            foot_r = lerp(foot_r, strike_foot, impact)
            knee_r = lerp(knee_r, [10 * sc, -23 * sc], recover)
            foot_r = lerp(foot_r, [14 * sc, 0], recover)
            chest = [facing * (4 * wind - 5 * impact) * sc, -78 * sc]
            head = [facing * (3 * wind - 3 * impact) * sc, -99 * sc]
            hand_l = [-facing * 24 * sc, -50 * sc]
            hand_r = [facing * 18 * sc, -55 * sc]
        elif key == "air_attack":
            foot_r = [facing * 44 * sc, 10 * sc]
            knee_r = [facing * 20 * sc, -8 * sc]
        elif key.startswith("weapon_"):
            heavy = key.endswith("heavy")
            dist = 62 * sc if heavy else 48 * sc
            if heavy:
                hand_r = lerp([facing * 18 * sc, -52 * sc],
                              [facing * -8 * sc, -101 * sc], wind)
                hand_r = lerp(hand_r, [facing * dist, -68 * sc], impact)
            else:
                hand_r = lerp([facing * 18 * sc, -51 * sc],
                              [facing * dist, -58 * sc], impact)
            hand_r = lerp(hand_r, [facing * 18 * sc, -51 * sc], recover)
            elbow_r = lerp([facing * 10 * sc, -58 * sc],
                           [facing * dist * 0.6, (-78 if heavy else -58) * sc], impact)
            elbow_r = lerp(elbow_r, [facing * 10 * sc, -58 * sc], recover)
        else:
            hand_r = [facing * 40 * sc, -60 * sc]

    return {"head": head, "chest": chest, "hip": hip,
            "elbow_l": elbow_l, "elbow_r": elbow_r,
            "hand_l": hand_l, "hand_r": hand_r,
            "knee_l": knee_l, "knee_r": knee_r,
            "foot_l": foot_l, "foot_r": foot_r}


def _draw_limb(surf, cam_x, cam_y, p1, p2, width, color):
    a = (int(p1[0] - cam_x), int(p1[1] - cam_y))
    b = (int(p2[0] - cam_x), int(p2[1] - cam_y))
    pygame.draw.line(surf, color, a, b, width)


def draw_fighter(surf, fighter, cam_x, cam_y, show_hitboxes=False):
    if sprite_renderer.draw_fighter(surf, fighter, cam_x, cam_y):
        return
    j = _skeleton(fighter)
    sc = fighter.scale
    color = BODY
    if fighter.flash_timer > 0 and int(fighter.anim_time * 40) % 2 == 0:
        color = (220, 60, 60)
    if fighter.awakened:
        color = (50, 25, 80)

    if fighter.awakened:
        pulse = 0.5 + 0.5 * math.sin(fighter.anim_time * 6)
        aura = pygame.Surface((140, 180), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (140, 60, 220, int(40 + 30 * pulse)), (10, 10, 120, 160))
        surf.blit(aura, (int(fighter.x - cam_x - 70), int(fighter.y - cam_y - 170)))

    hip, chest, head = j["hip"], j["chest"], j["head"]
    hl, hr = j["hand_l"], j["hand_r"]
    el, er = j["elbow_l"], j["elbow_r"]
    kl, kr = j["knee_l"], j["knee_r"]
    fl, fr = j["foot_l"], j["foot_r"]

    def W(pt):
        return (int(fighter.x + pt[0] - cam_x), int(fighter.y + pt[1] - cam_y))

    lw = 5
    back = tuple(max(0, c - 14) for c in color)
    _draw_limb(surf, cam_x, cam_y, W(hip), W(kl), lw, back)
    _draw_limb(surf, cam_x, cam_y, W(kl), W(fl), lw, back)
    _draw_limb(surf, cam_x, cam_y, W(chest), W(el), lw, back)
    _draw_limb(surf, cam_x, cam_y, W(el), W(hl), lw, back)
    _draw_limb(surf, cam_x, cam_y, W(hip), W(chest), lw + 2, color)
    hx, hy = W(head)
    pygame.draw.circle(surf, color, (hx, hy), int(9 * sc))
    eye_x = hx + int(4 * sc * fighter.facing * 0.6)
    eye_col = S.C_GOLD if not fighter.is_boss else S.C_RED
    pygame.draw.circle(surf, eye_col, (eye_x, hy - 2), 2)
    _draw_limb(surf, cam_x, cam_y, W(hip), W(kr), lw, color)
    _draw_limb(surf, cam_x, cam_y, W(kr), W(fr), lw, color)
    _draw_limb(surf, cam_x, cam_y, W(chest), W(er), lw, color)
    _draw_limb(surf, cam_x, cam_y, W(er), W(hr), lw, color)

    if fighter.state == "attack" and fighter.attack_key and fighter.attack_key.startswith("weapon_"):
        _draw_weapon(surf, fighter, cam_x, cam_y, j)
    elif fighter.weapon and fighter.weapon.key != "fists" and fighter.state not in ("hit", "knockback", "defeat"):
        _draw_weapon(surf, fighter, cam_x, cam_y, j, resting=True)

    if show_hitboxes:
        from combat.hitbox import hurtbox as _hb, attack_hitbox as _ab
        hb = _hb(fighter)
        pygame.draw.rect(surf, (0, 255, 0),
                         (int(hb[0] - cam_x), int(hb[1] - cam_y), hb[2], hb[3]), 1)
        ab = fighter.hitbox_now()
        if ab:
            pygame.draw.rect(surf, (255, 0, 0),
                             (int(ab[0] - cam_x), int(ab[1] - cam_y), ab[2], ab[3]), 1)


def _draw_weapon(surf, fighter, cam_x, cam_y, j, resting=False):
    key = fighter.weapon.key
    color = fighter.weapon.info["color"]
    hr = j["hand_r"]
    hx, hy = int(fighter.x + hr[0] - cam_x), int(fighter.y + hr[1] - cam_y)
    face = fighter.facing
    strike = 0.0
    if not resting and fighter.state == "attack":
        d = fighter.attack_data or {}
        denom = max(0.01, d.get("startup", 0.1) + d.get("active", 0.1))
        p = min(1.0, fighter.state_time / denom)
        strike = 1.0 - abs(2 * p - 1)
    if key == "fists":
        pygame.draw.circle(surf, color, (hx, hy), 4)
        return
    if key in ("katana", "dual_blades", "heavy_sword", "shadow_blade"):
        length = {"katana": 62, "dual_blades": 48, "heavy_sword": 80,
                  "shadow_blade": 66}[key]
        angle = (-0.9 if resting else -2.2 + 2.6 * strike) * face
        ex = hx + int(math.cos(angle) * length)
        ey = hy + int(math.sin(angle) * length * 0.6 - 10)
        pygame.draw.line(surf, color, (hx, hy), (ex, ey),
                         4 if key == "heavy_sword" else 3)
        if key == "dual_blades":
            hl = j["hand_l"]
            hx2, hy2 = int(fighter.x + hl[0] - cam_x), int(fighter.y + hl[1] - cam_y)
            pygame.draw.line(surf, color, (hx2, hy2),
                             (hx2 + int(math.cos(angle) * 48),
                              hy2 + int(math.sin(angle) * 48 * 0.6 - 8)), 3)
        if key == "shadow_blade":
            glow = pygame.Surface((16, 16), pygame.SRCALPHA)
            pygame.draw.circle(glow, (140, 90, 255, 90), (8, 8), 8)
            surf.blit(glow, (ex - 8, ey - 8))
    elif key == "spear":
        ex = hx + int(face * 78 * (0.6 + 0.4 * strike))
        ey = hy - 6 + int(8 * strike)
        pygame.draw.line(surf, color, (hx, hy), (ex, ey), 3)
        pygame.draw.polygon(surf, color, [(ex, ey),
                                           (ex - face * 10, ey - 4),
                                           (ex - face * 10, ey + 4)])
    elif key == "gauntlets":
        pygame.draw.circle(surf, color, (hx, hy), 7)

