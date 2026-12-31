"""The sound when a move hits"""
import array
import pathlib
import wave

from kivy.core.audio import SoundLoader

import speaker

SOUNDS = pathlib.Path(__file__).resolve().parent / 'sounds'
EARLY = .02     # A sound needs a moment until you hear it
VOLUME = .7


def sound_of(hit):
    """The file, and how loud it is"""
    name = 'blade' if hit['with'] == 'sword' else 'punch'
    return SOUNDS / f'{name}.wav', VOLUME * (.4 + .6 * min(hit['power'], 1))


class Hearing:
    """Without a loudspeaker, or if a file is gone, there is no sound"""

    def __init__(self):
        self.loaded = {}

    def load(self, hit):
        """The first time needs a moment, so do it before the move starts"""
        file, _ = sound_of(hit)
        if file not in self.loaded:
            speaker.prepare()
            try:
                self.loaded[file] = SoundLoader.load(str(file))
            except Exception:
                self.loaded[file] = None
        return self.loaded[file]

    def play(self, hit):
        sound = self.load(hit)
        if sound:
            sound.stop()        # The last one can still be there
            sound.volume = sound_of(hit)[1]
            sound.play()


def write_track(target, seconds, hits):
    """A sound file as long as the film. hits: a list of (time, hit)"""
    sounds, rate = {}, 44100
    for _, hit in hits:
        with wave.open(str(sound_of(hit)[0])) as source:
            rate = source.getframerate()    # They all have the same one
            sounds[sound_of(hit)[0]] = array.array(
                'h', source.readframes(source.getnframes()))
    track = [0.] * (2 * round(seconds * rate))      # Left and right
    for time, hit in hits:
        file, volume = sound_of(hit)
        start = 2 * round(time * rate)
        for i, value in enumerate(sounds[file][:len(track) - start]):
            track[start + i] += value * volume
    data = array.array('h', (
        round(min(max(value, -32768), 32767)) for value in track))
    with wave.open(str(target), 'wb') as result:
        result.setnchannels(2)
        result.setsampwidth(2)
        result.setframerate(rate)
        result.writeframes(data.tobytes())
