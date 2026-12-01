"""MrArrow: game states, input, the update step and drawing."""

import asyncio
import math
import os
import random

import pygame

from . import pixelfont as font
from . import settings as S
from . import storage
from .audio import Audio
from .entities import Archer, Arrow, FloatingText, Particles, Target
from .scenery import Cloud, Motes, make_background

TITLE, PLAYING, PAUSED, GAME_OVER = "title", "playing", "paused", "game_over"


class Button:
    def __init__(self, label, center, width=96):
        self.label = label
        self.rect = pygame.Rect(0, 0, width, 17)
        self.rect.center = center

    def draw(self, surf, hover):
        r = self.rect
        pygame.draw.rect(surf, S.INK, r.move(0, 2))
        pygame.draw.rect(surf, S.GOLD if hover else S.CREAM, r)
        pygame.draw.rect(surf, S.INK, r, 1)
        font.draw(surf, self.label, r.center, S.INK, anchor="center")


class Game:
    def __init__(self, screen, seed=None):
        self.screen = screen
        self.view = pygame.Surface((S.VIEW_W, S.VIEW_H))
        self.world = pygame.Surface((S.VIEW_W, S.VIEW_H))
        self.shade = pygame.Surface((S.VIEW_W, S.VIEW_H), pygame.SRCALPHA)
        self.shade.fill((*S.INK, 170))
        self.band = pygame.Surface((S.VIEW_W, 28), pygame.SRCALPHA)
        self.band.fill((*S.INK, 150))
        self.background = make_background()
        self.rng = random.Random(seed)
        self.audio = Audio()
        self.best = storage.load_best()
        self.best_saved = self.best
        self.clouds = [Cloud(self.rng) for _ in range(5)]
        self.motes = Motes(self.rng)
        self.clock = pygame.time.Clock()
        self.running = True
        self.pointer = (0, 0)
        self.state = TITLE
        self.play_button = Button("PLAY", (S.VIEW_W // 2, 160))
        self.resume_button = Button("RESUME", (S.VIEW_W // 2, 128))
        self.restart_button = Button("RESTART", (S.VIEW_W // 2, 152))
        self.again_button = Button("PLAY AGAIN", (S.VIEW_W // 2, 196))
        self.sound_icon = pygame.Rect(S.VIEW_W - 30, 4, 12, 12)
        self.pause_icon = pygame.Rect(S.VIEW_W - 16, 4, 12, 12)
        self.new_run()

    # ------------------------------------------------------------------ flow
    def new_run(self):
        self.archer = Archer()
        self.arrows = []
        self.particles = Particles()
        self.texts = []
        self.score = 0
        self.arrows_left = S.START_ARROWS
        self.hits = 0
        self.shots = 0
        self.bullseyes = 0
        self.streak = 0
        self.best_streak = 0
        self.t = 0.0
        self.trauma = 0.0
        self.freeze = 0.0
        self.next_target_in = 0.0
        self.end_delay = None
        self.new_best = False
        self.trigger = None  # which input ("key" or "mouse") is holding the bow drawn
        self.queued_shot = False  # a tap made while reloading, fired when ready
        self.cfg = S.difficulty(0, self.rng)
        self.target = Target(self.cfg, 0.0)

    def start_game(self):
        self.audio.stop_draw()
        self.audio.play("click")
        self.new_run()
        self.state = PLAYING

    def multiplier(self):
        return 1 + min(self.streak, 9) // 3

    def spawn_target(self):
        for a in self.arrows:
            if a.state == Arrow.IN_TARGET:
                self.particles.burst(self.rng, a.x, a.y, [S.WOOD, S.STRAW], 4, 40, life=0.4)
        self.arrows = [a for a in self.arrows if a.state != Arrow.IN_TARGET]
        self.particles.burst(self.rng, self.target.x, self.target.y, [S.STRAW, S.CREAM], 10, 50, life=0.4)
        self.cfg = S.difficulty(self.hits, self.rng)
        self.target = Target(self.cfg, self.t)

    def end_game(self):
        self.state = GAME_OVER
        self.end_delay = 0.0
        self.trigger = None
        self.audio.stop_draw()
        if self.score > self.best:
            self.best = self.score
            self.new_best = True
            self.audio.play("newbest")
        else:
            self.audio.play("gameover")
        # retry a best score that failed to save earlier; storage keeps the highest value
        if self.best > self.best_saved:
            stored = storage.save_best(self.best)
            if stored is not None:
                self.best_saved = stored
                self.best = max(self.best, stored)

    def pause(self):
        if self.state == PLAYING:
            self.state = PAUSED
            self.trigger = None
            self.queued_shot = False
            self.archer.drawing = False
            self.archer.power = 0.0
            self.audio.stop_draw()

    # ----------------------------------------------------------------- input
    def to_view(self, pos):
        return (pos[0] / S.SCALE, pos[1] / S.SCALE)

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.audio.start()  # browsers allow sound only after a user gesture
        if event.type == pygame.WINDOWFOCUSLOST:
            self.pause()
        elif event.type == pygame.KEYDOWN:
            self.on_key(event.key)
        elif event.type == pygame.KEYUP:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN) and self.state == PLAYING:
                self.release_trigger("key")
        elif event.type == pygame.MOUSEMOTION:
            self.pointer = self.to_view(event.pos)
            if self.state == PLAYING:
                self.archer.aim_at(self.pointer)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pointer = self.to_view(event.pos)
            self.on_click(self.pointer)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pointer = self.to_view(event.pos)
            if self.state == PLAYING:
                self.archer.aim_at(self.pointer)
                self.release_trigger("mouse")

    def on_key(self, key):
        if key == pygame.K_m:
            self.audio.toggle_mute()
        elif key == pygame.K_n:
            self.audio.toggle_music()
        elif self.state == TITLE:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.start_game()
        elif self.state == PLAYING:
            if key in (pygame.K_ESCAPE, pygame.K_p):
                self.pause()
            elif key == pygame.K_r:
                self.start_game()
            elif key in (pygame.K_SPACE, pygame.K_RETURN):
                self.press_trigger("key")
        elif self.state == PAUSED:
            if key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_SPACE, pygame.K_RETURN):
                self.audio.play("click")
                self.state = PLAYING
            elif key == pygame.K_r:
                self.start_game()
            elif key == pygame.K_q and not S.WEB:
                self.running = False
        elif self.state == GAME_OVER:
            if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_r):
                self.start_game()
            elif key == pygame.K_ESCAPE:
                self.state = TITLE
            elif key == pygame.K_q and not S.WEB:
                self.running = False

    def on_click(self, pos):
        if self.sound_icon.inflate(2, 6).collidepoint(pos):
            self.audio.toggle_mute()
            return
        if self.state == TITLE:
            # the whole title screen acts as the Play button, which is friendlier on touch screens
            self.start_game()
        elif self.state == PLAYING:
            if self.pause_icon.inflate(2, 6).collidepoint(pos):
                self.pause()
            else:
                self.archer.aim_at(pos)
                self.press_trigger("mouse")
        elif self.state == PAUSED:
            if self.restart_button.rect.collidepoint(pos):
                self.start_game()
            elif self.resume_button.rect.collidepoint(pos) or self.pause_icon.inflate(2, 6).collidepoint(pos):
                self.audio.play("click")
                self.state = PLAYING
        elif self.state == GAME_OVER:
            if self.again_button.rect.inflate(10, 6).collidepoint(pos) and self.end_screen_ready():
                self.start_game()

    def end_screen_ready(self):
        return self.end_delay is not None and self.end_delay <= -0.4  # ignore stray clicks

    def press_trigger(self, source):
        if self.trigger is None:
            self.trigger = source
            self.start_draw()  # start now so a quick tap still shoots

    def release_trigger(self, source):
        if self.trigger != source:
            return  # only the input that drew the bow can release it
        self.trigger = None
        if self.archer.drawing:
            self.fire()
        elif self.arrows_left > 0:
            self.queued_shot = True

    def start_draw(self):
        a = self.archer
        if self.trigger and not a.drawing and a.ready() and self.arrows_left > 0:
            a.drawing = True
            a.power = 0.0
            self.audio.start_draw()

    def fire(self):
        pos, vel = self.archer.release()
        self.arrows.append(Arrow(pos, vel))
        self.arrows_left -= 1
        self.shots += 1
        self.trauma = min(1.0, self.trauma + 0.12)
        self.audio.stop_draw()
        self.audio.play("release")

    # ---------------------------------------------------------------- update
    def update(self, dt):
        for c in self.clouds:
            c.update(dt, self.cfg["wind"])
        self.motes.update(dt, self.cfg["wind"] if self.state != TITLE else 6)
        if self.state == TITLE:
            self.target.update(dt, 0.0)
        if self.state == GAME_OVER:
            self.end_delay -= dt
        if self.state not in (PLAYING, GAME_OVER):
            return
        self.trauma = max(0.0, self.trauma - dt * 2.2)
        self.particles.update(dt)
        for t in self.texts:
            t.update(dt)
        self.texts = [t for t in self.texts if t.life > 0]
        if self.state != PLAYING:
            return
        if self.freeze > 0:  # hit-stop: hold the world still for a moment
            self.freeze -= dt
            return
        self.t += dt
        self.update_input(dt)
        self.archer.update(dt)
        self.target.update(dt, self.t)
        self.update_arrows(dt)

        if self.next_target_in > 0:
            self.next_target_in -= dt
            if self.next_target_in <= 0:
                self.spawn_target()

        flying = any(a.state == Arrow.FLYING for a in self.arrows)
        if self.arrows_left == 0 and not flying and self.next_target_in <= 0 and not self.archer.drawing:
            if self.end_delay is None:
                self.end_delay = 0.9
            self.end_delay -= dt
            if self.end_delay <= 0:
                self.end_game()

    def update_input(self, dt):
        keys = pygame.key.get_pressed()
        turn = 0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            turn += 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            turn -= 1
        if turn:
            self.archer.angle = max(S.MIN_ANGLE, min(S.MAX_ANGLE, self.archer.angle + turn * S.AIM_SPEED * dt))
        self.start_draw()  # a press made while reloading starts drawing once ready
        a = self.archer
        if self.queued_shot and a.ready() and not a.drawing:
            self.queued_shot = False
            if self.arrows_left > 0:
                a.drawing = True
                self.fire()

    def update_arrows(self, dt):
        wind = self.cfg["wind"]
        keep = []
        for a in self.arrows:
            if a.state == Arrow.FLYING:
                before, after = a.step(dt, wind)
                hit = self.target.crossing(before, after, self.t, dt)
                if hit:
                    self.on_hit(a, hit)
                elif after[1] >= S.GROUND_Y + 1 and -10 < after[0] < S.VIEW_W + 10:
                    t = (S.GROUND_Y + 1 - before[1]) / ((after[1] - before[1]) or 1)
                    x = before[0] + (after[0] - before[0]) * max(0.0, min(1.0, t))
                    a.stick(Arrow.IN_GROUND, (x, S.GROUND_Y + 2))
                    self.on_miss(x, S.GROUND_Y - 8, ground=True)
                elif after[0] > S.VIEW_W + 12 or after[0] < -40 or after[1] > S.VIEW_H + 20:
                    self.on_miss(S.VIEW_W - 30, max(40, min(S.GROUND_Y - 20, after[1])), ground=False)
                    continue
            elif a.state == Arrow.IN_TARGET:
                a.x = self.target.x + a.offset[0]
                a.y = self.target.y + a.offset[1]
            else:
                a.life += dt
                if a.life > 4:
                    continue
            keep.append(a)
        self.arrows = keep

    def on_hit(self, arrow, pos):
        tgt = self.target
        x, y, centre = pos
        pts = tgt.points_at(y, centre)
        pos = (x, y)
        arrow.stick(Arrow.IN_TARGET, pos)
        arrow.offset = (arrow.x - tgt.x, arrow.y - centre)  # keep it in the same spot on the face
        tgt.active = False
        tgt.flash = 0.06
        tgt.wobble = 1.0
        self.streak += 1
        self.best_streak = max(self.best_streak, self.streak)
        mult = self.multiplier()
        self.score += pts * mult
        self.hits += 1
        ring_col = next(c for f, p, c in S.RINGS if p == pts)
        bull = pts == 10
        self.particles.burst(self.rng, pos[0], pos[1], [ring_col, S.STRAW, S.CREAM], 34 if bull else 18,
                             160 if bull else 100, gravity=240, life=0.75, sizes=(1, 2, 2, 3))
        self.particles.ring(pos[0], pos[1], S.GOLD if bull else S.CREAM, 26 if bull else 14)
        if bull:
            self.particles.ring(pos[0], pos[1], S.CREAM, 40, 0.4)
        if bull:
            self.bullseyes += 1
            self.freeze = 0.12
            self.trauma = min(1.0, self.trauma + 0.6)
            self.texts.append(FloatingText("BULLSEYE!", pos[0], pos[1] - tgt.radius - 14, S.GOLD, 2, 1.1))
            self.audio.play("bullseye")
        else:
            self.freeze = 0.05
            self.trauma = min(1.0, self.trauma + 0.35)
            self.audio.play("hit")
        bonus = min(S.REFUND.get(pts, 0), S.MAX_ARROWS - self.arrows_left)
        if bonus > 0:
            self.arrows_left += bonus
            word = "ARROW" if bonus == 1 else "ARROWS"
            self.texts.append(FloatingText(f"+{bonus} {word}", S.ARCHER_X + 20, S.GROUND_Y - 44, S.GREEN, 1, 1.2))
        label = f"+{pts * mult}" if mult == 1 else f"+{pts}×{mult}"
        self.texts.append(FloatingText(label, pos[0], pos[1] - tgt.radius - 4, S.CREAM, 1))
        self.next_target_in = S.HIT_HOLD

    def on_miss(self, x, y, ground):
        self.streak = 0
        self.trauma = min(1.0, self.trauma + 0.1)
        if ground:
            self.particles.burst(self.rng, x, S.GROUND_Y, [S.DIRT, S.GRASS_LIGHT, S.DIRT_DARK], 10, 60, life=0.5, up=True)
        self.texts.append(FloatingText("MISS", x, y, S.MUTED, 1))
        self.audio.play("miss")

    # ---------------------------------------------------------------- render
    def render(self):
        w = self.world
        w.blit(self.background, (0, 0))
        for c in self.clouds:
            c.draw(w)
        self.motes.draw(w, self.cfg["wind"] if self.state != TITLE else 6)
        self.target.draw(w)
        for a in self.arrows:
            a.draw(w)
        playing = self.state in (PLAYING, PAUSED)
        if playing and self.archer.drawing:
            self.draw_preview(w)
        has_arrow = self.state == TITLE or (self.arrows_left > 0 and self.archer.ready())
        self.archer.draw(w, has_arrow)
        self.particles.draw(w)
        for t in self.texts:
            t.draw(w)

        v = self.view
        if self.trauma > 0:
            k = self.trauma * self.trauma * 5
            ox, oy = round(self.rng.uniform(-k, k)), round(self.rng.uniform(-k, k))
            v.blit(self.background, (0, 0))
            v.blit(w, (ox, oy))
        else:
            v.blit(w, (0, 0))

        if self.state == TITLE:
            self.draw_title(v)
        else:
            self.draw_hud(v)
            if self.state == PAUSED:
                self.draw_pause(v)
            elif self.state == GAME_OVER:
                self.draw_game_over(v)
        self.draw_icons(v)
        pygame.transform.scale(v, self.screen.get_size(), self.screen)

    def draw_preview(self, surf):
        a = self.archer
        (px, py), (vx, vy) = a.pivot, a.direction()
        sp = a.speed()
        x, y = px + vx * 6, py + vy * 6
        vx, vy = vx * sp, vy * sp
        step = 1 / 60
        n = self.cfg["preview"]
        for i in range(n * 4):
            vy += S.GRAVITY * step
            x += vx * step
            y += vy * step
            if y > S.GROUND_Y:
                break
            if i % 4 == 3:
                # dots shrink towards the end of the guide
                size = 3 if i < n * 2 else 2
                rx, ry = round(x) - 1, round(y) - 1
                surf.fill(S.INK, (rx + 1, ry + 1, size, size))
                surf.fill(S.GOLD, (rx, ry, size, size))
        # power meter beside the archer
        bar = pygame.Rect(S.ARCHER_X - 22, S.GROUND_Y - 40, 5, 34)
        pygame.draw.rect(surf, S.INK, bar.inflate(2, 2))
        fill = round(bar.height * a.power)
        full = a.power >= 1
        col = S.RED if full else S.GOLD
        if full and int(self.t * 12) % 2:
            col = S.CREAM
        surf.fill(col, (bar.x, bar.bottom - fill, bar.width, fill))

    def draw_icons(self, surf):
        # speaker
        r = self.sound_icon
        col = S.CREAM
        pygame.draw.rect(surf, S.INK, r.inflate(2, 2))
        pygame.draw.rect(surf, col, (r.x + 2, r.y + 4, 3, 4))
        pygame.draw.polygon(surf, col, [(r.x + 4, r.y + 4), (r.x + 7, r.y + 1), (r.x + 7, r.y + 10), (r.x + 4, r.y + 7)])
        if self.audio.muted:
            pygame.draw.line(surf, S.RED, (r.x + 1, r.y + 1), (r.right - 2, r.bottom - 2), 2)
        else:
            surf.fill(col, (r.x + 9, r.y + 3, 1, 6))
        if self.state in (PLAYING, PAUSED):
            r = self.pause_icon
            pygame.draw.rect(surf, S.INK, r.inflate(2, 2))
            if self.state == PAUSED:
                pygame.draw.polygon(surf, col, [(r.x + 3, r.y + 2), (r.x + 10, r.y + 6), (r.x + 3, r.y + 10)])
            else:
                surf.fill(col, (r.x + 3, r.y + 2, 2, 8))
                surf.fill(col, (r.x + 7, r.y + 2, 2, 8))

    def draw_hud(self, surf):
        font.draw(surf, f"SCORE {self.score}", (6, 5), S.CREAM, 2, shadow=S.INK)
        if self.multiplier() > 1:
            font.draw(surf, f"×{self.multiplier()} STREAK", (8, 22), S.GOLD, 1, shadow=S.INK)
        # quiver
        for i in range(self.arrows_left):
            x = 8 + i * 5
            surf.fill(S.INK, (x, 33, 3, 12))
            surf.fill(S.WOOD, (x + 1, 35, 1, 9))
            surf.fill(S.STEEL, (x, 33, 3, 2))
            surf.fill(S.RED, (x, 43, 3, 2))
        # wind
        wind = self.cfg["wind"]
        cx = S.VIEW_W // 2
        font.draw(surf, "WIND", (cx, 5), S.CREAM, 1, shadow=S.INK, anchor="midtop")
        strength = round(abs(wind) / 7)
        if strength == 0:
            font.draw(surf, "CALM", (cx, 15), S.MUTED, 1, shadow=S.INK, anchor="midtop")
        else:
            length = 6 + strength * 3
            sign = 1 if wind > 0 else -1
            y = 18
            x0, x1 = cx - sign * length // 2, cx + sign * length // 2
            pygame.draw.line(surf, S.INK, (x0, y + 1), (x1, y + 1), 3)
            pygame.draw.line(surf, S.CREAM, (x0, y), (x1, y), 1)
            pygame.draw.polygon(surf, S.CREAM, [(x1 + sign * 3, y), (x1 - sign, y - 3), (x1 - sign, y + 3)])
            font.draw(surf, str(strength), (cx + (length // 2 + 10), 15), S.GOLD, 1, shadow=S.INK, anchor="midtop")
        font.draw(surf, f"BEST {self.best}", (S.VIEW_W - 40, 7), S.MUTED, 1, shadow=S.INK, anchor="topright")
        font.draw(surf, f"TARGET {self.hits + 1}", (S.VIEW_W - 6, 22), S.CREAM, 1, shadow=S.INK, anchor="topright")

    def draw_title(self, surf):
        cx = S.VIEW_W // 2
        bob = round(math.sin(pygame.time.get_ticks() / 400) * 2)
        img = font.render("MRARROW", S.GOLD, 6)
        r = img.get_rect(midtop=(cx, 46 + bob))
        surf.blit(font.render("MRARROW", S.INK, 6), r.move(0, 3))
        surf.blit(img, r)
        font.draw(surf, "A LITTLE ARCHERY GAME", (cx, r.bottom + 10), S.CREAM, 1, shadow=S.INK, anchor="midtop")
        self.play_button.draw(surf, self.play_button.rect.collidepoint(self.pointer))
        surf.blit(self.band, (0, 181))
        font.draw(surf, "AIM WITH THE MOUSE OR FINGER. HOLD TO DRAW, LET GO TO SHOOT.",
                  (cx, 186), S.CREAM, 1, shadow=S.INK, anchor="midtop")
        font.draw(surf, "KEYS: UP/DOWN AIM - SPACE SHOOT - P PAUSE - M MUTE",
                  (cx, 198), S.MUTED, 1, shadow=S.INK, anchor="midtop")
        if self.best:
            font.draw(surf, f"BEST {self.best}", (cx, 140), S.GOLD, 1, shadow=S.INK, anchor="midtop")

    def draw_panel(self, surf, title, top):
        surf.blit(self.shade, (0, 0))
        img = font.render(title, S.GOLD, 3)
        r = img.get_rect(midtop=(S.VIEW_W // 2, top))
        surf.blit(font.render(title, S.INK, 3), r.move(0, 2))
        surf.blit(img, r)

    def draw_pause(self, surf):
        self.draw_panel(surf, "PAUSED", 78)
        self.resume_button.draw(surf, self.resume_button.rect.collidepoint(self.pointer))
        self.restart_button.draw(surf, self.restart_button.rect.collidepoint(self.pointer))
        hint = "P / ESC RESUME - R RESTART - M MUTE - N MUSIC"
        font.draw(surf, hint, (S.VIEW_W // 2, 178), S.MUTED, 1, shadow=S.INK, anchor="midtop")

    def draw_game_over(self, surf):
        self.draw_panel(surf, "OUT OF ARROWS", 40)
        cx = S.VIEW_W // 2
        font.draw(surf, "SCORE", (cx, 74), S.MUTED, 1, anchor="midtop")
        font.draw(surf, str(self.score), (cx, 85), S.CREAM, 4, shadow=S.INK, anchor="midtop")
        if self.new_best and int(-self.end_delay * 3) % 2 == 0:
            font.draw(surf, "NEW BEST!", (cx, 120), S.GOLD, 2, shadow=S.INK, anchor="midtop")
        elif not self.new_best:
            font.draw(surf, f"BEST {self.best}", (cx, 122), S.GOLD, 1, shadow=S.INK, anchor="midtop")
        acc = round(100 * self.hits / self.shots) if self.shots else 0
        stats = f"TARGETS {self.hits}   BULLSEYES {self.bullseyes}   ACCURACY {acc}%   BEST STREAK {self.best_streak}"
        font.draw(surf, stats, (cx, 146), S.CREAM, 1, shadow=S.INK, anchor="midtop")
        if self.end_screen_ready():
            self.again_button.draw(surf, self.again_button.rect.collidepoint(self.pointer))
            font.draw(surf, "SPACE OR R TO PLAY AGAIN", (cx, 212), S.MUTED, 1, shadow=S.INK, anchor="midtop")

    # ------------------------------------------------------------------ loop
    async def run(self):
        frame = 0
        while self.running:
            frame += 1
            if S.WEB and frame in (2, 30):
                # pygbag sizes the page's canvas before set_mode runs; ask it to re-fit
                # now so the game keeps its 16:9 shape (letterboxed) in any window
                import platform

                platform.window.window_resize()
            if S.WEB and frame % 600 == 0:
                print(f"MrArrow: {self.clock.get_fps():.0f} fps")  # shown in pygbag's debug console
            dt = self.clock.tick(S.FPS) / 1000.0
            for event in pygame.event.get():
                self.handle(event)
            self.update(min(dt, 1 / 30))
            self.render()
            pygame.display.flip()
            await asyncio.sleep(0)  # lets the browser breathe when running under pygbag


def create_window():
    pygame.init()
    flags = 0 if S.WEB else pygame.SCALED | pygame.RESIZABLE
    screen = pygame.display.set_mode((S.WINDOW_W, S.WINDOW_H), flags)
    pygame.display.set_caption(S.TITLE)
    icon = os.path.join(S.ASSETS, "icon.png")
    if os.path.exists(icon):
        pygame.display.set_icon(pygame.image.load(icon))
    return screen


async def main():
    screen = create_window()
    game = Game(screen)
    await game.run()
    if not S.WEB:
        pygame.quit()
