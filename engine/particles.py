"""Particle system: pooled, capped, delta-time driven."""
import math
import random
import numpy as np

MAX_PARTICLES = 900


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color",
                 "drag", "grav", "shape")

    def __init__(self, x, y, vx, vy, life, size, color, drag=0.9, grav=0.0,
                 shape="circle"):
        self.x = x; self.y = y
        self.vx = vx; self.vy = vy
        self.life = life; self.max_life = life
        self.size = size; self.color = color
        self.drag = drag; self.grav = grav; self.shape = shape


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def emit(self, x, y, count, color, speed=(30, 90), life=(0.3, 0.8),
             size=(2, 5), grav=0.0, drag=0.9, shape="circle", angle=None,
             spread=math.tau):
        if len(self.particles) + count > MAX_PARTICLES:
            count = max(0, MAX_PARTICLES - len(self.particles))
        for _ in range(count):
            a = random.uniform(angle, angle + spread) if angle is not None else random.uniform(0, math.tau)
            s = random.uniform(*speed)
            self.particles.append(Particle(
                x, y,
                math.cos(a) * s, math.sin(a) * s,
                random.uniform(*life), random.uniform(*size),
                color, drag, grav, shape))

    def emit_line(self, x0, y0, x1, y1, count, color, life=(0.2, 0.5),
                  size=(2, 4)):
        for i in range(count):
            t = i / max(1, count - 1)
            px = x0 + (x1 - x0) * t + random.uniform(-3, 3)
            py = y0 + (y1 - y0) * t + random.uniform(-3, 3)
            self.particles.append(Particle(px, py, random.uniform(-40, 40),
                                            random.uniform(-40, 40),
                                            random.uniform(*life),
                                            random.uniform(*size), color))

    def update(self, dt):
        alive = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= p.drag ** (dt * 60)
            p.vy = p.vy * (p.drag ** (dt * 60)) + p.grav * dt
            if p.grav:
                p.vy += p.grav * dt
            alive.append(p)
        self.particles = alive

    def draw(self, surf, cam_x, cam_y):
        for p in self.particles:
            a = max(0, min(1, p.life / p.max_life))
            r = int(p.size * (0.5 + a * 0.5))
            col = (min(255, int(p.color[0] * (0.6 + a * 0.6))),
                   min(255, int(p.color[1] * (0.6 + a * 0.6))),
                   min(255, int(p.color[2] * (0.6 + a * 0.6))))
            x = int(p.x - cam_x)
            y = int(p.y - cam_y)
            if p.shape == "spike":
                pygame_line(surf, col, x, y, int(x + p.vx * 0.02), int(y + p.vy * 0.02), r)
            else:
                pygame_circle(surf, col, x, y, r)


def pygame_circle(surf, color, x, y, r):
    import pygame
    pygame.draw.circle(surf, color, (x, y), max(1, r))


def pygame_line(surf, color, x0, y0, x1, y1, width=2):
    import pygame
    pygame.draw.line(surf, color, (x0, y0), (x1, y1), width)
