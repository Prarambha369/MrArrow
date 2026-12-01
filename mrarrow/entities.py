"""Things in the world: the archer, arrows, the target and visual effects."""

import math

import pygame

from . import pixelfont
from . import settings as S


def _pt(p):
    return (round(p[0]), round(p[1]))


class Archer:
    def __init__(self):
        self.x = S.ARCHER_X
        self.angle = 30.0       # degrees above the horizon
        self.power = 0.0        # 0..1 while drawing
        self.drawing = False
        self.reload = 0.0
        self.recoil = 0.0

    @property
    def pivot(self):
        return (self.x + 5, S.GROUND_Y - 21)

    def direction(self):
        a = math.radians(self.angle)
        return math.cos(a), -math.sin(a)

    def speed(self):
        # ease-out so a short tap is still useful and a full draw feels strong
        p = 1 - (1 - self.power) ** 2
        return S.MIN_SPEED + (S.MAX_SPEED - S.MIN_SPEED) * p

    def aim_at(self, pos):
        px, py = self.pivot
        dx, dy = pos[0] - px, py - pos[1]
        if abs(dx) < 1 and abs(dy) < 1:
            return
        ang = math.degrees(math.atan2(dy, max(dx, 0.5)))
        self.angle = max(S.MIN_ANGLE, min(S.MAX_ANGLE, ang))

    def update(self, dt):
        if self.drawing:
            self.power = min(1.0, self.power + dt / S.CHARGE_TIME)
        self.reload = max(0.0, self.reload - dt)
        self.recoil = max(0.0, self.recoil - dt * 6)

    def ready(self):
        return self.reload <= 0

    def release(self):
        """Fire: returns (position, velocity) for the new arrow."""
        dx, dy = self.direction()
        v = self.speed()
        px, py = self.pivot
        start = (px + dx * 6, py + dy * 6)
        self.power = 0.0
        self.drawing = False
        self.reload = S.RELOAD_TIME
        self.recoil = 1.0
        return start, (dx * v, dy * v)

    def draw(self, surf, has_arrow):
        x, g = self.x, S.GROUND_Y
        ink = S.INK
        # legs and body
        pygame.draw.line(surf, ink, (x - 3, g - 1), (x - 1, g - 9), 2)
        pygame.draw.line(surf, ink, (x + 4, g - 1), (x + 2, g - 9), 2)
        pygame.draw.rect(surf, ink, (x - 3, g - 22, 7, 14))
        # cape
        sway = int(self.recoil * 2)
        pygame.draw.polygon(surf, S.RED, [(x - 3, g - 22), (x - 9 - sway, g - 9), (x - 2, g - 11)])
        # head and hood
        pygame.draw.circle(surf, ink, (x + 1, g - 26), 4)
        pygame.draw.polygon(surf, S.RED, [(x - 3, g - 29), (x + 4, g - 31), (x - 6, g - 24)])
        dx, dy = self.direction()
        nx, ny = -dy, dx  # perpendicular
        px, py = self.pivot
        back = 2 + self.power * 7 - self.recoil * 2
        hand = (px - dx * back, py - dy * back)
        # arms
        bow_hand = (px + dx * 4, py + dy * 4)
        pygame.draw.line(surf, ink, (x + 1, g - 20), _pt(bow_hand), 2)
        pygame.draw.line(surf, ink, (x + 1, g - 19), _pt(hand), 2)
        # bow: a curve through the two tips and a point ahead of the hand
        bend = 4 + self.power * 2
        tip1 = (px + dx * 2 + nx * 11, py + dy * 2 + ny * 11)
        tip2 = (px + dx * 2 - nx * 11, py + dy * 2 - ny * 11)
        mid = (px + dx * (2 + bend * 1.8), py + dy * (2 + bend * 1.8))
        curve = []
        for i in range(9):
            t = i / 8
            a = (1 - t) ** 2
            b = 2 * (1 - t) * t
            c = t * t
            curve.append(_pt((a * tip1[0] + b * mid[0] + c * tip2[0], a * tip1[1] + b * mid[1] + c * tip2[1])))
        pygame.draw.lines(surf, S.WOOD, False, curve, 2)
        string_hand = hand if (self.drawing or has_arrow) else (px - dx * 1, py - dy * 1)
        pygame.draw.line(surf, S.CREAM, _pt(tip1), _pt(string_hand))
        pygame.draw.line(surf, S.CREAM, _pt(tip2), _pt(string_hand))
        if has_arrow:
            nock = hand
            head = (nock[0] + dx * S.ARROW_LEN, nock[1] + dy * S.ARROW_LEN)
            draw_arrow_shape(surf, nock, head, dx, dy)


def draw_arrow_shape(surf, tail, tip, dx, dy):
    pygame.draw.line(surf, S.WOOD, _pt(tail), _pt(tip))
    nx, ny = -dy, dx
    # head
    pygame.draw.polygon(surf, S.STEEL, [_pt(tip), _pt((tip[0] - dx * 3 + nx * 2, tip[1] - dy * 3 + ny * 2)),
                                        _pt((tip[0] - dx * 3 - nx * 2, tip[1] - dy * 3 - ny * 2))])
    # fletching
    for s in (1, -1):
        pygame.draw.line(surf, S.RED, _pt(tail), _pt((tail[0] - dx * 2 + nx * 2 * s, tail[1] - dy * 2 + ny * 2 * s)))
        pygame.draw.line(surf, S.RED, _pt((tail[0] + dx * 2, tail[1] + dy * 2)),
                         _pt((tail[0] + nx * 2 * s, tail[1] + ny * 2 * s)))


class Arrow:
    FLYING, IN_TARGET, IN_GROUND = range(3)

    def __init__(self, pos, vel):
        self.x, self.y = pos
        self.vx, self.vy = vel
        self.state = Arrow.FLYING
        self.dir = self._dir()
        self.trail = []
        self.life = 0.0
        self.offset = (0.0, 0.0)  # position relative to the target when stuck in it

    def _dir(self):
        sp = math.hypot(self.vx, self.vy) or 1
        return self.vx / sp, self.vy / sp

    def tip(self):
        return self.x + self.dir[0] * S.ARROW_LEN / 2, self.y + self.dir[1] * S.ARROW_LEN / 2

    def step(self, dt, wind):
        """Move one step. Returns the tip's previous and new positions."""
        before = self.tip()
        self.vx += wind * dt
        self.vy += S.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.dir = self._dir()
        self.trail.append((self.x, self.y))
        if len(self.trail) > 10:
            self.trail.pop(0)
        return before, self.tip()

    def stick(self, state, tip_pos):
        """Stop the arrow so that its tip sits at tip_pos."""
        self.state = state
        depth = 3
        self.x = tip_pos[0] - self.dir[0] * (S.ARROW_LEN / 2 - depth)
        self.y = tip_pos[1] - self.dir[1] * (S.ARROW_LEN / 2 - depth)
        self.trail = []
        self.life = 0.0

    def draw(self, surf):
        dx, dy = self.dir
        if self.state == Arrow.FLYING and len(self.trail) > 2:
            for i in range(len(self.trail) - 1):
                if i % 2 == 0:
                    surf.fill(S.CREAM if i > 5 else S.MUTED, (round(self.trail[i][0]), round(self.trail[i][1]), 1, 1))
        half = S.ARROW_LEN / 2
        tail = (self.x - dx * half, self.y - dy * half)
        tip = (self.x + dx * half, self.y + dy * half)
        draw_arrow_shape(surf, tail, tip, dx, dy)


class Target:
    def __init__(self, cfg, time=0.0):
        self.x = cfg["x"]
        self.base_y = cfg["y"]
        self.radius = cfg["radius"]
        self.amp = cfg["amp"]
        self.speed = cfg["speed"]
        self.phase = time
        self.y = self.base_y
        self.flash = 0.0
        self.appear = 0.0       # 0..1 grow-in animation
        self.wobble = 0.0
        self.active = True

    def update(self, dt, t):
        self.appear = min(1.0, self.appear + dt * 4)
        self.y = self.y_at(t)
        self.flash = max(0.0, self.flash - dt)
        self.wobble = max(0.0, self.wobble - dt * 3)

    def y_at(self, t):
        if not self.amp:
            return self.base_y
        return self.base_y + math.sin((t - self.phase) * self.speed) * self.amp

    def face_radius(self):
        """Radius of the face as drawn; smaller while the target grows in."""
        return self.radius * (0.3 + 0.7 * self.appear) if self.appear < 1 else self.radius

    def crossing(self, a, b, t, dt):
        """Where the step a->b (which ended at time t) crosses the target's face, moving right.

        Returns (x, y, centre_y) with the target's centre at the moment of crossing, or None.
        """
        if not self.active or not (a[0] < self.x <= b[0]):
            return None
        k = (self.x - a[0]) / (b[0] - a[0])
        y = a[1] + (b[1] - a[1]) * k
        centre = self.y_at(t - dt * (1 - k))
        if abs(y - centre) <= self.face_radius():
            return (self.x, y, centre)
        return None

    def points_at(self, y, centre):
        d = abs(y - centre) / self.face_radius()
        for frac, pts, _ in S.RINGS:
            if d <= frac:
                return pts
        return 0

    def draw(self, surf):
        x = round(self.x)
        y = round(self.y + math.sin(self.wobble * 30) * self.wobble * 2)
        # stand
        pygame.draw.line(surf, S.WOOD_DARK, (x + 2, S.GROUND_Y), (x + 2, round(self.base_y - self.amp)), 2)
        pygame.draw.line(surf, S.WOOD_DARK, (x - 3, S.GROUND_Y), (x + 2, S.GROUND_Y - 10), 1)
        pygame.draw.line(surf, S.WOOD_DARK, (x + 7, S.GROUND_Y), (x + 2, S.GROUND_Y - 10), 1)
        r = self.face_radius()
        w = max(3, r * 0.42)
        if self.flash > 0:
            pygame.draw.ellipse(surf, S.CREAM, (x - w - 1, y - r - 1, w * 2 + 2, r * 2 + 2))
            return
        # straw back, then rings from the outside in
        pygame.draw.ellipse(surf, S.STRAW, (x - w + 1, y - r - 1, w * 2 + 2, r * 2 + 2))
        for frac, _, col in reversed(S.RINGS):
            rr = r * frac
            ww = max(1, w * frac)
            pygame.draw.ellipse(surf, col, (round(x - ww), round(y - rr), max(2, round(ww * 2)), max(2, round(rr * 2))))
        pygame.draw.ellipse(surf, S.INK, (round(x - w), round(y - r), round(w * 2), round(r * 2)), 1)


class Particles:
    def __init__(self):
        self.items = []
        self.rings = []  # expanding shock rings: [x, y, life, max_life, colour, max_radius]

    def ring(self, x, y, color, radius=14, life=0.25):
        self.rings.append([x, y, life, life, color, radius])

    def burst(self, rng, x, y, colors, count, speed, gravity=200, life=0.6, up=False, sizes=(1, 1, 2)):
        for _ in range(count):
            ang = rng.uniform(math.pi * 0.9, math.pi * 2.1) if up else rng.uniform(0, math.tau)
            sp = rng.uniform(speed * 0.3, speed)
            lf = rng.uniform(life * 0.5, life)
            self.items.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp, lf, lf,
                               rng.choice(colors), rng.choice(sizes), gravity])

    def update(self, dt):
        alive = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[3] += p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[1] > S.GROUND_Y + 2:
                p[1] = S.GROUND_Y + 2
                p[2] *= 0.5
                p[3] *= -0.3
            alive.append(p)
        self.items = alive
        for r in self.rings:
            r[2] -= dt
        self.rings = [r for r in self.rings if r[2] > 0]

    def draw(self, surf):
        for x, y, life, max_life, col, radius in self.rings:
            t = 1 - life / max_life
            pygame.draw.circle(surf, col, (round(x), round(y)), max(2, round(radius * t)), 2 if t < 0.6 else 1)
        for x, y, _, _, life, maxlife, col, size, _ in self.items:
            s = size if life > maxlife * 0.4 else 1
            surf.fill(col, (round(x), round(y), s, s))


class FloatingText:
    def __init__(self, text, x, y, color, scale=1, life=0.9):
        self.text, self.x, self.y, self.color, self.scale = text, x, y, color, scale
        self.life = self.max_life = life

    def update(self, dt):
        self.life -= dt
        self.y -= 18 * dt

    def draw(self, surf):
        if self.life < self.max_life * 0.25 and int(self.life * 20) % 2:
            return  # blink out
        x = max(4 + pixelfont.text_width(self.text, self.scale) / 2,
                min(S.VIEW_W - 4 - pixelfont.text_width(self.text, self.scale) / 2, self.x))
        pixelfont.draw(surf, self.text, (x, self.y), self.color, self.scale, shadow=S.INK, anchor="center")
