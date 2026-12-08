"""Screen effects: trails, impact flashes, shockwaves, and projectiles."""
import math
import random

import pygame

import settings as S
from combat.hitbox import hurtbox


class Projectile:
    """Glowing energy projectile (Shadow Slash)."""
    __slots__ = ("x", "y", "vx", "owner", "damage", "alive", "trail", "kind",
                 "spin", "radius")

    def __init__(self, x, y, vx, owner, damage, kind="slash"):
        self.x = x; self.y = y; self.vx = vx
        self.owner = owner; self.damage = damage
        self.alive = True
        self.trail = []
        self.kind = kind
        self.spin = random.uniform(0, math.tau)
        self.radius = 16 if kind == "slash" else 22

    def update(self, dt, fighters, particles):
        self.x += self.vx * dt
        self.spin += dt * 12
        self.trail.append((self.x, self.y))
        if len(self.trail) > 14:
            self.trail.pop(0)
        if self.x < -100 or self.x > S.STAGE_WIDTH + 100:
            self.alive = False
        for f in fighters:
            if f is self.owner or f.state in ("defeat",) or f.dead:
                continue
            # Use the shared hitbox helper; FighterBase exposes hurtboxes
            # through this function rather than a per-instance attribute.
            hb = hurtbox(f)
            if (self.x > hb[0] - self.radius and self.x < hb[0] + hb[2] + self.radius
                    and self.y > hb[1] - self.radius and self.y < hb[1] + hb[3] + self.radius):
                f.take_damage(self.damage, attacker=self.owner,
                              blocked=False, counter=False, projectile=True)
                particles.emit(self.x, self.y, 26, S.C_ENERGY, speed=(60, 160),
                               life=(0.25, 0.6))
                self.alive = False
                break

    def draw(self, surf, cam_x, cam_y):
        cx = int(self.x - cam_x); cy = int(self.y - cam_y)
        for i, (tx, ty) in enumerate(self.trail):
            a = (i + 1) / len(self.trail)
            col = (int(S.C_ENERGY[0] * a * 0.8), int(S.C_ENERGY[1] * a * 0.8),
                   int(S.C_ENERGY[2] * a * 0.8))
            pygame.draw.circle(surf, col,
                               (int(tx - cam_x), int(ty - cam_y)),
                               int(self.radius * 0.55 * a) + 1)
        core = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(core, (120, 180, 255, 90), (32, 32), 30)
        pygame.draw.circle(core, (200, 230, 255, 200), (32, 32), 16)
        pygame.draw.ellipse(core, (255, 255, 255, 230),
                            (8, 26, 48, 12), 2)
        core.set_alpha(255)
        surf.blit(core, (cx - 32, cy - 32))


class EffectLayer:
    """Owns particles + projectiles + transient flashes for a match."""

    def __init__(self):
        from engine.particles import ParticleSystem
        self.particles = ParticleSystem()
        self.projectiles = []
        self.flashes = []       # (x, y, radius, color, life, max_life)
        self.shockwaves = []    # (x, y, radius, max_radius, life, max_life, color)

    def impact_flash(self, x, y, radius, color, life=0.12):
        self.flashes.append([x, y, radius, color, life, life])

    def shockwave(self, x, y, max_radius, color, life=0.45):
        self.shockwaves.append([x, y, 4, max_radius, life, life, color])

    def update(self, dt, fighters, shake_fn=None):
        self.particles.update(dt)
        for p in self.projectiles[:]:
            p.update(dt, fighters, self.particles)
            if not p.alive:
                self.projectiles.remove(p)
        for f in self.flashes:
            f[4] -= dt
        self.flashes = [f for f in self.flashes if f[4] > 0]
        for s in self.shockwaves:
            t = 1.0 - s[4] / s[5]
            s[2] = s[3] * s[4] / s[5]
            s[4] -= dt
        self.shockwaves = [s for s in self.shockwaves if s[4] > 0]

    def draw(self, surf, cam_x, cam_y):
        for f in self.flashes:
            t = f[4] / f[5]
            col = tuple(int(c * t) for c in f[3])
            pygame.draw.circle(surf, col, (int(f[0] - cam_x), int(f[1] - cam_y)),
                               int(f[2] * (1.2 - t * 0.4)), max(1, int(8 * t)))
        for s in self.shockwaves:
            t = s[4] / s[5]
            col = tuple(int(c * t) for c in s[6])
            pygame.draw.circle(surf, col, (int(s[0] - cam_x), int(s[1] - cam_y)),
                               int(s[2]), 2 + int(4 * t))
        for p in self.projectiles:
            p.draw(surf, cam_x, cam_y)
        self.particles.draw(surf, cam_x, cam_y)
