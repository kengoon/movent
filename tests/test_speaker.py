"""A computer whose sound never answers must not stop Movent"""
import os
import socket
import subprocess
import sys
import time

import pytest

import speaker


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(speaker, 'asked', None)
    monkeypatch.setitem(os.environ, 'SDL_AUDIODRIVER', '')
    monkeypatch.delitem(os.environ, 'SDL_AUDIODRIVER')


def begin(code):
    return subprocess.Popen([sys.executable, '-c', code]), time.monotonic()


def test_it_answers():
    speaker.asked = begin('')
    assert speaker.wait()
    assert 'SDL_AUDIODRIVER' not in os.environ


def test_it_never_answers(monkeypatch):
    monkeypatch.setattr(speaker, 'SECONDS', .3)
    speaker.asked = program, began = begin('import time; time.sleep(60)')
    assert not speaker.wait()
    assert time.monotonic() - began < 5
    assert program.poll() is not None       # It isn't left behind
    assert os.environ['SDL_AUDIODRIVER'] == 'dummy'
    assert not speaker.wait()               # And it is not asked again


@pytest.mark.skipif(not sys.platform.startswith('linux'), reason='Only Linux')
@pytest.mark.parametrize('silent', [False, True])
def test_a_real_sound_server(monkeypatch, tmp_path, silent):
    """One that takes the call, but never says a word. And none at all."""
    path = str(tmp_path / 'pulse')
    monkeypatch.setenv('PULSE_SERVER', f'unix:{path}')
    with socket.socket(socket.AF_UNIX) as server:
        if silent:
            server.bind(path)
            server.listen()
        speaker.ask()
        assert speaker.asked
        assert speaker.wait() is not silent
