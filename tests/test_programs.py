"""Movent in the list of programs, on Linux"""
import configparser
import shutil
import subprocess
import sys

import pytest

import places
import programs
import settings


@pytest.fixture
def linux(monkeypatch, tmp_path):
    file = tmp_path / 'My "best" 100% $files' / 'Movent.AppImage'
    if sys.platform == 'win32':     # It doesn't allow such names
        file = tmp_path / 'My files' / 'Movent.AppImage'
    file.parent.mkdir()
    file.touch()
    own = tmp_path / 'own'
    own.mkdir()
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setattr(places, 'IS_INSTALLED', True)
    monkeypatch.setattr(places, 'OWN', own)
    monkeypatch.setattr(settings, 'FILE', own / 'settings.json')
    monkeypatch.setenv('APPIMAGE', str(file))
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path / 'share'))
    picture = tmp_path / 'picture.png'
    picture.write_bytes(b'png')
    return picture


def read():
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read(programs.entry(), 'utf-8')
    return parser['Desktop Entry']


def test_yes(linux, tmp_path):
    assert programs.should_ask()
    assert programs.add(linux) == ''
    assert not programs.should_ask()
    assert read()['StartupWMClass'] == programs.NAME
    assert (tmp_path / 'own/movent.png').read_bytes() == b'png'
    assert read()['Icon'].endswith('movent.png')


@pytest.mark.skipif(not shutil.which('desktop-file-validate'),
                    reason='It needs desktop-file-utils')
def test_linux_understands_it(linux):
    programs.add(linux)
    done = subprocess.run(['desktop-file-validate', programs.entry()],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


def test_signs_that_mean_something():
    text = programs.written('/a "b" 5%/$c', '/icon.png')
    assert r'Exec="/a \\"b\\" 5%%/\\$c" %f' in text


def test_no(linux):
    programs.leave()
    assert not programs.should_ask() and not programs.entry().exists()
    programs.follow(linux)
    assert not programs.entry().exists()


def test_you_moved_it(linux, monkeypatch, tmp_path):
    programs.add(linux)
    new = tmp_path / 'Movent-2.AppImage'
    new.touch()
    monkeypatch.setenv('APPIMAGE', str(new))
    programs.follow(linux)
    assert 'Movent-2.AppImage' in read()['Exec']
    programs.entry().unlink()       # You took it out yourself
    programs.follow(linux)
    assert not programs.entry().exists() and not programs.should_ask()


def test_it_cannot_write(linux, tmp_path):
    (tmp_path / 'share').write_text('a file, and no folder')
    assert programs.add(linux).startswith('That did not work')


def test_never_elsewhere(linux, monkeypatch):
    monkeypatch.setattr(places, 'IS_INSTALLED', False)
    assert not programs.should_ask()
    monkeypatch.setattr(places, 'IS_INSTALLED', True)
    monkeypatch.delenv('APPIMAGE')
    assert not programs.should_ask()
    monkeypatch.setattr(sys, 'platform', 'darwin')
    assert not programs.should_ask()
