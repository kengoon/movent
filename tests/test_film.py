"""The sound of a hit, and a move as a GIF or a video"""
import os
import pathlib
import shutil
import subprocess
import wave

import pytest
from PIL import Image
from kivy.uix.boxlayout import BoxLayout

import character
import editor
import film
import hearing
import settings
from playing import Playing
from world import GAME, RIGBY

FPS = 60
draws = pytest.mark.skipif(os.environ.get('KIVY_GL_BACKEND') == 'mock',
                           reason='it only pretends to draw')
has_ffmpeg = pytest.mark.skipif(not shutil.which('ffmpeg'),
                                reason='needs ffmpeg')


def start(path, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        path, tmp_path.resolve() / 'game')) is None
    app.editor.ids.stage.size = 1000, 700
    return app.editor


@pytest.fixture
def window(tmp_path, monkeypatch):
    window = start(GAME, tmp_path, monkeypatch)
    window.open('kick')
    yield window
    window.close()


@pytest.fixture
def heard(monkeypatch):
    """What you would hear"""
    found = []
    monkeypatch.setattr(hearing.Hearing, 'play',
                        lambda self, hit: found.append(hit['with']))
    return found


def hits(playing, seconds, **more):
    """The seconds when it hits"""
    found = []
    for i in range(round(seconds * FPS)):
        playing.step(1 / FPS, **more)
        if playing.hits:
            found.append((i + 1) / FPS)
    return found


# The sound

def test_it_hits_once_in_every_round(window):
    document = window.document
    start, whole = document.hit['from'], document.length + .5
    found = hits(Playing(document), 2 * whole)
    assert len(found) == 2
    assert found[0] == pytest.approx(start, abs=.02)
    assert found[1] - found[0] == pytest.approx(whole, abs=.05)
    early = hits(Playing(document), whole, early=.05)
    assert early == [pytest.approx(start - .05, abs=.02)]


def test_a_hit_at_the_very_start(window):
    window.document.hit['from'] = 0
    assert len(hits(Playing(window.document), .5)) == 1


def test_a_hit_in_a_move_without_end(window):
    window.open('walk')
    window.document.set_hit('hand_front', .5, .2)
    length = window.document.length
    assert len(hits(Playing(window.document), 3 * length)) == 3


def test_no_sound_if_the_other_one_is_too_far_away(window):
    window.has_partner = True
    window.set_far(120)
    result = window.partner.check()
    found = hits(Playing(window.document, window.partner), 1)
    assert found[0] == pytest.approx(result.time, abs=.02)
    window.set_far(400)
    assert hits(Playing(window.document, window.partner), 1) == []


def test_you_hear_it_and_can_turn_it_off(window, heard):
    def play():
        window.play()
        for _ in range(40):
            window.tick(1 / FPS)
        window.stop()
    play()
    assert heard == ['foot_front'] or heard == ['foot_back']
    window.hears = False
    play()
    assert len(heard) == 1
    assert settings.read()['hears'] is False


@pytest.mark.parametrize('limb, name', [
    ('foot_front', 'punch'), ('sword', 'blade')])
def test_the_sounds_are_there(limb, name):
    file, volume = hearing.sound_of({'with': limb, 'power': 1})
    assert file.stem == name and file.exists()
    assert volume > hearing.sound_of({'with': limb, 'power': .35})[1] > .1


def test_without_a_loudspeaker(monkeypatch):
    """conftest.py has replaced play, so this looks at load"""
    def broken(file):
        raise OSError('no loudspeaker')
    monkeypatch.setattr(hearing.SoundLoader, 'load', broken)
    assert hearing.Hearing().load({'with': 'sword', 'power': 1}) is None


# The film

def test_everything_fits_in(window):
    """Also the foot at its highest point"""
    window.has_partner = True
    actor = film.Actor(window)
    moments = film.watch(window.document, window.partner, 25)
    stage = film.FilmStage(editor=actor)
    stage.frame(moments, 960)
    for moment in moments:
        for _, corners in stage.seen_parts(moment.spots, None, False):
            for x, y in corners:
                x, y = stage.beside(x + moment.way, y)
                assert 0 < x < stage.width and 0 < y < stage.height
    assert film.NARROW <= stage.width / stage.height <= film.WIDE + .01


def test_a_walk_stays_in_place_and_fits_together(window):
    window.open('walk')
    moments = film.watch(window.document, None, 25)
    assert {moment.way for moment in moments} == {0}
    foot = [moment.spots['foot_front'][0] for moment in moments]
    steps = [abs(b - a) for a, b in zip(foot, foot[1:])]
    assert abs(foot[0] - foot[-1]) <= max(steps) * 1.1


@pytest.mark.parametrize('name', ['fall', 'kick', 'jab', 'slash'])
@pytest.mark.parametrize('fps', [25, 60])
def test_it_ends_with_the_last_pose(window, name, fps):
    window.open(name)
    length = window.document.length
    moments = film.watch(window.document, None, fps)
    assert len(moments) >= (length + .45) * fps
    last = window.body.places(window.document.poses[-1])
    assert moments[-1].spots['hip'] == pytest.approx(last['hip'], abs=.01)


@draws
@pytest.mark.parametrize('place', [GAME, RIGBY])
def test_gif(place, tmp_path, monkeypatch):
    window = start(place, tmp_path, monkeypatch)
    window.open('kick')
    file = tmp_path / 'kick.gif'
    parts = list(film.Film(window, file).make())
    window.close()
    assert parts == sorted(parts) and parts[-1] == 1
    with Image.open(file) as image:
        assert image.height == 480 and image.info['loop'] == 0
        pictures = []
        for i in range(image.n_frames):
            image.seek(i)
            pictures.append(image.convert('RGB').tobytes())
        assert len(set(pictures)) > 10      # It moves


@draws
def test_the_photo_is_never_in_it(window, tmp_path):
    def make(name):
        list(film.Film(window, tmp_path / name).make())
        return (tmp_path / name).read_bytes()
    before = make('one.gif')
    Image.new('RGB', (200, 200), 'red').save(tmp_path / 'red.png')
    import behind
    name = behind.load(tmp_path / 'red.png', tmp_path / 'behind')
    window.document.data['behind'] = behind.settings(name)
    window.has_picture = True
    window.shows_areas = True
    assert make('two.gif') == before


@has_ffmpeg
def test_video(window, tmp_path):
    file = tmp_path / 'kick.mp4'
    window.has_partner = True
    list(film.Film(window, file).make())
    result = subprocess.run(
        [shutil.which('ffmpeg'), '-i', str(file), '-f', 'null', '-'],
        capture_output=True, text=True).stderr
    assert 'Video: h264' in result and 'Audio: aac' in result
    list(film.Film(window, tmp_path / 'quiet.mp4', with_sound=False).make())
    result = subprocess.run(
        [shutil.which('ffmpeg'), '-i', str(tmp_path / 'quiet.mp4')],
        capture_output=True, text=True).stderr
    assert 'Audio' not in result


def test_the_track_has_the_hits_at_the_right_time(tmp_path):
    hit = {'with': 'foot_front', 'power': 1}
    hearing.write_track(tmp_path / 'a.wav', 2, [(.5, hit), (1.9, hit)])
    with wave.open(str(tmp_path / 'a.wav')) as file:
        rate = file.getframerate()
        assert file.getnframes() == 2 * rate
        assert not any(file.readframes(rate // 2 - 1))
        assert any(file.readframes(rate // 10))


def test_video_without_ffmpeg(window, tmp_path, monkeypatch):
    monkeypatch.setattr(film.shutil, 'which', lambda name: None)
    with pytest.raises(film.Problem, match='brew install'):
        film.Film(window, tmp_path / 'kick.mp4')
    film.Film(window, tmp_path / 'kick.gif')


@pytest.mark.parametrize('ending', [
    '.gif', pytest.param('.mp4', marks=has_ffmpeg)])
def test_stop_in_the_middle_leaves_nothing(window, tmp_path, ending):
    file = tmp_path / ('kick' + ending)
    parts = film.Film(window, file).make()
    next(parts)
    parts.close()
    assert not file.exists()


def test_names(tmp_path):
    assert film.free_name(tmp_path, 'kick', '.gif').name == 'kick.gif'
    (tmp_path / 'kick.gif').touch()
    assert film.free_name(tmp_path, 'kick', '.gif').name == 'kick_2.gif'
    assert film.good_name('Jump Kick-2') and film.good_name('kick')
    for bad in '', '../kick', 'a/b', '.kick', 'a:b', ' ':
        assert not film.good_name(bad)


def test_folder(tmp_path):
    assert film.folder(str(tmp_path)) == tmp_path
    assert film.folder(str(tmp_path / 'gone')).is_dir()
    assert film.folder().is_dir()
    home = pathlib.Path.home()
    assert film.short(home / 'Movies').replace('\\', '/') == '~/Movies'
    assert film.short(tmp_path.anchor) == tmp_path.anchor


def test_the_questions(window, tmp_path):
    """From the button to the finished file"""
    from kivy.clock import Clock
    settings.write(films=str(tmp_path))
    window.ask_film()
    question = window.popup
    question.ids.field.text = 'a/b'
    question.answer('GIF')
    assert 'name of a file' in question.text
    question.ids.field.text = 'my kick'
    question.answer('GIF')
    file = pathlib.Path(tmp_path) / 'my kick.gif'
    for _ in range(600):
        Clock.tick()
        if 'ready' in getattr(window.popup, 'title', ''):
            break
    assert file.exists() and 'ready' in window.popup.title
    window.popup.answer('OK')
    assert not window.popup or window.popup.title == ''
