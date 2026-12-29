"""Opens the folder of a character. There are two kinds:

- The folder of a game: assets/fighter.json, assets/fighter.atlas and moves/.
  You change its moves here.
- An export from Rigby2D: fighter.json, fighter.atlas and fighter.png. You
  only watch its moves here, and say when they hit.

The files of a game can be in other places too. Then asking.py asks for them.
"""
import json
import pathlib

from editing import Body, Document
from extras import RigbyDocument
from rigby2d import Character

HERE = pathlib.Path(__file__).parent
RECENT = HERE / 'recent.json'
PLACES = HERE / 'places.json'
# Without these bones, the dots have nothing to drag
NEEDED = {'hip', 'chest', 'head'} | {
    f'{bone}_{side}' for side in ('back', 'front') for bone in (
        'shoulder', 'pelvis', 'upper_arm', 'lower_arm', 'hand', 'thigh',
        'shin', 'foot')}


def _has(file, *keys):
    try:
        data = json.loads(file.read_text('utf-8'))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and all(key in data for key in keys)


class Missing(ValueError):
    """A file isn't in its usual place. The person can say where it is.

    what: 'bones', 'moves' or 'atlas'
    file: the file with the bones, if it is known
    """
    def __init__(self, text, what, file=None):
        super().__init__(text)
        self.what, self.file = what, file


# Files in other places. The person has told us where they are.

def told():
    try:
        found = json.loads(PLACES.read_text('utf-8'))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def tell(file, what, path):
    """Remembers where the moves or the atlas of this character are"""
    places = told()
    places.setdefault(str(file), {})[what] = str(path)
    PLACES.write_text(json.dumps(places, indent=1), 'utf-8')


def has_moves(folder):
    return folder.is_dir() and any(
        _has(file, 'poses') for file in folder.glob('*.json'))


def where(file, what):
    """
    Where the 'moves' or the 'atlas' of a character are, or None. An answer of
    the person comes first. Then these places:

    - moves: moves/ninja/ or moves/, next to the folder with the bones
    - atlas: next to the bones, with the same name
    """
    answer = told().get(str(file), {}).get(what)
    moves = file.parent.parent / 'moves'
    usual = ([moves / file.stem, moves] if what == 'moves'
             else [file.with_suffix('.atlas')])
    for path in ([pathlib.Path(answer)] if answer else []) + usual:
        if has_moves(path) if what == 'moves' else path.is_file():
            return path
    return None


def check_bones(file):
    """Complains if this is not a character"""
    if not (_has(file, 'bones', 'parts') or _has(file, 'bones', 'slots')):
        raise ValueError(f'There are no bones in {file.name}')


def check_moves(folder):
    if not has_moves(folder):
        raise ValueError(f'There are no moves in {folder.name}')


def check_atlas(file, atlas):
    """Is it an atlas of Kivy, and does it have all pictures of the body?"""
    try:
        pages = json.loads(atlas.read_text('utf-8'))
        names = {name for places in pages.values() for name in places}
    except (OSError, ValueError, AttributeError, TypeError):
        raise ValueError(f'{atlas.name} is not an atlas of Kivy') from None
    for page in pages:
        if not (atlas.parent / page).is_file():
            raise ValueError(f'The picture {page} is not next to {atlas.name}')
    parts = json.loads(file.read_text('utf-8'))['parts']
    gone = {part['image'] for part in parts} - names
    if gone:
        raise ValueError(f'{atlas.name} is from another character: it has no '
                         f'{", ".join(sorted(gone)[:3])}')


def bodies(folder):
    """The files with bones in the folder of a game. Those that came from
    Rigby2D are the last ones, so the fighter of the game stays the first."""
    files = [file for file in sorted((folder / 'assets').glob('*.json'))
             if _has(file, 'bones', 'parts')]
    return sorted(files, key=lambda file: _has(file, 'source'))


def find(path):
    """
    Finds out what is in a folder. First it looks in the usual places, and in
    those that the person has told us.

    Return:
        tuple: 'game' or 'rigby', and the file with the bones
    """
    path = pathlib.Path(path).expanduser().resolve()
    if path.is_file():
        if not _has(path):
            raise ValueError(f'{path.name} is broken, or not finished yet')
        files = [path]
        games = files if _has(path, 'bones', 'parts') else []
    else:
        files, games = sorted(path.glob('*.json')), bodies(path)
    exports = [file for file in files if _has(file, 'bones', 'slots')]
    if games:
        missing = next((what for what in ('moves', 'atlas')
                        if not where(games[0], what)), None)
        if not missing:
            return 'game', games[0]
        if not exports:
            raise Missing(f'{games[0].name} is there, but not its {missing}',
                          missing, games[0])
    if len(exports) > 1:
        raise ValueError('There are several exports in this folder: '
                         f'{", ".join(file.name for file in exports)}. '
                         'Give each one a folder of its own.')
    if not exports:
        raise Missing(f'There is no character in {path}', 'bones')
    return 'rigby', exports[0]


class Opened:
    """A character that is open: its body, and where its pictures are.

    path: what the editor remembers. It is the folder, or the file with the
        bones if the files are in other places.
    name: what you read in the editor
    """

    def __init__(self, path):
        self.kind, self.file = find(path)
        self.moves, self.atlas_file = None, self.file.with_suffix('.atlas')
        self.path = self.file.parent
        if self.kind == 'game':
            self.moves = where(self.file, 'moves')
            self.atlas_file = where(self.file, 'atlas')
            folder = self.file.parent.parent
            usual = (bodies(folder)[:1] == [self.file]
                     and self.moves == folder / 'moves')
            self.path = folder if usual else self.file
        self.name = self.path.stem if self.path.is_file() else self.path.name
        self.load()

    def load(self):
        if self.kind == 'game':
            self.rigby = None
            self.body = Body(self.file)
            missing = NEEDED - set(self.body.bones)
            if missing:
                raise ValueError('This character has no bones with the names '
                                 + ', '.join(sorted(missing)[:4])
                                 + '. The dots need them.')
            check_atlas(self.file, self.atlas_file)
            self.atlas = json.loads(self.atlas_file.read_text('utf-8'))
        else:
            self.rigby = Character(self.file)
            self.body = Body(self.rigby.skeleton)
            self.atlas = self.rigby.atlas

    def document(self):
        if self.kind == 'game':
            return Document(self.body, self.moves, self.file)
        return RigbyDocument(self.body, self.rigby)

    def images(self):
        """The picture of every part"""
        from kivy.core.image import Image
        images = {}
        for page, places in self.atlas.items():
            texture = Image(str(self.atlas_file.parent / page), nocache=True).texture
            for name, place in places.items():
                images[name] = texture.get_region(*place)
        return images

    def stamp(self):
        """It changes when there is a new export"""
        return [file.stat().st_mtime_ns if file.exists() else 0
                for file in (self.file, *(self.file.with_suffix(end)
                                          for end in ('.atlas', '.png')))]


# The characters for the start

def recent():
    try:
        return [path for path in json.loads(RECENT.read_text('utf-8'))
                if pathlib.Path(path).exists()]
    except (OSError, ValueError):
        return []


def remember(path):
    paths = [str(path)] + [old for old in recent() if old != str(path)]
    RECENT.write_text(json.dumps(paths[:8], indent=1), 'utf-8')


def nearby(root=HERE.parent, examples=HERE / 'examples'):
    """The characters you opened before, those in the folders next to this
    project, and the examples: a list of (kind, folder)"""
    paths = [pathlib.Path(path) for path in recent()]
    for place in root, examples:
        for folder in sorted(place.iterdir()) if place.is_dir() else ():
            if folder.is_dir() and folder != HERE:
                paths += [folder, *sorted((folder / 'characters').glob('*/'))]
    found = {}
    for path in paths:
        try:
            kind, file = find(path)
            found.setdefault(file, (kind, path.resolve()))
        except (ValueError, OSError):
            pass
    return list(found.values())
