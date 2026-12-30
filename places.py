"""Where Movent keeps its things.

If you start it with Python, everything stays in its own folder. An installed
app can't write there, so app/main.py sets MOVENT_APP. Then the settings are
where the computer wants them, and your characters are in the folder Movent in
your home folder.
"""
import os
import pathlib
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
IS_APP = 'MOVENT_APP' in os.environ


def usual(system=sys.platform, home=None, say=os.environ.get):
    """The folder where the apps of this computer keep their settings"""
    home = home or pathlib.Path.home()
    folder = {
        'darwin': home / 'Library/Application Support',
        'win32': pathlib.Path(say('APPDATA') or home / 'AppData/Roaming')}.get(
            system, pathlib.Path(say('XDG_DATA_HOME') or home / '.local/share'))
    return folder / 'Movent'


OWN = usual() if IS_APP else HERE       # Settings, drafts, cut videos
GAMES = pathlib.Path.home() / 'Movent' if IS_APP else HERE.parent
EXAMPLES = GAMES if IS_APP else HERE / 'examples'


def prepare():
    """The first start of the app: makes the folders, and puts the examples
    where you can change them. Later, your changes stay."""
    OWN.mkdir(parents=True, exist_ok=True)
    if not GAMES.exists():
        GAMES.mkdir(parents=True)
        with zipfile.ZipFile(HERE / 'examples.zip') as examples:
            examples.extractall(GAMES)
    if sys.platform == 'darwin':
        # An app doesn't know the programs of Homebrew, such as ffmpeg
        os.environ['PATH'] = os.pathsep.join(
            [os.environ.get('PATH', ''), '/opt/homebrew/bin', '/usr/local/bin'])
    # They are for the Python in the app, and not for the programs it starts
    for name in 'PYTHONHOME', 'PYTHONPATH':
        os.environ.pop(name, None)
