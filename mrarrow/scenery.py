"""The backdrop: sky, sun, hills and meadow, plus drifting clouds and wind motes."""

import math
import random

import pygame

from . import settings as S


def _ridge(rng, base, rough, step):
    """Points along a hill line from left to right."""
    pts = []
    phase = rng.uniform(0, 6.28)
    for x in range(0, S.VIEW_W + step, step):
        y = base + math.sin(x * 0.013 + phase) * rough + math.sin(x * 0.041 + phase * 2) * rough * 0.4
        pts.append((x, int(y)))
    return pts


def make_background(seed=7):
    rng = random.Random(seed)
    bg = pygame.Surface((S.VIEW_W, S.VIEW_H))
    # stepped sky bands give the pixel-art sunset look
    band_h = S.GROUND_Y / len(S.SKY_BANDS)
    for i, col in enumerate(S.SKY_BANDS):
        bg.fill(col, (0, int(i * band_h), S.VIEW_W, int(band_h) + 2))
    # dithered seams between bands
    for i in range(1, len(S.SKY_BANDS)):
        y = int(i * band_h)
        for x in range(0, S.VIEW_W, 2):
            bg.set_at((x + (i % 2), y - 1), S.SKY_BANDS[i])
            bg.set_at((x + 1 - (i % 2), y), S.SKY_BANDS[i - 1])
    # sun with a soft halo
    sx, sy = 300, 150
    pygame.draw.circle(bg, S.SUN_GLOW, (sx, sy), 30)
    pygame.draw.circle(bg, S.SUN, (sx, sy), 22)
    # hills, far to near
    for base, rough, col, step in ((168, 16, S.FAR_HILLS, 6), (190, 12, S.MID_HILLS, 4)):
        pts = _ridge(rng, base, rough, step)
        pygame.draw.polygon(bg, col, [(0, S.VIEW_H)] + pts + [(S.VIEW_W, S.VIEW_H)])
    # tree line: little round crowns
    for x in range(-4, S.VIEW_W + 8, 7):
        h = rng.randint(8, 18)
        top = 214 - h
        pygame.draw.rect(bg, S.TREES, (x, top + 4, 7, S.GROUND_Y - top))
        pygame.draw.circle(bg, S.TREES, (x + 3, top + 4), 5)
    # meadow
    bg.fill(S.GRASS, (0, S.GROUND_Y, S.VIEW_W, S.VIEW_H - S.GROUND_Y))
    bg.fill(S.GRASS_LIGHT, (0, S.GROUND_Y, S.VIEW_W, 2))
    bg.fill(S.DIRT, (0, S.GROUND_Y + 22, S.VIEW_W, S.VIEW_H))
    bg.fill(S.DIRT_DARK, (0, S.GROUND_Y + 22, S.VIEW_W, 2))
    for _ in range(140):
        x = rng.randrange(S.VIEW_W)
        y = rng.randrange(S.GROUND_Y + 3, S.GROUND_Y + 21)
        bg.fill(S.GRASS_LIGHT if rng.random() < 0.6 else S.TREES, (x, y, 1, rng.choice((1, 2))))
    for _ in range(60):
        x = rng.randrange(S.VIEW_W)
        y = rng.randrange(S.GROUND_Y + 25, S.VIEW_H)
        bg.fill(S.DIRT_DARK, (x, y, 2, 1))
    # grass tufts on the horizon line
    for x in range(0, S.VIEW_W, 3):
        if rng.random() < 0.5:
            bg.fill(S.GRASS_LIGHT, (x, S.GROUND_Y - 1, 1, 1))
    return bg


class Cloud:
    def __init__(self, rng, x=None):
        self.rng = rng
        self.reset(x)

    def reset(self, x=None):
        rng = self.rng
        self.w = rng.randint(30, 70)
        self.x = rng.uniform(0, S.VIEW_W) if x is None else x
        self.y = rng.uniform(20, 110)
        self.speed = rng.uniform(3, 7)
        # bumps along the top, tallest near the middle
        count = max(2, self.w // 14)
        self.puffs = []
        for i in range(count):
            t = (i + 0.5) / count
            r = int(4 + 6 * math.sin(t * math.pi) + rng.randint(-1, 1))
            self.puffs.append((int(t * self.w), r))

    def update(self, dt, wind):
        self.x += (self.speed + wind * 0.15) * dt
        if self.x > S.VIEW_W + 40:
            self.reset(-self.w - 30)
        elif self.x < -self.w - 40:
            self.reset(S.VIEW_W + 30)

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        for px, r in self.puffs:
            pygame.draw.circle(surf, S.CLOUD, (x + px, y - r // 2), r)
        pygame.draw.rect(surf, S.CLOUD, (x - 4, y - 3, self.w + 8, 6), border_radius=3)
        pygame.draw.rect(surf, S.CLOUD_SHADE, (x - 2, y + 2, self.w + 4, 2))


class Motes:
    """Specks of pollen blown by the wind; they show its direction and strength."""

    def __init__(self, rng, count=26):
        self.rng = rng
        self.items = [[rng.uniform(0, S.VIEW_W), rng.uniform(40, S.GROUND_Y), rng.uniform(0, 6.28)]
                      for _ in range(count)]

    def update(self, dt, wind):
        vx = wind * 0.9 + (4 if wind >= 0 else -4)  # always drift the way the wind blows
        for m in self.items:
            m[0] += vx * dt
            m[2] += dt * 2
            m[1] += math.sin(m[2]) * 6 * dt
            if m[0] > S.VIEW_W + 2:
                m[0], m[1] = -2, self.rng.uniform(40, S.GROUND_Y)
            elif m[0] < -2:
                m[0], m[1] = S.VIEW_W + 2, self.rng.uniform(40, S.GROUND_Y)

    def draw(self, surf, wind):
        length = 1 + int(min(abs(wind), 70) / 18)
        for x, y, _ in self.items:
            surf.fill(S.CLOUD, (int(x), int(y), length, 1))
