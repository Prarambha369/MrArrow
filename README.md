# MrArrow

A small pixel-art archery game made with Python and pygame. It started as a grade 9 class project and now runs in the browser.

### ▶ [Play now in your browser](https://prarambha369.github.io/MrArrow/)

![MrArrow gameplay](docs/itch/gameplay.gif)

## How to play
Aim the bow, draw it back and let go. Arrows fly in an arc, so aim above the target. You start with 14 arrows. Hit the target to get the next one: it moves further away, gets smaller, starts sliding up and down, and the wind picks up. A run lasts about one to two minutes.

| Ring | Points | Bonus |
|------|--------|-------|
| Gold (bullseye) | 10 | +2 arrows |
| Red | 8 | +1 arrow |
| Blue | 6 | |
| Black | 4 | |
| White | 2 | |

Hit three targets in a row and your points are doubled, six in a row triples them, and nine in a row gives ×4. A miss resets the streak. The game ends when the quiver is empty, and your best score is saved.

## Controls
| Action | Mouse / touch | Keyboard |
|--------|---------------|----------|
| Aim | Point (or drag your finger) | UP / DOWN or W / S |
| Draw the bow | Hold the button / finger down | Hold SPACE |
| Shoot | Let go | Release SPACE |
| Pause | ⏸ button, top right | P or ESC |
| Restart | Pause menu or Play Again | R |
| Mute all sound | 🔈 button, top right | M |
| Music on/off | | N |

The yellow dots show where the arrow will start to fly. Later targets show fewer dots, and the wind isn't included, so watch the wind arrow at the top.

## Run it on your computer
Needs Python 3.10 or newer.
```sh
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
The window can be resized and keeps its shape. The game uses [pygame-ce](https://pyga.me/), a drop-in replacement for pygame (the code still says `import pygame`). If you already have plain `pygame` installed in the same environment, uninstall it first (`pip uninstall pygame`), because the two can't be installed together.

## Build the browser version
The web build uses [pygbag](https://pygame-web.github.io/), which runs pygame in the browser with WebAssembly.
```sh
pip install -r requirements.txt -r requirements-dev.txt
tools/build_web.sh
```
This writes `build/web/` (the site) and `build/mrarrow-web.zip` (index.html at the zip root, ready for itch.io). To try it, serve the folder with `python -m http.server -d build/web 8000` and open http://127.0.0.1:8000/. Use `127.0.0.1` rather than `localhost`, because pygbag treats `localhost` as its own dev server.

Every push to `main` builds the game and publishes it to GitHub Pages through `.github/workflows/web.yml`. Each pull request from a branch in this repository also gets a preview at `https://prarambha369.github.io/MrArrow/preview/pr-<number>/`. Pull requests from forks only get the build as a downloadable workflow artifact, and tagging a version (`v1.0.0`) attaches the itch.io zip to a GitHub release.

## Project layout
```
main.py              entry point (desktop and pygbag)
mrarrow/             the game: settings, game loop, entities, scenery, font, audio, saving
assets/sfx/          sound effects and music (OGG)
assets/icon.png      window and page icon
tools/               build script, sound generator, smoke test, bot, screenshot capture
docs/itch/           itch.io page kit: text, cover and screenshots
```
Useful tools:
- `python tools/smoke_test.py` runs a quick headless check (CI runs it too).
- `python tools/make_sounds.py` regenerates every sound from code (needs ffmpeg).
- `python tools/capture.py` re-records the screenshots, GIF and cover from the real game.
- `python tools/autoplay.py` lets a bot play many runs and prints how long they last.

## Credits and licences
- Code: Prarambha369 and grade 9 classmates, under the [Apache 2.0 licence](LICENSE).
- Pixel font: made for this game (`mrarrow/pixelfont.py`), CC0.
- Sound effects and music: made for this game by `tools/make_sounds.py`, which synthesises them from scratch with no samples. CC0.
- Graphics: drawn in code by the game, plus `assets/icon.png`, which the game generates. CC0.
- Browser runtime: [pygbag](https://github.com/pygame-web/pygbag) (MIT), loaded from its CDN.

The game uses no third-party art, fonts or sounds.

## Authors
- [Prarambha369](https://github.com/Prarambha369)
- Classmates of Grade 9
