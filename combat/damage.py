"""Damage resolution: modifiers, criticals, blocking, and health math."""
import random

import settings as S


def clamp_hp(hp):
    return max(0, int(hp))


def compute_damage(base, attacker, defender, blocked=False, counter=False,
                   critical=False):
    """Return final integer damage applied."""
    dmg = base
    lvl = getattr(attacker, "level", 1)
    dmg *= (1.0 + 0.03 * max(0, lvl - 1))
    if getattr(attacker, "awakened", False):
        dmg *= 1.5
    if getattr(attacker, "weapon", None) and attacker.weapon.upgrade > 0:
        dmg *= (1.0 + 0.05 * attacker.weapon.upgrade)
    if blocked:
        dmg = max(1, int(dmg * 0.25))
    if counter:
        dmg = int(dmg * 1.5)
    if critical:
        dmg = int(dmg * 1.5)
    return max(1, int(dmg))


def roll_critical(chance=0.08):
    import random
    return random.random() < chance


def knockback_damage(attack):
    """Chip damage dealt by knockback itself is 0; blocking takes chip."""
    return max(1, int(attack["block"]))
