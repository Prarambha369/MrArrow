"""Synthesise MrArrow's sound effects and music into assets/sfx/*.ogg.

Everything is generated from scratch here (no samples), so the sounds are
self-made and released as CC0 along with the rest of the game.

    python tools/make_sounds.py        # needs ffmpeg on PATH for the OGG step
"""

import math
import os
import random
import struct
import subprocess
import tempfile
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sfx")
rng = random.Random(1234)


def silence(seconds):
    return [0.0] * int(RATE * seconds)


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def place(track, sound, at):
    start = int(at * RATE)
    if len(track) < start + len(sound):
        track.extend([0.0] * (start + len(sound) - len(track)))
    for i, v in enumerate(sound):
        track[start + i] += v
    return track


def env(n, attack, decay_pow=2.0):
    a = max(1, int(attack * RATE))
    return [min(1.0, i / a) * (1 - i / n) ** decay_pow for i in range(n)]


def lowpass(samples, cutoff):
    rc = 1 / (2 * math.pi * cutoff)
    alpha = (1 / RATE) / (rc + 1 / RATE)
    out, y = [], 0.0
    for x in samples:
        y += alpha * (x - y)
        out.append(y)
    return out


def noise(seconds):
    return [rng.uniform(-1, 1) for _ in range(int(RATE * seconds))]


def sine_sweep(f0, f1, seconds, vol=1.0, decay=2.0, shape="sine"):
    n = int(RATE * seconds)
    e = env(n, 0.003, decay)
    out, ph = [], 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        ph += 2 * math.pi * f / RATE
        if shape == "sine":
            v = math.sin(ph)
        elif shape == "tri":
            v = 2 / math.pi * math.asin(math.sin(ph))
        else:
            v = 1.0 if math.sin(ph) >= 0 else -1.0
        out.append(v * e[i] * vol)
    return out


def pluck(freq, seconds, vol=1.0, damp=0.996, bright=0.5):
    """Karplus-Strong plucked string."""
    period = max(2, int(RATE / freq))
    buf = lowpass([rng.uniform(-1, 1) for _ in range(period)], 2000 + 6000 * bright)
    out = []
    n = int(RATE * seconds)
    for i in range(n):
        j = i % period
        v = buf[j]
        nxt = buf[(j + 1) % period]
        buf[j] = damp * 0.5 * (v + nxt)
        out.append(v * vol)
    fade = int(0.02 * RATE)
    for i in range(min(fade, n)):
        out[n - 1 - i] *= i / fade
    return out


def scale(samples, vol):
    return [v * vol for v in samples]


def write_ogg(name, samples, peak=0.9):
    m = max(1e-9, max(abs(v) for v in samples))
    samples = [v / m * peak for v in samples]
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, name + ".wav")
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in samples))
        out = os.path.join(OUT, name + ".ogg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "4",
                        "-ar", "44100", "-ac", "2", out], check=True)
    print("wrote", os.path.relpath(out))


# --------------------------------------------------------------------------- effects
def make_draw():
    # wood creaking under tension: rising filtered noise plus a faint tone
    n = int(RATE * 0.85)
    base = lowpass(noise(0.85), 900)
    out = []
    ph = 0.0
    for i in range(n):
        t = i / n
        ph += 2 * math.pi * (70 + 60 * t) / RATE
        crackle = 1.0 if rng.random() < 0.02 + 0.05 * t else 0.3
        out.append((base[i] * crackle * 0.8 + math.sin(ph) * 0.15) * min(1, t * 6) * (0.4 + 0.6 * t))
    return out


def make_release():
    twang = pluck(98, 0.45, 1.0, damp=0.993, bright=0.9)
    whoosh = lowpass(noise(0.25), 1800)
    whoosh = [v * (1 - i / len(whoosh)) ** 2 * 0.5 for i, v in enumerate(whoosh)]
    return mix(twang, whoosh)


def make_thunk():
    body = sine_sweep(140, 55, 0.22, 1.0, decay=3)
    knock = lowpass(noise(0.06), 2500)
    knock = [v * (1 - i / len(knock)) ** 3 * 0.9 for i, v in enumerate(knock)]
    return mix(body, knock)


def make_hit():
    return mix(make_thunk(), scale(sine_sweep(660, 660, 0.18, 1.0, decay=4), 0.18))


def make_bullseye():
    t = make_thunk()
    bell = mix(sine_sweep(1318, 1318, 0.9, 0.5, decay=3), sine_sweep(1976, 1976, 0.7, 0.25, decay=3),
               sine_sweep(2637, 2637, 0.4, 0.12, decay=3))
    return place(t, bell, 0.03)


def make_miss():
    thud = lowpass(noise(0.18), 500)
    thud = [v * (1 - i / len(thud)) ** 2 for i, v in enumerate(thud)]
    return mix(thud, scale(sine_sweep(90, 40, 0.15, 1.0, decay=3), 0.6))


def make_click():
    return sine_sweep(880, 1100, 0.05, 1.0, decay=2, shape="square")


def melody(notes, step, vol=1.0, length=0.5):
    track = []
    for i, f in enumerate(notes):
        place(track, pluck(f, length, vol, damp=0.997), i * step)
    return track


def make_gameover():
    return melody([392, 330, 262, 196], 0.18, length=0.7)


def make_newbest():
    return mix(melody([392, 494, 587, 784, 988], 0.09, length=0.6),
               place(silence(0.0), sine_sweep(1568, 1568, 0.6, 0.3, decay=3), 0.36))


# --------------------------------------------------------------------------- music
def make_music():
    bpm = 96
    beat = 60 / bpm
    # G major pentatonic tune, 8 bars of 4 beats
    D3, E3, G3, A3, D4, E4, G4, A4, B4, D5 = 147, 165, 196, 220, 294, 330, 392, 440, 494, 587
    tune = [G4, None, B4, A4, G4, None, E4, D4,
            E4, G4, A4, None, B4, A4, G4, None,
            D5, None, B4, A4, G4, None, A4, B4,
            A4, G4, E4, None, D4, E4, G4, None,
            G4, None, B4, A4, G4, None, E4, D4,
            E4, G4, A4, None, B4, D5, B4, None,
            A4, None, G4, E4, D4, None, E4, G4,
            A4, None, G4, None, G4, None, None, None]
    bass = [G3, G3, E3, E3, A3, A3, D3, D3]  # one root per bar
    total = 8 * 4 * beat
    track = silence(total)
    for i, f in enumerate(tune):
        if f:
            place(track, pluck(f, beat * 1.6, 0.5, damp=0.996, bright=0.6), i * beat / 2)
    for bar, f in enumerate(bass):
        for b in range(4):
            if b in (0, 2):
                place(track, scale(sine_sweep(f / 2, f / 2, beat * 1.8, 1.0, decay=1.5, shape="tri"), 0.45),
                      (bar * 4 + b) * beat)
    # soft shaker on the off-beats
    for k in range(8 * 4):
        hat = lowpass(noise(0.05), 6000)
        hat = [v * (1 - i / len(hat)) ** 4 * 0.08 for i, v in enumerate(hat)]
        place(track, hat, k * beat + beat / 2)
    # wrap the tail of the last notes back onto the start so the loop is seamless
    n = int(total * RATE)
    tail = track[n:]
    track = track[:n]
    for i, v in enumerate(tail[:n]):
        track[i] += v
    return track


if __name__ == "__main__":
    write_ogg("draw", make_draw(), 0.6)
    write_ogg("release", make_release())
    write_ogg("hit", make_hit())
    write_ogg("bullseye", make_bullseye())
    write_ogg("miss", make_miss(), 0.7)
    write_ogg("click", make_click(), 0.4)
    write_ogg("gameover", make_gameover())
    write_ogg("newbest", make_newbest())
    write_ogg("music", make_music(), 0.8)
