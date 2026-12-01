# itch.io page kit

Everything you need to make the itch.io page for MrArrow. Upload it yourself from your own itch.io account.

## Upload steps
1. Download `mrarrow-<version>-html5.zip` (for example `mrarrow-v1.0.0-html5.zip`) from the [latest GitHub release](https://github.com/Prarambha369/MrArrow/releases/latest). You can also run `tools/build_web.sh` and use `build/mrarrow-web.zip`.
2. On itch.io, choose **Upload new project**.
3. Set **Kind of project** to **HTML**, upload the zip, and tick **This file will be played in the browser**.
4. Under **Embed options**, set the viewport to **960 × 540**, and tick **Mobile friendly** (landscape), **Automatically start on page load: off**, and **Fullscreen button**.
5. Fill in the fields below, add the cover and screenshots, and save as a draft. Try the draft page before you make it public.

## Title
MrArrow

## Short description / tagline
Draw, aim, let fly. A tiny pixel archery game you can finish over a coffee.

## Classification
Game. Genre: **Sports** (or Action). Release status: **Released**.

## Description
> **MrArrow** is a small archery game with a sunset pixel-art look.
>
> Aim your bow, hold to draw it back and let go. Arrows fly in an arc, so aim high. Every target you hit moves the next one further away. It gets smaller, starts sliding up and down, and the wind picks up.
>
> You start with 14 arrows. A bullseye gives back two and the red ring gives back one, so a good run can last a while. Hit targets in a row to multiply your points, up to ×4.
>
> A run takes one to two minutes. Your best score is saved in your browser.
>
> - Mouse, keyboard or touch controls
> - Hit-stop, screen shake and particles on every hit
> - Wind, moving targets and a shrinking aim guide as you go
> - Sound effects and a little folk tune (press M to mute)
>
> Made with Python and pygame (pygame-ce), running in the browser with pygbag. It started as a grade 9 class project. The source is on GitHub: https://github.com/Prarambha369/MrArrow

## Controls
| Action | Mouse / touch | Keyboard |
|--------|---------------|----------|
| Aim | Point / drag | UP / DOWN or W / S |
| Draw | Hold | Hold SPACE |
| Shoot | Let go | Release SPACE |
| Pause | ⏸ top right | P or ESC |
| Restart | Pause menu | R |
| Mute | 🔈 top right | M |
| Music | | N |

## Tags
archery, pixel-art, arcade, short, casual, sports, physics, python, pygame, one-button

## Other fields
- Inputs: Keyboard, Mouse, Touchscreen
- Average session: A few minutes
- Languages: English
- Accessibility: one-button play (mouse or touch only), mute option
- AI disclosure: itch.io asks whether generative AI was used. The code was written with help from an AI coding assistant, and the art and sound are drawn and synthesised by code. Answer the question the way you're comfortable with.
- Licence: code under Apache 2.0, art, font and sound under CC0

## Images
All images are captures of the real game, made by `tools/capture.py`.

| File | Use |
|------|-----|
| `cover-630x500.png` | Cover image (630 × 500) |
| `gameplay.gif` | Screenshot / animated preview |
| `screenshot-1-title.png` | Title screen |
| `screenshot-2-aim.png` | Drawing the bow with the aim guide |
| `screenshot-3-hit.png` | A hit, with particles and the score popup |
| `screenshot-4-wind.png` | A later target with wind and a streak |
| `screenshot-5-game-over.png` | Game over with a new best score |

Suggested page colours to match the game: background `#181425`, text `#fff2d6`, links `#ffc857`.
