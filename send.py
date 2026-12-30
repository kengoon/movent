"""Sends something from Rigby2D into a game:

- Parcel: one move, for a fighter that the game already has
- Family: a whole new character, with his picture, atlas, bones and all moves

Everything is checked first, so that the game can really play it. The files of
Rigby2D are never changed.
"""
import copy
import json
import pathlib
import re

import character
import settings
from areas import NAME, label
from editing import keep, shortest
from kivent_skeleton.skeleton import Move, Skeleton

SOURCE = 'Rigby2D'      # Written into the move, so you know where it is from


def game():
    """The folder of the game, or the file with the bones of its fighter. None
    if you haven't chosen one."""
    try:
        path = pathlib.Path(settings.read()['game'])
        return path if character.find(path)[0] == 'game' else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def choose_game(path):
    opened = character.Opened(path)
    if opened.kind != 'game':
        raise ValueError('This is an export from Rigby2D, and not a game')
    settings.write(game=str(opened.path))


class Parcel:
    """
    A move on its way into a game.

    data: what is written into the file
    replaces: True if the game already has a move with this name
    notes: what you should know about it
    """

    def __init__(self, document, folder, name):
        if not NAME.fullmatch(name):
            raise ValueError('Use small letters, numbers and _ in the name, '
                             'for example jump_kick')
        self.name, self.notes = name, []
        opened = character.Opened(folder)
        if opened.kind != 'game':
            raise ValueError('This is not the folder of a game')
        self.body, self.folder = opened.body, opened.moves
        self.file = self.folder / f'{name}.json'
        self.replaces = self.file.exists()
        self.old = json.loads(
            self.file.read_text('utf-8')) if self.replaces else {}
        self.before = self.old and Move(name, self.body.skeleton.bones,
                                        self.old)
        hit = copy.deepcopy(document.hit)
        self.check_hit(hit, document.length)
        # A new move plays once, because the game has no key for a new loop
        loop = bool(self.old.get('loop'))
        poses = self.poses(document, loop)
        self.data = {'loop': loop}
        if loop:
            self.data['length'] = round(document.length, 4)
            if 'start' in self.old:
                self.data['start'] = round(
                    self.old['start'] * document.length / self.before.length,
                    4)
        if hit:
            self.data['hit'] = hit
        self.data |= {'edited': True, 'source': SOURCE, 'poses': poses}
        Move(name, self.body.skeleton.bones, self.data)     # Is it correct?

    def check_hit(self, hit, length):
        if not length:
            raise ValueError('This move has only one pose')
        if not hit:
            if 'hit' in self.old:
                raise ValueError(f'In the game, {self.name} hits. Choose first '
                                 'what your move hits with.')
            return
        if self.old.get('loop'):
            raise ValueError(f'In the game, {self.name} goes on and on, so it '
                             'can not hit. Use another name.')
        if hit['to'] > length + .001:
            raise ValueError('The move ends before it hits. Drag the red part '
                             'in the timeline.')
        if hit['with'] not in {area['name']
                               for area in self.body.data.get('areas', [])}:
            raise ValueError(f'The fighter in the game has no touch area '
                             f'"{label(hit["with"])}" to hit with.')

    def poses(self, document, loop):
        theirs, ours = document.body.bones, self.body.bones
        poses = copy.deepcopy(document.poses)
        if document.loop and not loop:
            # A loop leaves out its last pose, because it is the first one
            poses.append(copy.deepcopy(poses[0]) | {'time': document.length})
        elif loop and not document.loop:
            raise ValueError(f'In the game, {self.name} goes on and on. So '
                             'your move has to end as it begins.')
        helpers = set(theirs) - set(document.places_for_areas())
        for name in set(theirs) - set(ours) - helpers:
            if any(abs(pose['angles'][name]) > .5 for pose in poses):
                raise ValueError(f'The bone {name} turns, and the fighter in '
                                 'the game does not have it.')
        first = document.body.data['bones'][0]
        root = self.body.data['bones'][0]
        if first['name'] != root['name']:
            raise ValueError(f'The body has to be the bone {root["name"]}, as '
                             f'in the game. Here it is {first["name"]}.')
        other = [name for name, bone in ours.items() if name in theirs
                 and name != root['name']
                 and (theirs[name]['parent'] != bone['parent'] or max(
                     abs(theirs[name][axis] - bone[axis]) for axis in 'xy')
                     > .5)]
        if other:
            self.notes.append('The body in the game has another shape there: '
                              + ', '.join(other[:3])
                              + '. So it can look different.')
        # The angles are seen from the start, and that is not the same in both
        turned = {name: shortest(
            theirs[name]['angle'] + poses[0]['angles'][name]
            - bone['angle']) - poses[0]['angles'][name]
            for name, bone in ours.items() if name in theirs}
        slower = document.length / self.before.length if self.before else 1
        result = []
        for pose in poses:
            new = {'time': round(pose['time'], 4)}
            for axis in 'xy':
                new[axis] = round(pose[axis] + first[axis] - root[axis], 2)
            if self.before:
                # How fast he goes forward is only known in the game
                speed = self.before.pose_at(min(
                    pose['time'] / slower, self.before.length - 1e-5))[2]
                if abs(speed) > .05:
                    new['travel'] = round(speed / slower, 1)
            show = self.show(document, pose['time'])
            if show:
                new['show'] = show
            new['angles'] = {
                name: round(pose['angles'][name] + turned[name], 2)
                if name in turned else 0 for name in ours}
            result.append(new)
        if any('travel' in pose for pose in result):
            for pose in result:
                pose.setdefault('travel', 0)
        return result

    def show(self, document, time):
        """The same pictures, if the fighter in the game has them"""
        rigby, found, missing = document.character, {}, set()
        ours = {(part['bone'], part['image'].split('/')[-1]):
                part.get('name', part['bone']) for part in self.body.parts}
        for name, seen in show_at(rigby, document.name, time).get(
                'show', {}).items():
            slot, _, picture = name.split('/', 2)
            bone = next(one['bone'] for one in rigby.slots
                        if one['name'] == slot)
            if (bone, picture) in ours:
                found.setdefault(slot, {})[ours[bone, picture]] = seen
            elif seen:
                missing.add(slot)
                note = (f'The fighter in the game has no picture {picture} on '
                        f'the bone {bone}, so the usual one stays.')
                if note not in self.notes:
                    self.notes.append(note)
        return {name: seen for slot, show in found.items()
                if slot not in missing for name, seen in show.items()}

    def send(self):
        """Writes it. The old move goes to moves/backup."""
        write(self.file, as_text(self.data))


def as_text(data):
    return json.dumps(data, indent=1).encode()


def write(file, data):
    """Writes a file. If there is another one already, that one is kept."""
    if file.exists():
        if file.read_bytes() == data:
            return
        keep(file)
    # If something goes wrong in between, the old file is still there
    new = file.with_name(f'{file.name}.new')
    new.write_bytes(data)
    new.replace(file)


def short(value):
    """Numbers with two digits are exact enough"""
    if isinstance(value, dict):
        return {key: short(one) for key, one in value.items()}
    if isinstance(value, list):
        return [short(one) for one in value]
    return round(value, 2) if isinstance(value, float) else value


def is_ours(file):
    """If a file was sent from here, and nobody has changed it since"""
    try:
        data = json.loads(file.read_text('utf-8'))
        return data.get('source') == SOURCE and not data.get('edited')
    except (OSError, ValueError, AttributeError):
        return False


def show_at(rigby, move, time):
    """The pictures that are different at this time of a move, for a pose"""
    first, now = rigby.shown(), rigby.shown(move, time + 1e-4)
    show = {name: name in now for name in sorted(first ^ now)}
    return {'show': show} if show else {}


class Family:
    """
    A whole character on his way into a game. The game loads him with
    load_atlas, load_skeleton and load_move.

    files: what is written, and where
    replaces: True if he is in the game already
    notes: what you should know before you send him
    """

    def __init__(self, document, path, name):
        if not NAME.fullmatch(name) or name == 'backup':
            raise ValueError('Use small letters, numbers and _ in the name, '
                             'for example ninja')
        game = character.Opened(path)
        if game.kind != 'game':
            raise ValueError('This is not the folder of a game')
        self.name, self.notes = name, []
        self.rigby, self.document = document.character, document
        # Next to the files of the fighter that is there already
        self.bones = game.file.with_name(f'{name}.json')
        self.atlas = game.atlas_file.with_name(f'{name}.atlas')
        self.picture = self.atlas.with_suffix('.png')
        moves = game.moves
        if moves.name == game.file.stem:
            moves = moves.parent
        self.moves = moves / name
        self.root = game.path if game.path.is_dir() else (
            game.file.parent.parent)
        self.replaces = self.bones.exists()
        if self.replaces and not is_ours(self.bones):
            raise ValueError(f'The game has a character {name} of its own. '
                             'Use another name.')
        for file in (self.atlas, self.picture, self.moves):
            if file.exists() and not self.replaces:
                raise ValueError(f'The game already has {file.name}, and it '
                                 'belongs to something else. Use another '
                                 'name.')
        self.files = {}
        self.pack_pictures()
        self.pack_bones()
        self.pack_moves()
        self.notes += self.rigby.notes

    def rename(self, image):
        """fighter/hand is ninja/hand in the game. So two characters can both
        have a hand."""
        return f'{self.name}/{image.split("/", 1)[1]}'

    def pack_pictures(self):
        (page, places), = self.rigby.atlas.items()
        self.files[self.picture] = (
            self.rigby.file.parent / page).read_bytes()
        self.files[self.atlas] = as_text({self.picture.name: {
            self.rename(image): place for image, place in places.items()}})

    def pack_bones(self):
        data = short(self.rigby.skeleton)
        first = self.rigby.shown()
        usual = {name.split('/')[0]: name for name in first}
        for part in data['parts']:
            part['image'] = self.rename(part['image'])
            slot, skin, _ = part['name'].split('/', 2)
            if skin == 'default' and part['name'] not in first and (
                    slot in usual):
                part['instead'] = usual[slot]   # So Movent can offer it
        self.data = {'source': SOURCE, **data,
                     'areas': copy.deepcopy(self.document.areas)}
        self.skeleton = Skeleton(self.name, self.data)  # Is it correct?
        self.files[self.bones] = as_text(self.data)

    def pack_moves(self):
        areas, used = {area['name'] for area in self.data['areas']}, set()
        for name, move in self.rigby.moves.items():
            # A name in Rigby2D can be anything, but this is a file
            simple = re.sub('[^a-z0-9_]+', '_', name.lower()).strip('_')
            simple = first = simple or 'move'
            number = 2
            while simple in used:
                simple, number = f'{first}_{number}', number + 1
            used.add(simple)
            if simple != name:
                self.notes.append(f'The move {name} is {simple} in the game')
            data = {'source': SOURCE, **short(
                {key: value for key, value in move.items()
                 if key != 'poses'})}
            if 'length' in move:
                data['length'] = round(move['length'], 4)
            data['poses'] = [
                short(pose) | {'time': round(pose['time'], 4)}
                | show_at(self.rigby, name, pose['time'])
                for pose in move['poses']]
            made = Move(simple, self.skeleton.bones, data)
            hit = self.document.extras['hits'].get(name)
            if hit and hit['with'] in areas and (
                    hit['to'] <= made.length + .001):
                data['hit'] = copy.deepcopy(hit)
            elif hit:
                self.notes.append(f'{name} does not hit in the game: its '
                                  'settings do not fit any more')
            self.files[self.moves / f'{simple}.json'] = as_text(data)
        self.gone = []
        for file in sorted(self.moves.glob('*.json')):
            if file in self.files:
                continue
            if is_ours(file):
                self.gone.append(file)
                continue
            try:        # Somebody made it here
                Move(file.stem, self.skeleton.bones,
                     json.loads(file.read_text('utf-8')))
            except (ValueError, KeyError, TypeError):
                self.notes.append(f'{file.name} was made here, and does not '
                                  'fit to the new bones')

    def send(self):
        """Writes all files. The bones are the last one: without them, nobody
        finds a character that is only half there."""
        self.moves.mkdir(exist_ok=True)
        for file, data in self.files.items():
            if file != self.bones:
                write(file, data)
        write(self.bones, self.files[self.bones])
        for file in self.gone:      # Not in Rigby2D any more
            keep(file)
            file.unlink()
        for what, path in ('moves', self.moves), ('atlas', self.atlas):
            if character.where(self.bones, what) != path:
                character.tell(self.bones, what, path)

    def code(self):
        """How the game loads him"""
        atlas, bones, moves = (
            path.relative_to(self.root).as_posix()
            if path.is_relative_to(self.root) else path.as_posix()
            for path in (self.atlas, self.bones, self.moves))
        return (f"texture_manager.load_atlas('{atlas}')\n"
                f"{self.name} = skeletons.load_skeleton(\n"
                f"    '{self.name}', '{bones}')\n"
                f"for file in pathlib.Path('{moves}').glob('*.json'):\n"
                f"    {self.name}.load_move(file)")


def free_name(document, path):
    """A name for the character that the game doesn't use yet, or the one he
    has there"""
    first = re.sub('[^a-z0-9_]+', '_', document.character.name.lower())
    first = first.strip('_0123456789') or 'character'
    name, number = first, 2
    while True:
        try:
            Family(document, path, name)
            return name
        except ValueError:
            if number > 9:
                return first
        name, number = f'{first}_{number}', number + 1
