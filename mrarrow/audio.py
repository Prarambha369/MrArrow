"""Sound effects and music.

Nothing plays until `start()` is called on the first click or key press, which is
what browsers require before a page may play sound.
"""

import os

import pygame

from .settings import ASSETS

SFX = ("draw", "release", "hit", "bullseye", "miss", "click", "gameover", "newbest")
VOLUMES = {"draw": 0.45, "release": 0.7, "hit": 0.8, "bullseye": 0.8, "miss": 0.6,
           "click": 0.5, "gameover": 0.7, "newbest": 0.7}
MUSIC_VOLUME = 0.35
MAX_START_TRIES = 3


class Audio:
    def __init__(self):
        self.ready = False
        self.muted = False
        self.music_on = True
        self.sounds = {}
        self.music = None
        self.music_channel = None
        self.draw_channel = None
        self.tries = 0

    def start(self):
        """Load sounds and start the music. Safe to call on every input."""
        if self.ready or self.tries >= MAX_START_TRIES:
            return
        self.tries += 1
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)  # channel 0: music, channel 1: bow draw
            sounds = {}
            for name in SFX:
                snd = pygame.mixer.Sound(os.path.join(ASSETS, "sfx", f"{name}.ogg"))
                snd.set_volume(VOLUMES[name])
                sounds[name] = snd
            self.music = pygame.mixer.Sound(os.path.join(ASSETS, "sfx", "music.ogg"))
            self.music_channel = pygame.mixer.Channel(0)
            self.music_channel.set_volume(MUSIC_VOLUME)
            self.draw_channel = pygame.mixer.Channel(1)
            self.sounds = sounds
            self.ready = True
            self._update_music()
        except (pygame.error, FileNotFoundError) as exc:
            print("MrArrow: audio unavailable:", exc)
            self.sounds = {}
            self.music = self.music_channel = self.draw_channel = None

    def play(self, name):
        snd = self.sounds.get(name)
        if snd is None or self.muted:
            return None
        return snd.play()

    def start_draw(self):
        snd = self.sounds.get("draw")
        if snd is not None and not self.muted and self.draw_channel is not None:
            self.draw_channel.play(snd)

    def stop_draw(self):
        if self.draw_channel is not None and self.draw_channel.get_busy():
            self.draw_channel.fadeout(60)

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted and pygame.mixer.get_init():
            pygame.mixer.stop()
        self._update_music()

    def toggle_music(self):
        self.music_on = not self.music_on
        self._update_music()

    def _update_music(self):
        if self.music is None or self.music_channel is None:
            return
        if self.muted or not self.music_on:
            self.music_channel.stop()
        elif not self.music_channel.get_busy():
            self.music_channel.play(self.music, loops=-1, fade_ms=800)
