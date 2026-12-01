"""Record screenshots, a gameplay GIF and the itch.io cover from the real game.

    python tools/capture.py            # writes docs/itch/*.png and docs/itch/gameplay.gif

The bot in tools/autoplay.py plays while frames are saved. Needs ffmpeg for the GIF.
"""

import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoplay  # noqa: E402  (sets the dummy SDL drivers and sys.path)

import pygame  # noqa: E402

from mrarrow import game as G  # noqa: E402
from mrarrow import pixelfont as font  # noqa: E402
from mrarrow import settings as S  # noqa: E402

OUT = os.path.join(S.ROOT, "docs", "itch")


def save(game, name):
    game.render()
    path = os.path.join(OUT, name)
    pygame.image.save(game.screen, path)
    print("wrote", os.path.relpath(path, S.ROOT))


def frames(game, n):
    for _ in range(n):
        game.update(autoplay.DT)


def draw_until(game, frames_held, angle):
    """Start drawing the bow and stop just before release, for an aiming screenshot."""
    while not game.archer.ready():
        frames(game, 1)
    game.archer.angle = angle
    game.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    frames(game, frames_held)


def release(game):
    game.handle(pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE))


def fresh(screen, seed):
    game = G.Game(screen, seed=seed)
    game.audio.start = lambda: None
    game.best = 0
    return game


def screenshots(screen):
    game = fresh(screen, 3)
    game.best = 164
    frames(game, 30)
    save(game, "screenshot-1-title.png")

    # aiming at the first target
    game.start_game()
    frames(game, 20)
    ang, n = autoplay.solve(game)
    draw_until(game, n, ang)
    save(game, "screenshot-2-aim.png")
    # the hit, a few frames after impact
    release(game)
    for _ in range(200):
        frames(game, 1)
        if game.hits:
            break
    frames(game, 9)
    save(game, "screenshot-3-hit.png")

    # later on: wind and a moving target
    game = fresh(screen, 11)
    game.start_game()
    game.hits = 7
    game.score = 74
    game.streak = 4
    game.arrows_left = 9
    game.spawn_target()
    frames(game, 70)
    ang, n = autoplay.solve(game)
    draw_until(game, n - 6, ang + 2)
    save(game, "screenshot-4-wind.png")

    # game over with a new best
    game = fresh(screen, 5)
    game.start_game()
    game.score, game.hits, game.shots, game.bullseyes, game.best_streak = 138, 13, 19, 4, 6
    game.arrows_left = 0
    frames(game, 5)
    game.best = 120
    game.end_game()
    frames(game, 50)
    save(game, "screenshot-5-game-over.png")


def cover(screen):
    """630x500 cover: a real gameplay frame, cropped and scaled, with the title on top."""
    game = fresh(screen, 3)
    game.start_game()
    frames(game, 20)
    ang, n = autoplay.solve(game)
    draw_until(game, n, ang)
    game.render()
    # crop 252x200 (the cover's 630:500 ratio) around the archer and the target
    crop = pygame.Rect(0, 0, 252, 200)
    crop.bottomleft = (8, S.VIEW_H)
    art = game.world.subsurface(crop).copy()  # the scene without the HUD
    title = font.render("MRARROW", S.GOLD, 4)
    r = title.get_rect(midtop=(crop.width // 2, 14))
    art.blit(font.render("MRARROW", S.INK, 4), r.move(0, 2))
    art.blit(title, r)
    font.draw(art, "A LITTLE ARCHERY GAME", (crop.width // 2, r.bottom + 6), S.CREAM, 1, shadow=S.INK,
              anchor="midtop")
    big = pygame.transform.scale(art, (630, 500))
    path = os.path.join(OUT, "cover-630x500.png")
    pygame.image.save(big, path)
    print("wrote", os.path.relpath(path, S.ROOT))


def gif(screen):
    tmp = tempfile.mkdtemp(prefix="mrarrow-gif-")
    count = [0]
    tick = [0]

    def grab(game):
        tick[0] += 1
        if tick[0] % 2:
            return
        game.render()
        pygame.image.save(game.view, os.path.join(tmp, f"f{count[0]:05d}.png"))
        count[0] += 1

    game = fresh(screen, 8)
    rng = random.Random(2)
    for _ in range(40):
        game.update(autoplay.DT)
        grab(game)
    game.start_game()
    for shot in range(5):
        for _ in range(50):
            game.update(autoplay.DT)
            grab(game)
        ang, n = autoplay.solve(game)
        if shot == 2:
            ang += 2.5  # one miss keeps it honest
        ang += rng.gauss(0, 0.3)
        autoplay.shoot(game, ang, n, grab)
        for _ in range(80):
            game.update(autoplay.DT)
            grab(game)
    out = os.path.join(OUT, "gameplay.gif")
    pattern = os.path.join(tmp, "f%05d.png")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", pattern, "-vf",
                    "split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none",
                    "-loop", "0", out], check=True)
    shutil.rmtree(tmp)
    print("wrote", os.path.relpath(out, S.ROOT), f"({count[0]} frames)")


def icon():
    """32x32 window/favicon icon (target and arrow), saved at 64x64 in assets/."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.circle(surf, S.INK, (16, 16), 15)
    for frac, _, col in reversed(S.RINGS):
        pygame.draw.circle(surf, col, (16, 16), max(2, round(13 * frac)))
    from mrarrow.entities import draw_arrow_shape
    pygame.draw.line(surf, S.INK, (3, 29), (17, 15), 4)
    draw_arrow_shape(surf, (3, 29), (17, 15), 0.7071, -0.7071)
    pygame.draw.line(surf, S.WOOD, (4, 28), (16, 16), 2)
    path = os.path.join(S.ASSETS, "icon.png")
    pygame.image.save(pygame.transform.scale(surf, (64, 64)), path)
    print("wrote", os.path.relpath(path, S.ROOT))


def main():
    os.makedirs(OUT, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((S.WINDOW_W, S.WINDOW_H))
    # never touch the player's saved best score while capturing
    G.storage.save_best = lambda score: score
    icon()
    screenshots(screen)
    cover(screen)
    gif(screen)


if __name__ == "__main__":
    main()
