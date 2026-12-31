"""A computer whose sound never answers must not stop Movent"""
import socket
import subprocess
import sys
import time

import pytest

import speaker

HANGS = 'import time; time.sleep(60)'


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    """Whatever the tests change, it is as before after them"""
    monkeypatch.setattr(speaker, 'asked', None)
    monkeypatch.setattr(speaker, 'SECONDS', 1)
    monkeypatch.setattr(speaker, 'SECONDS_ALSA', 1)
    for name in speaker.ALSA:
        monkeypatch.setenv(name, '')
        monkeypatch.delenv(name)


def begin(code, **more):
    return subprocess.Popen([sys.executable, '-c', code])


def test_it_answers():
    speaker.asked = begin(''), time.monotonic() + 30
    assert speaker.wait() == ''


@pytest.mark.parametrize('alsa, way', [
    ('', 'alsa'), ('raise SystemExit(1)', 'dummy'), (HANGS, 'dummy')])
def test_it_never_answers(monkeypatch, alsa, way):
    if alsa != HANGS:       # A slow computer may need a moment
        monkeypatch.setattr(speaker, 'SECONDS_ALSA', 30)
    monkeypatch.setattr(speaker, 'attempt', lambda **more: begin(alsa))
    speaker.asked = program, _ = begin(HANGS), time.monotonic()
    assert speaker.wait() == way
    assert program.poll() is not None       # It isn't left behind
    assert speaker.wait() == way            # And it is not asked again


def test_your_own_way(monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    speaker.ask()
    assert not speaker.asked and speaker.wait() == 'dummy'


@pytest.mark.skipif(not sys.platform.startswith('linux'), reason='Only Linux')
@pytest.mark.parametrize('silent', [False, True])
def test_a_real_sound_server(monkeypatch, tmp_path, silent):
    """One that takes the call, but never says a word. And none at all."""
    path = str(tmp_path / 'pulse')
    monkeypatch.setenv('PULSE_SERVER', f'unix:{path}')
    if not silent:
        monkeypatch.setattr(speaker, 'SECONDS', 30)
    with socket.socket(socket.AF_UNIX) as server:
        if silent:
            server.bind(path)
            server.listen()
        speaker.ask()
        assert speaker.asked
        assert (speaker.wait() != '') is silent
