"""Started with Python, Movent keeps its things in its own folder. The app can't
write there."""
import json
import os
import pathlib
import subprocess
import sys
import zipfile

import places

ROOT = pathlib.Path(__file__).parents[1]


def test_with_python_nothing_moves():
    assert not places.IS_APP
    assert places.OWN == ROOT and places.GAMES == ROOT.parent
    assert places.EXAMPLES == ROOT / 'examples'


def test_where_an_app_keeps_its_settings():
    home = pathlib.Path('home')

    def find(system, **say):
        return places.usual(system, home, say.get)
    assert find('darwin') == home / 'Library/Application Support/Movent'
    assert find('win32') == home / 'AppData/Roaming/Movent'
    assert find('win32', APPDATA='data') == pathlib.Path('data/Movent')
    assert find('linux') == home / '.local/share/Movent'
    assert find('linux', XDG_DATA_HOME='x') == pathlib.Path('x/Movent')


def test_the_first_start_of_the_app(tmp_path, monkeypatch):
    here = tmp_path / 'app'
    here.mkdir()
    with zipfile.ZipFile(here / 'examples.zip', 'w') as examples:
        examples.writestr('fighter_game/moves/jab.json', 'new')
    monkeypatch.setattr(places, 'HERE', here)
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


def test_the_app_uses_other_folders(tmp_path):
    """Every module that remembers something asks places.py"""
    code = ('import json, settings, drafts, behind, character as c; '
            'print(json.dumps([str(one) for one in (settings.FILE, '
            'drafts.FOLDER, behind.FOLDER, c.RECENT, c.PLACES)]))')
    home = {name: str(tmp_path) for name in ('HOME', 'USERPROFILE', 'APPDATA')}
    done = subprocess.run(
        [sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True,
        env={**os.environ, **home, 'MOVENT_APP': '1', 'XDG_DATA_HOME': '',
             'KIVY_NO_ARGS': '1', 'KIVY_NO_CONSOLELOG': '1'})
    assert not done.returncode, done.stderr
    for file in json.loads(done.stdout.splitlines()[-1]):
        assert pathlib.Path(file).is_relative_to(tmp_path), file
