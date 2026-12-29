"""Keeps work that isn't saved yet, in case the editor or the computer stops.

It is written into the folder drafts of Movent, and never into your game. When
you save, or don't want it any more, it is deleted.
"""
import hashlib
import json
import pathlib
import time

FOLDER = pathlib.Path(__file__).resolve().parent / 'drafts'


def _place(file, name):
    """One file for every move of every character"""
    number = hashlib.sha1(str(file).encode()).hexdigest()[:10]
    return FOLDER / f'{file.stem}-{number}-{name or "settings"}.json'


def keep(file, name, text):
    """file is the one with the bones, and text is all of the work"""
    FOLDER.mkdir(exist_ok=True)
    place = _place(file, name)
    new = place.with_suffix('.new')
    new.write_text(json.dumps({
        'file': str(file), 'name': name, 'when': time.time(), 'text': text}),
        'utf-8')
    new.replace(place)


def drop(file, name):
    _place(file, name).unlink(missing_ok=True)


def find(file):
    """The work for this character: a list of (name, text, when), the newest
    first"""
    found = []
    for place in FOLDER.glob('*.json'):
        try:
            data = json.loads(place.read_text('utf-8'))
            if data['file'] == str(file):
                found.append((data['name'], data['text'], data['when']))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return sorted(found, key=lambda one: -one[2])
