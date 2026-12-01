"""Best-score storage: localStorage in the browser, a small file on desktop."""

import os
import tempfile

from .settings import ROOT, WEB

KEY = "mrarrow.best"
BEST_FILE = os.path.join(ROOT, "highscore.txt")


def load_best():
    try:
        if WEB:
            import platform  # pygbag's browser bridge

            value = platform.window.localStorage.getItem(KEY)
            return int(value) if value else 0
        with open(BEST_FILE) as f:
            return int(f.read().strip() or 0)
    except Exception:  # missing file, blocked storage, bad value
        return 0


def save_best(score):
    """Save the best score. Returns True if it was written."""
    try:
        if WEB:
            import platform

            platform.window.localStorage.setItem(KEY, str(int(score)))
            return True
        # write to a temp file first so a crash never leaves a half-written file
        fd, tmp = tempfile.mkstemp(dir=ROOT, prefix=".highscore-")
        with os.fdopen(fd, "w") as f:
            f.write(str(int(score)))
        os.replace(tmp, BEST_FILE)
        return True
    except Exception as exc:
        print("MrArrow: could not save best score:", exc)
        return False
