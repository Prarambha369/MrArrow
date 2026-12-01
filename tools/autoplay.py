"""A simple bot that plays MrArrow, used to tune difficulty and to record screenshots.

    python tools/autoplay.py              # simulate runs and print how long they last
"""

import math
import os
import random
import statistics
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from mrarrow import game as G  # noqa: E402
from mrarrow import settings as S  # noqa: E402

DT = 1 / 60
FULL = round(S.CHARGE_TIME * 60)  # frames for a full draw


def predict(game, angle, frames, wait):
    """Vertical miss distance at the target for a shot fired `wait` seconds from now."""
    a = math.radians(angle)
    dx, dy = math.cos(a), -math.sin(a)
    p = min(1.0, frames / FULL)
    p = 1 - (1 - p) ** 2
    sp = S.MIN_SPEED + (S.MAX_SPEED - S.MIN_SPEED) * p
    px, py = game.archer.pivot
    x, y = px + dx * 6 + dx * S.ARROW_LEN / 2, py + dy * 6 + dy * S.ARROW_LEN / 2
    vx, vy = dx * sp, dy * sp
    tgt = game.target
    t = 0.0
    wind = game.cfg["wind"]
    while t < 4:
        bx = x
        by = y
        vx += wind * DT
        vy += S.GRAVITY * DT
        x += vx * DT
        y += vy * DT
        t += DT
        if bx < tgt.x <= x:
            k = (tgt.x - bx) / (x - bx)
            cy = by + (y - by) * k
            when = game.t + wait + t
            ty = tgt.base_y + (math.sin((when - tgt.phase) * tgt.speed) * tgt.amp if tgt.amp else 0)
            return cy - ty
        if y > S.GROUND_Y:
            return 999
    return 999


def solve(game):
    best = (999, 30, FULL)
    for frames in range(8, FULL + 1, 2):
        wait = frames * DT
        for ang10 in range(-100, 700, 10):
            ang = ang10 / 10
            err = abs(predict(game, ang, frames, wait))
            if err < best[0]:
                best = (err, ang, frames)
    _, ang, frames = best
    # refine angle
    for ang100 in range(int(ang * 100) - 100, int(ang * 100) + 100, 5):
        err = abs(predict(game, ang100 / 100, frames, frames * DT))
        if err < best[0]:
            best = (err, ang100 / 100, frames)
    return best[1], best[2]


def step(game, on_frame=None):
    game.update(DT)
    if on_frame:
        on_frame(game)


def shoot(game, angle, frames, on_frame=None):
    while not game.archer.ready():
        step(game, on_frame)
    game.archer.angle = max(S.MIN_ANGLE, min(S.MAX_ANGLE, angle))
    game.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    for _ in range(frames):
        step(game, on_frame)
    game.handle(pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE))


def play_run(game, rng, aim_err, power_err, think=3.0, on_frame=None, max_seconds=600):
    game.start_game()
    elapsed = 0
    while game.state == G.PLAYING and elapsed < max_seconds * 60:
        for _ in range(int(think * 60)):  # the player looks and aims
            step(game, on_frame)
            elapsed += 1
        if game.state != G.PLAYING or game.arrows_left == 0:
            for _ in range(240):
                step(game, on_frame)
                elapsed += 1
                if game.state != G.PLAYING:
                    break
            continue
        ang, frames = solve(game)
        # a human misjudges a little, more so in wind
        wind_err = abs(game.cfg["wind"]) / 70
        ang += rng.gauss(0, aim_err * (1 + wind_err))
        frames = max(1, min(FULL, round(frames + rng.gauss(0, power_err * (1 + wind_err)))))
        shoot(game, ang, frames, on_frame)
        elapsed += frames
    return elapsed / 60


def main():
    pygame.init()
    screen = pygame.display.set_mode((S.WINDOW_W, S.WINDOW_H))
    G.storage.save_best = lambda score: score  # don't overwrite the player's best score
    for label, aim, power in (("sharp", 1.0, 1.0), ("good", 2.0, 2.0), ("average", 3.5, 3.0), ("new", 6.0, 5.0)):
        times, scores, hits = [], [], []
        for seed in range(6):
            rng = random.Random(seed)
            game = G.Game(screen, seed=seed)
            game.audio.start = lambda: None
            times.append(play_run(game, rng, aim, power))
            scores.append(game.score)
            hits.append(game.hits)
        print(f"{label:8} run {statistics.mean(times):5.1f}s (min {min(times):5.1f}, max {max(times):5.1f})"
              f"  score {statistics.mean(scores):6.1f}  targets {statistics.mean(hits):4.1f}")


if __name__ == "__main__":
    main()
