"""Audio manager: all sounds are synthesized with numpy so no audio files
are required.  Exposes play(name) with rate limiting and volume settings."""
import threading
import time

import numpy as np
import pygame

import settings as S


def _tone(freq, dur, vol=0.5, shape="sine", decay=4.0):
    t = np.linspace(0.0, dur, int(44100 * dur), endpoint=False)
    if shape == "sine":
        wave = np.sin(2 * np.pi * freq * t)
    elif shape == "saw":
        wave = 2.0 * ((freq * t) % 1.0) - 1.0
    elif shape == "square":
        wave = np.sign(np.sin(2 * np.pi * freq * t))
    else:
        wave = np.random.uniform(-1, 1, t.size)
    env = np.exp(-t * decay)
    sig = wave * env * vol
    return (sig * 32767).astype(np.int16)


def _noise(dur, vol=0.5, decay=8.0, lowpass=0.2):
    n = int(44100 * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = np.random.uniform(-1, 1, n)
    if lowpass:
        k = min(n, max(1, int(0.02 / lowpass) + 1))
        # Keep the filtered signal at exactly n samples so it stays aligned
        # with the time/envelope array below. The previous cumulative-sum
        # slices differed by one element and raised a NumPy broadcasting error.
        kernel = np.ones(k, dtype=np.float64) / k
        sig = np.convolve(sig, kernel, mode="same")
    sig *= np.exp(-t * decay) * vol
    return (sig * 32767).astype(np.int16)


def _mix(*parts):
    """Mix sound layers of different lengths without shape mismatches."""
    if not parts:
        return np.zeros(0, dtype=np.int16)

    # Use the longest layer as the output duration. Shorter layers are
    # implicitly zero-padded, and float accumulation avoids int16 overflow.
    output_length = max(np.asarray(part).size for part in parts)
    mixed = np.zeros(output_length, dtype=np.float32)

    for part in parts:
        samples = np.asarray(part, dtype=np.float32).reshape(-1)
        length = min(samples.size, output_length)
        mixed[:length] += samples[:length] / 32767.0

    mixed = np.clip(mixed * 0.9, -1.0, 1.0)
    return (mixed * 32767).astype(np.int16)


class _Builder:
    """Lazily builds numpy buffers on first use (thread-safe enough for
    game startup)."""

    def __init__(self):
        self.cache = {}

    def build(self, name):
        if name not in self.cache:
            self.cache[name] = self._build(name)
        return self.cache[name]

    def _build(self, name):
        d = 0.15
        if name == "light_hit":
            d = _mix(_noise(0.12, 0.9, 18, 0.5), _tone(180, 0.08, 0.6, "sine", 30))
        elif name == "heavy_hit":
            d = _mix(_noise(0.2, 1.0, 12, 0.35), _tone(90, 0.18, 0.9, "sine", 14))
        elif name == "block":
            d = _mix(_tone(220, 0.1, 0.5, "square", 22), _noise(0.08, 0.4, 30))
        elif name == "swing":
            d = _noise(0.12, 0.25, 16, 0.6)
        elif name == "slash_cast":
            d = _mix(_tone(900, 0.25, 0.35, "saw", 6), _noise(0.25, 0.4, 8, 0.7))
        elif name == "explosion":
            d = _mix(_noise(0.5, 1.0, 4, 0.2), _tone(60, 0.4, 0.9, "sine", 8))
        elif name == "teleport":
            d = _mix(_tone(1200, 0.18, 0.3, "sine", 10), _tone(300, 0.2, 0.3, "saw", 6))
        elif name == "awakening":
            d = _mix(_tone(80, 0.6, 0.8, "sine", 3), _tone(160, 0.6, 0.5, "square", 3),
                     _noise(0.5, 0.3, 3, 0.3))
        elif name == "hurt":
            d = _mix(_tone(200, 0.15, 0.5, "saw", 12), _noise(0.1, 0.4, 20))
        elif name == "counter":
            d = _mix(_tone(880, 0.12, 0.5, "sine", 12), _tone(1320, 0.12, 0.3, "sine", 10))
        elif name == "ko":
            d = _mix(_noise(0.4, 0.9, 5, 0.3), _tone(50, 0.5, 0.9, "sine", 6))
        elif name == "ui":
            d = _tone(660, 0.05, 0.3, "sine", 40)
        elif name == "ui_move":
            d = _tone(440, 0.05, 0.25, "sine", 40)
        elif name == "ui_back":
            d = _tone(330, 0.07, 0.3, "sine", 30)
        elif name == "charge":
            d = _mix(_tone(400, 0.3, 0.4, "saw", 2), _tone(600, 0.3, 0.25, "sine", 2))
        elif name == "jump":
            d = _tone(300, 0.08, 0.2, "sine", 18)
        elif name == "land":
            d = _mix(_noise(0.08, 0.4, 25, 0.4), _tone(80, 0.06, 0.3, "sine", 40))
        elif name == "levelup":
            d = _mix(_tone(523, 0.12, 0.4, "sine", 6), _tone(784, 0.2, 0.4, "sine", 4))
        else:
            d = _noise(0.1, 0.3, 20)
        # pygame.init() may initialize the mixer in stereo before AudioManager
        # requests mono. Match the buffer shape to the mixer that is actually active.
        mixer_settings = pygame.mixer.get_init()
        if mixer_settings:
            channels = mixer_settings[2]
            if channels > 1:
                d = np.repeat(d[:, np.newaxis], channels, axis=1)
        return pygame.sndarray.make_sound(d)

    _BUILDS = None


class AudioManager:
    def __init__(self):
        pygame.mixer.init(44100, -16, 1, 128)
        self._builder = _Builder()
        self._channels = {}
        self._last_play = {}
        self.muted = False

    def load_music(self, name, path):
        """Load an optional music file; no-ops if the file does not exist."""
        import os
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                self._music = (name, path)
            except Exception:
                self._music = None
        else:
            self._music = None

    def play(self, name, min_interval=0.05):
        if self.muted:
            return
        now = time.time()
        last = self._last_play.get(name, -1.0)
        if now - last < min_interval:
            return
        self._last_play[name] = now
        snd = self._builder.build(name)
        snd.play()

    def set_volumes(self, master, music, sfx):
        try:
            pygame.mixer.set_num_channels(16)
        except Exception:
            pass
        m = max(0, min(100, master)) / 100.0
        s = max(0, min(100, sfx)) / 100.0 * m
        for snd in self._builder.cache.values():
            snd.set_volume(s)
        pygame.mixer.music.set_volume(max(0, min(100, music)) / 100.0 * m)
