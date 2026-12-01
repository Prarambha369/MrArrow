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
    """Store `score` unless a higher one is already stored (say, from another tab).

    Returns the best score now stored, or None if it could not be written.
    """
    best = max(int(score), load_best())
    try:
        if WEB:
            import platform

            platform.window.localStorage.setItem(KEY, str(best))
            return best
        # write to a temp file first so a crash never leaves a half-written file
        fd, tmp = tempfile.mkstemp(dir=ROOT, prefix=".highscore-")
        try:
            with os.fdopen(fd, "w") as f:
                f.write(str(best))
            os.replace(tmp, BEST_FILE)
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        return best
    except Exception as exc:
        print("MrArrow: could not save best score:", exc)
        return None
