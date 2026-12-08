"""Attack definitions. Each attack is a dict with timing (in seconds),
hit window, damage, and effects.  All combat timing is normalized to 60fps
second values so dt scaling works consistently."""

# base body (fists/feet) attacks
ATTACKS = {
    "light_punch": {
        "damage": 6, "startup": 0.08, "active": 0.08, "recovery": 0.14,
        "knockback": 140, "hitstun": 0.22, "energy": 8, "block": 1,
        "launcher": False, "air": False, "crouch": False, "weapon": False,
    },
    "heavy_punch": {
        "damage": 14, "startup": 0.17, "active": 0.12, "recovery": 0.30,
        "knockback": 300, "hitstun": 0.42, "energy": 15, "block": 5,
        "launcher": False, "air": False, "crouch": False, "weapon": False,
    },
    "front_kick": {
        "damage": 8, "startup": 0.12, "active": 0.10, "recovery": 0.22,
        "knockback": 200, "hitstun": 0.30, "energy": 10, "block": 2,
        "launcher": False, "air": False, "crouch": False, "weapon": False,
    },
    "heavy_kick": {
        "damage": 16, "startup": 0.22, "active": 0.14, "recovery": 0.36,
        "knockback": 410, "hitstun": 0.50, "energy": 18, "block": 6,
        "launcher": True, "air": False, "crouch": False, "weapon": False,
    },
    "air_attack": {
        "damage": 10, "startup": 0.06, "active": 0.24, "recovery": 0.0,
        "knockback": 180, "hitstun": 0.30, "energy": 10, "block": 2,
        "launcher": False, "air": True, "crouch": False, "weapon": False,
    },
    "crouch_attack": {
        "damage": 9, "startup": 0.12, "active": 0.10, "recovery": 0.22,
        "knockback": 190, "hitstun": 0.30, "energy": 11, "block": 2,
        "launcher": False, "air": False, "crouch": True, "weapon": False,
    },
    "combo_2": {
        "damage": 7, "startup": 0.08, "active": 0.08, "recovery": 0.12,
        "knockback": 150, "hitstun": 0.24, "energy": 9, "block": 1,
        "launcher": False, "air": False, "crouch": False, "weapon": False,
    },
    "combo_3": {
        "damage": 9, "startup": 0.10, "active": 0.10, "recovery": 0.30,
        "knockback": 300, "hitstun": 0.42, "energy": 14, "block": 3,
        "launcher": True, "air": False, "crouch": False, "weapon": False,
        "finisher": True,
    },
}

# weapon attacks (per weapon key)
WEAPON_ATTACKS = {
    "katana": {
        "weapon_light": {"damage": 8, "startup": 0.09, "active": 0.09, "recovery": 0.18,
                         "knockback": 180, "hitstun": 0.26, "energy": 10, "block": 2},
        "weapon_heavy": {"damage": 16, "startup": 0.22, "active": 0.12, "recovery": 0.36,
                         "knockback": 340, "hitstun": 0.46, "energy": 18, "block": 5,
                         "finisher": True},
    },
    "dual_blades": {
        "weapon_light": {"damage": 6, "startup": 0.06, "active": 0.07, "recovery": 0.12,
                         "knockback": 130, "hitstun": 0.22, "energy": 8, "block": 1},
        "weapon_heavy": {"damage": 11, "startup": 0.16, "active": 0.10, "recovery": 0.26,
                         "knockback": 280, "hitstun": 0.40, "energy": 14, "block": 4,
                         "finisher": True},
    },
    "heavy_sword": {
        "weapon_light": {"damage": 10, "startup": 0.16, "active": 0.10, "recovery": 0.30,
                         "knockback": 240, "hitstun": 0.34, "energy": 12, "block": 3},
        "weapon_heavy": {"damage": 22, "startup": 0.34, "active": 0.14, "recovery": 0.46,
                         "knockback": 460, "hitstun": 0.56, "energy": 24, "block": 7,
                         "finisher": True},
    },
    "spear": {
        "weapon_light": {"damage": 9, "startup": 0.12, "active": 0.10, "recovery": 0.22,
                         "knockback": 180, "hitstun": 0.28, "energy": 11, "block": 2,
                         "range": 1.35},
        "weapon_heavy": {"damage": 15, "startup": 0.24, "active": 0.12, "recovery": 0.34,
                         "knockback": 330, "hitstun": 0.46, "energy": 17, "block": 5,
                         "range": 1.5, "finisher": True},
    },
    "gauntlets": {
        "weapon_light": {"damage": 9, "startup": 0.07, "active": 0.08, "recovery": 0.14,
                         "knockback": 190, "hitstun": 0.24, "energy": 11, "block": 2,
                         "range": 0.8},
        "weapon_heavy": {"damage": 17, "startup": 0.20, "active": 0.10, "recovery": 0.32,
                         "knockback": 400, "hitstun": 0.50, "energy": 20, "block": 6,
                         "range": 0.85, "finisher": True},
    },
    "shadow_blade": {
        "weapon_light": {"damage": 10, "startup": 0.08, "active": 0.09, "recovery": 0.16,
                         "knockback": 200, "hitstun": 0.28, "energy": 14, "block": 2,
                         "special": "life_steal"},
        "weapon_heavy": {"damage": 18, "startup": 0.24, "active": 0.12, "recovery": 0.36,
                         "knockback": 380, "hitstun": 0.48, "energy": 22, "block": 5,
                         "special": "hex", "finisher": True},
    },
}

# combo step order when chaining light attacks
COMBO_CHAIN = ["light_punch", "combo_2", "combo_3"]
COMBO_WINDOW = 0.55   # seconds allowed to continue a combo


def weapon_base(weapon_key, slot):
    """Return a complete attack dict for a weapon slot (light/heavy)."""
    if weapon_key not in WEAPON_ATTACKS:
        return ATTACKS["light_punch"] if slot == "light" else ATTACKS["heavy_punch"]
    key = "weapon_light" if slot == "light" else "weapon_heavy"
    return dict(WEAPON_ATTACKS[weapon_key][key])
