"""What the editor remembers, and the fighter of the splash screen"""
import math

import pytest

import settings
import splash
from widgets import theme


@pytest.fixture(autouse=True)
def file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    return settings.FILE


def test_one_setting_keeps_the_others(file):
    assert settings.read() == {}
    settings.write(game='/a/game')
    settings.write(colors='light')
    assert settings.read() == {'game': '/a/game', 'colors': 'light'}


@pytest.mark.parametrize('text', ['', '{"game"', '[1]'])
def test_a_broken_file_is_like_no_file(file, text):
    file.write_text(text)
    assert settings.read() == {}
    settings.write(colors='dark')
    assert settings.read() == {'colors': 'dark'}


def test_she_kicks_and_her_bones_keep_their_length():
    last = None
    for i in range(181):
        lines = splash.lines(i / 100)
        toes = lines['back_leg'][-1]
        if last:
            assert math.dist(toes, last) < 30   # She doesn't jump
        last = toes
        for name, points in lines.items():
            bones = list(zip(points, points[1:]))
            if name == 'front_leg':     # This foot turns to us
                bones.pop()
            for a, b in bones:
                assert 15 < math.dist(a, b) < 75
        # She stands on one foot, and it stays on its place
        assert lines['front_leg'][2] == pytest.approx((-8, 6))
    # In the air, the leg that kicks goes from her left over the top to the
    # right, and it is straight
    for time, way in (.72, -1), (.803, 0), (splash.HIT, 1):
        hip, knee, heel, _ = splash.lines(time)['back_leg']
        assert math.dist(hip, heel) > .97 * (
            math.dist(hip, knee) + math.dist(knee, heel))
        assert heel[0] - hip[0] == pytest.approx(way * 75, abs=20)
    # When it hits, she leans to the other side, and looks where she kicks
    lines = splash.lines(splash.HIT)
    hip, neck, head = lines['body']
    assert hip[0] - neck[0] > 30 and lines['back_leg'][2][1] > head[1]
    assert splash.facing(splash.HIT) == 1 and splash.facing(.68) == -1


@pytest.mark.parametrize('mode', ['dark', 'light'])
def test_every_moment_of_the_splash_can_be_drawn(mode):
    theme.use(mode)
    try:
        kick = splash.KickSplash(size=(1120, 640))
        kick.clock.cancel()
        for i in range(0, 181, 3):
            kick.time = i / 100
            kick._draw()
            assert len(kick.canvas.before.children) > 40
    finally:
        theme.use('dark')


def test_the_sounds_of_the_kick():
    """rise.wav ends when the foot hits, and hit.wav is loud at once"""
    import array
    import wave
    loud = {}
    for start, file in splash.KickSplash.sounds.items():
        with wave.open(str(file)) as sound:
            data = array.array('h', sound.readframes(sound.getnframes()))
            seconds = sound.getnframes() / sound.getframerate()
        loud[file.name] = max(map(abs, data[:4000])), max(map(abs, data))
        if file.name == 'rise.wav':
            assert abs(start + seconds - splash.HIT) < .01
        else:
            assert start == splash.HIT
    assert loud['rise.wav'][1] < loud['hit.wav'][1] < 32767
    assert loud['hit.wav'][0] > .8 * loud['hit.wav'][1]
