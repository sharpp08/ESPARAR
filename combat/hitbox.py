"""Hitbox helpers: build attack hitboxes and hurtboxes from a fighter's
transform.  All coordinates are stage-space pixels."""
import math

import settings as S


def hurtbox(fighter):
    """Standing hurtbox for `fighter` (FighterBase)."""
    crouching = (fighter.state in ("crouch", "crouch_block", "crouch_attack")
                 or (fighter.state == "attack"
                     and fighter.attack_key == "crouch_attack"))
    h = 70 if crouching else 100
    w = 56
    top = fighter.y - h
    return (fighter.x - w / 2, top, w, h)


def attack_hitbox(fighter, attack):
    """Hitbox for the active frames of `attack` relative to the fighter."""
    range_mult = attack.get("range", 1.0)
    reach = 100 * range_mult
    if fighter.state in ("crouch_attack",):
        top = fighter.y - 50
        hh = 40
    elif fighter.airborne:
        top = fighter.y - 60
        hh = 70
    elif attack.get("crouch"):
        top = fighter.y - 45
        hh = 35
    else:
        top = fighter.y - 95
        hh = 80
    if fighter.facing == 1:
        x = fighter.x + 10
    else:
        x = fighter.x - 10 - reach
    return (x, top, reach, hh)


def facing_offset(fighter, dist=0):
    return fighter.x + fighter.facing * dist


def angle_toward(fx, fy, tx, ty):
    return math.atan2(ty - fy, tx - fx)
