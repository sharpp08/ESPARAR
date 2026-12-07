"""Renderer utilities: cached font loading and text/surface helpers."""
import os
import pygame

import settings as S

_FONT_CACHE = {}
_FONT_DIR = os.path.join(S.ASSET_DIR, "fonts")


def _find_font(size):
    key = "default_%d" % size
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = []
    if os.path.isdir(_FONT_DIR):
        candidates = [os.path.join(_FONT_DIR, f) for f in os.listdir(_FONT_DIR)
                      if f.lower().endswith((".ttf", ".otf"))]
    font = None
    for path in candidates:
        try:
            font = pygame.font.Font(path, size)
            break
        except Exception:
            continue
    if font is None:
        font = pygame.font.SysFont("consolas,arial", size)
    _FONT_CACHE[key] = font
    return font


def font(size):
    return _find_font(size)


def text(surf, string, size, x, y, color=S.C_WHITE, align="left",
         shadow=True, bold_spacing=0):
    """Draw text with optional drop shadow. `x, y` refer to the requested
    alignment of the text bounding box."""
    f = font(size)
    img = f.render(string, True, color)
    if shadow:
        sh = f.render(string, True, S.C_BLACK)
        rect = img.get_rect(**_align_kwargs(align, x, y))
        surf.blit(sh, (rect.x + 2, rect.y + 2))
        surf.blit(img, rect)
    else:
        rect = img.get_rect(**_align_kwargs(align, x, y))
        surf.blit(img, rect)
    return img.get_rect(**_align_kwargs(align, x, y))


def _align_kwargs(align, x, y):
    if align == "center":
        return dict(center=(x, y))
    if align == "midtop":
        return dict(midtop=(x, y))
    if align == "topleft":
        return dict(topleft=(x, y))
    if align == "midleft":
        return dict(midleft=(x, y))
    if align == "midright":
        return dict(midright=(x, y))
    return dict(center=(x, y))


def bar(surf, x, y, w, h, ratio, color, bg=(30, 30, 36), border=S.C_GREY,
        right_align=False):
    """Draw a filled bar. right_align fills from right edge toward left."""
    pygame.draw.rect(surf, bg, (x, y, w, h), border_radius=3)
    ratio = max(0.0, min(1.0, ratio))
    fw = int(w * ratio)
    if right_align:
        fx = x + w - fw
    else:
        fx = x
    if fw > 0:
        pygame.draw.rect(surf, color, (fx, y, fw, h), border_radius=3)
    pygame.draw.rect(surf, border, (x, y, w, h), 1, border_radius=3)


def hex_to_rgba(hexstr, alpha=255):
    hexstr = hexstr.lstrip("#")
    r, g, b = (int(hexstr[i:i + 2], 16) for i in (0, 2, 4))
    return (r, g, b, alpha)
