"""Beeps and the siren, synthesised live. Without an audio device the app just stays silent."""
import sys

import numpy as np

RATE = 44100


class Sound:
    def __init__(self):
        self.volume = .45  # 0..1
        self.siren = False
        self._beeps = []  # [frequency, duration, samples already played]
        self._n = 0
        self._phase = 0.0
        self._stream = None

    def start(self):
        if self._stream:
            return
        try:
            import sounddevice
            self._stream = sounddevice.OutputStream(samplerate=RATE, channels=1, callback=self._fill)
            self._stream.start()
        except Exception as e:
            self._stream = None
            print("No sound:", e, file=sys.stderr)

    def close(self):
        if self._stream:
            self._stream.close()
            self._stream = None

    def beep(self, frequency=660, duration=.18):
        if self._stream:
            self._beeps.append([frequency, duration, 0])

    def _fill(self, out, frames, _time, _status):
        out[:, 0] = self.render(frames)

    def render(self, frames):
        vol = self.volume * .35
        mix = np.zeros(frames)
        for b in list(self._beeps):
            t = (b[2] + np.arange(frames)) / RATE
            # Exponential fade from full volume to almost nothing
            mix += np.where(t < b[1], vol * np.exp(-7 * t / b[1]) * np.sin(2 * np.pi * b[0] * t), 0)
            b[2] += frames
            if b[2] >= b[1] * RATE:
                self._beeps.remove(b)
        if self.siren:
            t = (self._n + np.arange(frames)) / RATE
            phase = self._phase + np.cumsum(720 + 230 * np.sin(2 * np.pi * .8 * t)) / RATE
            mix += vol * .6 * (2 * (phase % 1) - 1)  # sawtooth
            self._phase = phase[-1] % 1
            self._n += frames
        else:
            self._n, self._phase = 0, 0.0
        return np.clip(mix, -1, 1)
