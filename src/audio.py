"""Procedural 8-bit retro SFX using stdlib math/array + pygame.mixer (no asset files)."""

from array import array
import math
import pygame


def _make_tone(
    freq_start: float,
    freq_end: float,
    duration: float,
    volume: float = 0.25,
    wave: str = "square",
    sample_rate: int = 22050,
) -> pygame.mixer.Sound:
    n_samples = max(1, int(sample_rate * duration))
    buf = array("h")
    phase = 0.0
    for i in range(n_samples):
        t = i / n_samples
        freq = freq_start + (freq_end - freq_start) * t
        phase += (2.0 * math.pi * freq) / sample_rate
        env = 1.0 - t

        if wave == "square":
            val = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "saw":
            val = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        else:
            val = math.sin(phase)

        sample = int(max(-32767, min(32767, val * env * volume * 32767)))
        buf.append(sample)

    return pygame.mixer.Sound(buffer=buf)


class SoundBank:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = False
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.drone_sound: pygame.mixer.Sound | None = None
        self.drone_channel: pygame.mixer.Channel | None = None
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.sounds = {
                "dock": _make_tone(320, 520, 0.11, 0.22, "square"),
                "undock": _make_tone(420, 220, 0.10, 0.18, "square"),
                "breach": _make_tone(140, 260, 0.22, 0.20, "saw"),
                "shoot": _make_tone(780, 260, 0.08, 0.18, "square"),
                "enemy_shoot": _make_tone(460, 190, 0.09, 0.14, "saw"),
                "hit": _make_tone(200, 90, 0.09, 0.22, "saw"),
                "capture": _make_tone(440, 880, 0.28, 0.25, "square"),
            }
            self.drone_sound = _make_tone(55, 58, 1.2, 0.04, "sine")
            self.enabled = True
        except pygame.error:
            self.enabled = False

    def start_drone(self) -> None:
        if not self.enabled or self.muted or self.drone_sound is None:
            return
        if self.drone_channel is None or not self.drone_channel.get_busy():
            self.drone_channel = self.drone_sound.play(loops=-1)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.muted and self.drone_channel is not None:
            self.drone_channel.stop()
        elif not self.muted:
            self.start_drone()
        return self.muted

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()
