"""Sprite-sheet rendering for the player and enemy fighters.

Sheets are optional: if an asset is absent or cannot be loaded, the existing
procedural renderer remains active.
"""
import os
import pygame
import settings as S

_FRAME_W = 160
_FRAME_H = 200
_COLUMNS = 5
_CACHE = {}


def _load(kind):
    if kind in _CACHE:
        return _CACHE[kind]
    path = os.path.join(S.ASSET_DIR, "sprites", kind + "_sprites.png")
    try:
        sheet = pygame.image.load(path).convert_alpha()
        if sheet.get_width() < _FRAME_W * _COLUMNS or sheet.get_height() < _FRAME_H * 5:
            return None
        _CACHE[kind] = sheet
        return sheet
    except (pygame.error, OSError):
        return None


def _attack_frame(fighter):
    """Choose an authored attack pose from the final atlas row.

    Light attacks use a fast straight-strike sequence. Heavy attacks use a
    longer loaded-up pose, a committed impact pose, and a slower recovery.
    The sprite timing follows the existing combat data, so hit windows and
    damage remain controlled by the combat system.
    """
    data = fighter.attack_data or {}
    key = fighter.attack_key or "light_punch"
    startup = max(0.01, float(data.get("startup", 0.1)))
    active = max(0.01, float(data.get("active", 0.1)))
    recovery = max(0.01, float(data.get("recovery", 0.1)))
    t = max(0.0, float(fighter.state_time))

    heavy = (
        key in ("heavy_punch", "heavy_kick", "combo_3")
        or key == "weapon_heavy"
    )
    if heavy:
        # Col 2: loaded wind-up; col 4: committed heavy impact;
        # col 3: follow-through; col 0: return to guard.
        if t < startup:
            return 2
        if t < startup + active:
            return 4
        if t < startup + active + recovery * 0.58:
            return 3
        return 0

    if key == "combo_2":
        # The second light hit uses a different strike pose to make the
        # three-hit light chain read as separate punches.
        if t < startup:
            return 3
        if t < startup + active:
            return 1
    else:
        if t < startup:
            return 0
        if t < startup + active:
            return 1

    if t < startup + active + recovery * 0.52:
        return 3
    return 0


def _frame_for(fighter):
    state = fighter.state
    if state in ("walk",):
        row, fps = 1, 8.0
    elif state == "run":
        row, fps = 2, 12.0
    elif state in ("crouch", "crouch_block", "crouch_attack", "block", "block_stun"):
        row, fps = 3, 5.0
    elif state in ("jump", "fall"):
        row, fps = 2, 7.0
    elif state == "attack":
        return 4, _attack_frame(fighter)
    elif state in ("hit", "knockback", "defeat"):
        row, fps = 0, 5.0
    elif state == "dodge":
        row, fps = 2, 12.0
    elif state == "victory":
        row, fps = 0, 3.0
    else:
        row, fps = 0, 3.0
    return row, int(fighter.anim_time * fps) % _COLUMNS

def draw_fighter(surf, fighter, cam_x, cam_y):
    """Draw a fighter from its character atlas; return False for fallback."""
    kind = getattr(fighter, "sprite_kind", None)
    if kind not in ("player", "enemy"):
        return False
    sheet = _load(kind)
    if sheet is None:
        return False

    row, col = _frame_for(fighter)
    frame = sheet.subsurface((col * _FRAME_W, row * _FRAME_H,
                              _FRAME_W, _FRAME_H))
    # Match the existing fighter scale while keeping a consistent foot baseline.
    scale = 0.78 * max(0.65, min(1.35, float(fighter.scale)))
    size = (max(1, int(_FRAME_W * scale)),
            max(1, int(_FRAME_H * scale)))
    image = pygame.transform.smoothscale(frame, size)
    if fighter.facing < 0:
        image = pygame.transform.flip(image, True, False)

    if fighter.flash_timer > 0:
        image = image.copy()
        tint = pygame.Surface(image.get_size(), pygame.SRCALPHA)
        tint.fill((255, 65, 65, 90))
        image.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    x = int(fighter.x - cam_x - image.get_width() / 2)
    y = int(fighter.y - cam_y - image.get_height())
    shadow_w = max(24, int(image.get_width() * 0.62))
    pygame.draw.ellipse(
        surf, (5, 5, 8, 115),
        (int(fighter.x - cam_x - shadow_w / 2),
         int(fighter.y - cam_y - 5), shadow_w, 10)
    )
    surf.blit(image, (x, y))
    return True
