"""Linux: puts Movent into the list of programs, if you say yes. The app for Linux
is a single file that nobody installed. So the desktop doesn't know it, and shows a
general icon for it. It takes the icon from a small text file in your own folder.
"""
import os
import pathlib
import shutil
import sys

import places
import settings

NAME = 'io.github.kengoon.movent'       # The window has the same one
ENTRY = '''[Desktop Entry]
Type=Application
Name=Movent
Comment=Make your KivEnt fighters move
Exec="{file}" %f
Icon={icon}
Categories=Development;Graphics;
StartupWMClass={name}
Terminal=false
'''


def app():
    """The file of the app, or None if this isn't the app for Linux"""
    file = os.environ.get('APPIMAGE')
    if not (sys.platform.startswith('linux') and places.IS_INSTALLED and file
            and pathlib.Path(file).is_file()):
        return None
    return file


def entry():
    folder = os.environ.get('XDG_DATA_HOME') or (
        pathlib.Path.home() / '.local/share')
    return pathlib.Path(folder, 'applications', NAME + '.desktop')


def written(file, icon):
    """The text file. These signs mean something else in it."""
    for sign in '\\`$"':
        file = file.replace(sign, '\\' + sign)
    # In such a file, a \ is written twice. And %f is what you open with it.
    file = file.replace('\\', '\\\\').replace('%', '%%')
    return ENTRY.format(file=file, icon=str(icon).replace('\\', '\\\\'),
                        name=NAME)


def should_ask():
    return bool(app()) and 'programs' not in settings.read() and (
        not entry().exists())


def add(picture):
    """Gives back what went wrong, or ''"""
    try:
        icon = places.OWN / 'movent.png'
        shutil.copyfile(picture, icon)
        entry().parent.mkdir(parents=True, exist_ok=True)
        entry().write_text(written(app(), icon), 'utf-8')
        settings.write(programs=True)
    except OSError as error:
        return f'That did not work: {error.strerror}'
    return ''


def leave():
    """Don't ask again"""
    settings.write(programs=False)


def follow(picture):
    """You have moved the file, or have a newer one: the list finds it again"""
    if app() and settings.read().get('programs') and entry().exists():
        if written(app(), places.OWN / 'movent.png') != entry().read_text(
                'utf-8', 'replace'):
            add(picture)
