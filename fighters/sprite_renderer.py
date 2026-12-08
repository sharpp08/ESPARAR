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


def _frame_for(fighter):
    state = fighter.state
    if state in ("walk",):
        row, fps = 1, 8.0
    elif state == "run":
        row, fps = 2, 12.0
    elif state in ("crouch", "crouch_block", "crouch_attack", "block", "block_stun"):
        row, fps = 3, 5.0
    elif state in ("jump", "fall"):
        row, fps = 4, 7.0
    elif state == "attack":
        row = 4
        total = max(0.05, fighter.attack_total())
        progress = max(0.0, min(0.999, fighter.state_time / total))
        return row, min(4, int(progress * 5))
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
