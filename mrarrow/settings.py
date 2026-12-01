"""Constants shared by the whole game: screen size, palette, physics and difficulty."""

import os
import sys

WEB = sys.platform == "emscripten"

# The game is drawn on a small pixel-art canvas and scaled up without smoothing.
VIEW_W, VIEW_H = 480, 270
SCALE = 2
WINDOW_W, WINDOW_H = VIEW_W * SCALE, VIEW_H * SCALE
FPS = 60
TITLE = "MrArrow"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# ---------------------------------------------------------------------------
# Palette (sunset over a meadow)
# ---------------------------------------------------------------------------
SKY_BANDS = [
    (37, 44, 84),
    (52, 56, 106),
    (80, 68, 126),
    (124, 82, 132),
    (182, 104, 124),
    (230, 140, 112),
    (246, 182, 120),
]
SUN = (255, 220, 150)
SUN_GLOW = (250, 196, 130)
CLOUD = (238, 164, 140)
CLOUD_SHADE = (196, 116, 126)
FAR_HILLS = (106, 70, 118)
MID_HILLS = (70, 54, 98)
TREES = (42, 38, 70)
GRASS = (64, 112, 78)
GRASS_LIGHT = (98, 150, 88)
DIRT = (70, 48, 52)
DIRT_DARK = (50, 34, 42)

INK = (24, 20, 37)
CREAM = (255, 242, 214)
MUTED = (178, 160, 170)
GOLD = (255, 200, 87)
RED = (226, 74, 74)
BLUE = (70, 146, 222)
RING_BLACK = (44, 38, 58)
RING_WHITE = (240, 234, 222)
WOOD = (156, 100, 62)
WOOD_DARK = (100, 62, 46)
STRAW = (224, 188, 112)
STEEL = (196, 204, 214)
GREEN = (120, 210, 120)

# Scoring rings, from the middle out: (fraction of the radius, points, colour)
RINGS = [
    (0.2, 10, GOLD),
    (0.4, 8, RED),
    (0.6, 6, BLUE),
    (0.8, 4, RING_BLACK),
    (1.0, 2, RING_WHITE),
]

# ---------------------------------------------------------------------------
# World layout and physics (pixels and seconds, on the 480x270 canvas)
# ---------------------------------------------------------------------------
GROUND_Y = 228
ARCHER_X = 46
GRAVITY = 260.0
MIN_SPEED = 150.0
MAX_SPEED = 385.0
CHARGE_TIME = 0.85          # seconds to draw the bow fully
AIM_SPEED = 75.0            # degrees per second with the keyboard
MIN_ANGLE, MAX_ANGLE = -25.0, 80.0
RELOAD_TIME = 0.35
ARROW_LEN = 16

START_ARROWS = 14
MAX_ARROWS = 20
REFUND = {10: 2, 8: 1}      # arrows given back for a bullseye or the red ring
HIT_HOLD = 0.65             # pause on a hit target before the next one appears


def difficulty(hits, rng):
    """Target and wind for the next target, given how many targets were hit so far."""
    h = hits
    target_x = 228 + min(h, 12) * 15 + rng.uniform(-8, 8)
    radius = max(9.0, 18.0 - h * 0.6)
    height = 26 + rng.uniform(0, min(h * 8, 90))
    if h >= 4:
        amp = min(8 + (h - 4) * 4, 40)
        speed = min(1.2 + (h - 4) * 0.15, 3.2)
    else:
        amp, speed = 0.0, 0.0
    # Keep a moving target on screen and above the grass.
    centre = min(GROUND_Y - height, GROUND_Y - radius - amp - 10)
    centre = max(centre, 40 + amp + radius)
    if h >= 2:
        wind = min(10 + (h - 2) * 6, 70) * rng.uniform(0.4, 1.0) * rng.choice((-1, 1))
    else:
        wind = 0.0
    preview = max(4, 14 - h)
    return {
        "x": target_x,
        "y": centre,
        "radius": radius,
        "amp": amp,
        "speed": speed,
        "wind": wind,
        "preview": preview,
    }
