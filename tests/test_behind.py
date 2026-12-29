"""python -m pytest tests"""
import shutil
import subprocess

import pytest
from PIL import Image

import behind
import editing
from world import GAME


@pytest.fixture
def photo(tmp_path):
    file = tmp_path / 'My Kick (1).PNG'
    Image.new('RGBA', (300, 600), 'red').save(file)
    return file


def test_photo(tmp_path, photo):
    name = behind.load(photo, tmp_path / 'behind')
    assert name == 'my_kick_1'
    picture = behind.Behind(name, tmp_path / 'behind')
    assert not picture.is_video and picture.seconds == 0
    assert (picture.width, picture.height) == (300, 600)
    place = behind.settings(name)
    assert picture.file(picture.number(place, 3)).exists()
    assert picture.box(place) == (-92.5, -20, 185, 370)


def test_same_name_twice(tmp_path, photo):
    names = [behind.load(photo, tmp_path / 'behind') for _ in range(2)]
    assert names == ['my_kick_1', 'my_kick_1_2']


def test_photo_of_a_phone_is_turned(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6        # The camera was held upright
    file = tmp_path / 'a.jpg'
    Image.new('RGB', (600, 300)).save(file, exif=exif)
    name = behind.load(file, tmp_path / 'behind')
    picture = behind.Behind(name, tmp_path / 'behind')
    assert (picture.width, picture.height) == (300, 600)


@pytest.mark.parametrize('name', ['a.txt', 'broken.jpg', 'broken.mp4',
                                  'missing.jpg'])
def test_wrong_files_leave_nothing(tmp_path, name):
    if name != 'missing.jpg':
        (tmp_path / name).write_text('hello')
    with pytest.raises(behind.Problem):
        behind.load(tmp_path / name, tmp_path / 'behind')
    assert not list(tmp_path.glob('behind/*'))


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='needs ffmpeg')
def test_video(tmp_path):
    file = tmp_path / 'kick.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    'testsrc=size=640x360:rate=25:duration=2', str(file)],
                   check=True)
    name = behind.load(file, tmp_path / 'behind')
    picture = behind.Behind(name, tmp_path / 'behind')
    assert picture.is_video and picture.seconds == pytest.approx(2, abs=.1)
    place = behind.settings(name)
    place['start'] = .5
    assert picture.number(place, 0) == 15
    assert picture.number(place, 1) == 45
    assert picture.number(place, 99) == picture.count - 1
    assert picture.file(picture.count - 1).exists()


def test_zoom_keeps_the_point_under_the_mouse():
    place = behind.settings('a') | {'x': 30, 'y': 10}
    behind.zoom(place, 2, 50, 100)
    assert (place['x'], place['y'], place['size']) == (10, -80, 740)


def test_video_fits_after_a_stretch(tmp_path):
    shutil.copy(GAME / 'moves/kick.json', tmp_path)
    document = editing.Document(
        editing.Body(GAME / 'assets/fighter.json'), tmp_path)
    document.open('kick')
    length = document.length
    document.data['behind'] = behind.settings('a') | {'start': 1}
    document.stretch(length * 2)
    # The same picture is at the end
    place = document.data['behind']
    assert place['speed'] * document.length == pytest.approx(length)
    document.save()
    document.open('kick')
    assert document.data['behind'] == place
