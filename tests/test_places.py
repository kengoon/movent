"""In the repository, Movent keeps its things in its own folder. When it is
installed, it can't write there."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile

import places

ROOT = pathlib.Path(__file__).parents[1]


def test_in_the_repository_nothing_moves():
    assert not places.IS_INSTALLED
    assert places.OWN == ROOT and places.GAMES == ROOT.parent
    assert places.EXAMPLES == ROOT / 'examples'


def test_where_an_installed_program_keeps_its_settings():
    home = pathlib.Path('home')

    def find(system, **say):
        return places.usual(system, home, say.get)
    assert find('darwin') == home / 'Library/Application Support/Movent'
    assert find('win32') == home / 'AppData/Roaming/Movent'
    assert find('win32', APPDATA='data') == pathlib.Path('data/Movent')
    assert find('linux') == home / '.local/share/Movent'
    assert find('linux', XDG_DATA_HOME='x') == pathlib.Path('x/Movent')


def test_the_first_start(tmp_path, monkeypatch):
    here = tmp_path / 'app'
    here.mkdir()
    with zipfile.ZipFile(here / 'examples.zip', 'w') as examples:
        examples.writestr('fighter_game/moves/jab.json', 'new')
    monkeypatch.setattr(places, 'HERE', here)
    monkeypatch.setattr(places, 'IS_INSTALLED', True)
    monkeypatch.setattr(places, 'OWN', tmp_path / 'a/b/Movent')
    monkeypatch.setattr(places, 'GAMES', tmp_path / 'Movent')
    monkeypatch.setitem(os.environ, 'PATH', os.environ['PATH'])
    monkeypatch.setitem(os.environ, 'PYTHONHOME', 'x')
    places.prepare()
    assert places.OWN.is_dir() and 'PYTHONHOME' not in os.environ
    move = tmp_path / 'Movent/fighter_game/moves/jab.json'
    assert move.read_text() == 'new'
    # Your own changes stay, also after an update
    move.write_text('mine')
    places.prepare()
    assert move.read_text() == 'mine'


def test_installed_it_uses_other_folders(tmp_path):
    """Every module that remembers something asks places.py"""
    files = tmp_path / 'installed'
    files.mkdir()
    for file in ROOT.glob('*.py'):
        if file.name != 'setup.py':
            shutil.copy(file, files)
    shutil.copytree(ROOT / 'widgets', files / 'widgets')
    code = ('import json, settings, drafts, behind, character as c; '
            'print(json.dumps([str(one) for one in (settings.FILE, '
            'drafts.FOLDER, behind.FOLDER, c.RECENT, c.PLACES)]))')
    home = tmp_path / 'home'
    # Only the bones come from here
    bones = {'PYTHONPATH': str(ROOT)}
    done = subprocess.run(
        [sys.executable, '-c', code], cwd=files, capture_output=True, text=True,
        env={**os.environ, **bones, 'XDG_DATA_HOME': '', 'KIVY_NO_ARGS': '1',
             'KIVY_NO_CONSOLELOG': '1', 'KIVY_HOME': str(tmp_path), **{
                 name: str(home) for name in ('HOME', 'USERPROFILE', 'APPDATA')}})
    assert not done.returncode, done.stderr
    for file in json.loads(done.stdout.splitlines()[-1]):
        assert pathlib.Path(file).is_relative_to(home), file


def test_the_version_is_one_that_pip_knows():
    with open(ROOT / 'pyproject.toml', 'rb') as file:
        project = tomllib.load(file)['project']
    assert re.fullmatch(r'\d+(\.\d+)+', project['version'])
    assert project['scripts'] == {'movent': 'movent.start:main'}
