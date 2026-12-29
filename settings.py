"""What the editor remembers: your game, and light or dark colors"""
import json
import pathlib

FILE = pathlib.Path(__file__).resolve().parent / 'settings.json'


def read():
    try:
        found = json.loads(FILE.read_text('utf-8'))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def write(**changes):
    """Changes only these settings, and keeps the others"""
    FILE.write_text(json.dumps({**read(), **changes}, indent=1), 'utf-8')
