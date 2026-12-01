"""Headless check that the game starts, shoots, pauses, scores and ends.

    python tools/smoke_test.py
"""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from mrarrow import game as G  # noqa: E402
from mrarrow import settings as S  # noqa: E402

saved = []
G.storage.save_best = lambda score: saved.append(score) or score  # keep the real best score untouched


def post(game, kind, **kw):
    game.handle(pygame.event.Event(kind, **kw))


def run(game, frames):
    for _ in range(frames):
        game.update(1 / 60)
        game.render()


def main():
    screen = G.create_window()
    game = G.Game(screen, seed=1)
    game.best = 0
    run(game, 5)
    assert game.state == G.TITLE

    post(game, pygame.MOUSEBUTTONDOWN, button=1, pos=(400, 300))
    post(game, pygame.MOUSEBUTTONUP, button=1, pos=(400, 300))
    assert game.state == G.PLAYING, game.state
    assert game.shots == 0, "the click that starts the game must not shoot"

    # mouse: hold to draw, release to shoot exactly one arrow
    px, py = game.archer.pivot
    pos = ((px + 100) * S.SCALE, (py - 80) * S.SCALE)
    post(game, pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
    run(game, 30)
    assert game.archer.drawing and game.archer.power > 0.3
    post(game, pygame.MOUSEBUTTONUP, button=1, pos=pos)
    assert game.shots == 1 and game.arrows_left == S.START_ARROWS - 1

    # pause clears the draw and freezes the world
    post(game, pygame.KEYDOWN, key=pygame.K_SPACE)
    run(game, 40)
    post(game, pygame.KEYDOWN, key=pygame.K_ESCAPE)
    assert game.state == G.PAUSED and not game.archer.drawing
    t = game.t
    run(game, 30)
    assert game.t == t
    post(game, pygame.KEYDOWN, key=pygame.K_p)
    assert game.state == G.PLAYING

    # a quick tap (press and release in the same frame) still shoots
    run(game, 30)
    shots = game.shots
    post(game, pygame.KEYDOWN, key=pygame.K_SPACE)
    post(game, pygame.KEYUP, key=pygame.K_SPACE)
    assert game.shots == shots + 1, "quick tap should fire"

    # a tap during the reload is kept and fires once the bow is ready
    shots = game.shots
    post(game, pygame.KEYDOWN, key=pygame.K_SPACE)
    post(game, pygame.KEYUP, key=pygame.K_SPACE)
    assert game.shots == shots
    run(game, 30)
    assert game.shots == shots + 1, "queued tap should fire after reloading"

    # releasing a different input than the one that drew the bow does not fire
    run(game, 30)
    post(game, pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
    run(game, 10)
    post(game, pygame.KEYUP, key=pygame.K_SPACE)
    assert game.shots == shots + 1 and game.archer.drawing
    post(game, pygame.MOUSEBUTTONUP, button=1, pos=pos)
    assert game.shots == shots + 2

    # a guaranteed hit: aim straight through the target centre with no gravity
    gravity = S.GRAVITY
    S.GRAVITY = 0.0
    game.cfg["wind"] = 0.0
    game.target.amp = 0.0
    run(game, 200)  # let earlier arrows land
    game.archer.aim_at((game.target.x, game.target.y))
    post(game, pygame.KEYDOWN, key=pygame.K_SPACE)
    run(game, 60)
    post(game, pygame.KEYUP, key=pygame.K_SPACE)
    run(game, 120)
    S.GRAVITY = gravity
    assert game.hits == 1 and game.score > 0, (game.hits, game.score)

    # use up the quiver with the keyboard; the run must end
    while game.arrows_left > 0:
        post(game, pygame.KEYDOWN, key=pygame.K_SPACE)
        run(game, 10)
        post(game, pygame.KEYUP, key=pygame.K_SPACE)
        run(game, 25)
    run(game, 400)
    assert game.state == G.GAME_OVER, game.state
    assert saved == [game.score], saved

    post(game, pygame.KEYDOWN, key=pygame.K_r)
    assert game.state == G.PLAYING and game.score == 0
    print("smoke test passed")


if __name__ == "__main__":
    main()
