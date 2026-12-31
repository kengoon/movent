"""Movent must not hang when it opens the loudspeaker. See speaker.py"""
import os
import pathlib
import subprocess
import sys

import pytest

import speaker
from loudspeaker import here, loudspeaker

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROGRAM = '''
import sys
sys.path.insert(0, sys.argv[1])
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
import speaker
if sys.argv[2] == 'prepared':
    assert speaker.prepare()
sound = SoundLoader.load(sys.argv[1] + '/sounds/punch.wav')
sound.play()
print('It is', sound.state, flush=True)
'''


@pytest.mark.skipif(not here, reason='It needs Linux and PulseAudio')
@pytest.mark.parametrize('how', ['prepared', 'not prepared'])
def test_a_loudspeaker(how):
    """Without speaker.py, it hangs. If that ever works, Kivy or SDL have
    changed, and speaker.py can go."""
    with loudspeaker() as more:
        program = subprocess.Popen(
            [sys.executable, '-c', PROGRAM, str(ROOT), how],
            env={**os.environ, **more, 'KIVY_NO_ARGS': '1'}, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            said, _ = program.communicate(
                timeout=40 if how == 'prepared' else 12)
        except subprocess.TimeoutExpired:
            program.kill()
            said, _ = program.communicate()
            hangs = True
        else:
            hangs = False
    assert hangs is (how == 'not prepared'), said
    assert ('It is play' in said) is not hangs, said


def test_other_computers(monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'win32')
    assert speaker.prepare() is False


def test_no_sdl(monkeypatch):
    """Then Movent starts anyway"""
    def nothing():
        raise StopIteration
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setattr(speaker, 'library', nothing)
    assert speaker.prepare() is False
