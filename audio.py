import array
import math


SAMPLE_RATE = 22050


def synthesize_tone(frequency, duration, volume=0.15):
    sample_count = int(SAMPLE_RATE * duration)
    samples = array.array("h")
    for index in range(sample_count):
        envelope = min(1.0, index / 120, (sample_count - index) / 400)
        value = math.sin(2 * math.pi * frequency * index / SAMPLE_RATE)
        samples.append(int(32767 * volume * max(0.0, envelope) * value))
    return samples.tobytes()


class ProceduralAudio:
    def __init__(self):
        self.enabled = False
        self.error = None
        self.sounds = {}
        try:
            import pygame
        except ImportError as exc:
            self.error = str(exc)
            return
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1)
            self.sounds = {
                "hit": pygame.mixer.Sound(buffer=synthesize_tone(520, 0.06, 0.12)),
                "quest": pygame.mixer.Sound(buffer=synthesize_tone(880, 0.16, 0.16)),
                "buy": pygame.mixer.Sound(buffer=synthesize_tone(660, 0.1, 0.14)),
                "pet": pygame.mixer.Sound(buffer=synthesize_tone(740, 0.12, 0.13)),
            }
            self.enabled = True
        except pygame.error as exc:
            self.error = str(exc)

    def play(self, sound_name):
        if self.enabled and sound_name in self.sounds:
            self.sounds[sound_name].play()

    def toggle(self):
        self.enabled = not self.enabled and bool(self.sounds)
        return self.enabled
