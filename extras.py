"""What a game needs to know about a character from Rigby2D: when a move hits,
and where the body can be touched.

It is saved in a file of its own next to the export, for example
fighter.extras.json. So a new export doesn't delete it, and the files of
Rigby2D are never written.
"""
import copy
import json

from editing import Document

MOST_AREAS = 24
# The touch areas of a character with the bones of the fighter
FIGHTER = [
    dict(name='head', bone='head', start=10, end=36, radius=16),
    dict(name='chest', bone='chest', start=4, end=50, radius=20),
    dict(name='belly', bone='hip', start=-4, end=26, radius=19),
    dict(name='sword', bone='sword', start=16, end=108, radius=4)]
for _side in 'back', 'front':
    FIGHTER += [
        dict(name=f'thigh_{_side}', bone=f'thigh_{_side}', start=10, end=74,
             radius=14),
        dict(name=f'shin_{_side}', bone=f'shin_{_side}', start=4, end=70,
             radius=10),
        dict(name=f'foot_{_side}', bone=f'foot_{_side}', start=-4, end=24,
             radius=9),
        dict(name=f'arm_{_side}', bone=f'lower_arm_{_side}', start=14, end=44,
             radius=8),
        dict(name=f'hand_{_side}', bone=f'hand_{_side}', start=2, end=14,
             radius=9)]


def label(name):
    """'hand_front' is 'Front hand'"""
    *words, last = name.split('_')
    if words and last in ('front', 'back'):
        words.insert(0, last)
    else:
        words.append(last)
    return ' '.join(words).capitalize()


def suggest(character):
    """Touch areas to start with"""
    bones = {bone['name'] for bone in character.bones}
    areas = [area for area in FIGHTER if area['bone'] in bones]
    if len(areas) >= len(FIGHTER) / 2:
        return copy.deepcopy(areas)
    # Another body: one for every bone with a picture
    areas = {}
    for part in character.skeleton['parts']:
        bone = character.pieces[part['name']][0]
        bone = next(slot['bone'] for slot in character.slots
                    if slot['name'] == bone)
        if not part['hidden'] and bone not in areas:
            areas[bone] = dict(
                name=bone, bone=bone, start=0,
                end=round(character.rig.bones[bone].get('length', 0) or 10, 1),
                radius=round(max(4, min(abs(part['width']),
                                        abs(part['height'])) * .35), 1))
    return list(areas.values())[:MOST_AREAS]


class RigbyDocument(Document):
    """The moves of an export. The poses can only be watched. Undo and save
    are for the settings."""
    can_edit = False

    def __init__(self, body, character):
        super().__init__(body, character.file.parent)
        self.character = character
        self.file = character.file.with_name(f'{character.name}.extras.json')
        self.extras = self._read()
        self.saved = self._copy()

    # Files

    def _read(self):
        if not self.file.exists():
            return {'hits': {}, 'areas': suggest(self.character)}
        try:
            extras = json.loads(self.file.read_text('utf-8'))
            for hit in extras['hits'].values():
                hit['from'], hit['to'], hit['with'], hit['power']
            for area in extras['areas']:
                area['name'], area['bone'], area['start'], area['end']
                area['radius']
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ValueError(
                f'{self.file.name} can not be read, and I leave it alone: '
                f'{type(error).__name__} {error}') from None
        return extras

    def names(self):
        return sorted(self.character.moves)

    def open(self, name):
        self.name = name
        data = copy.deepcopy(self.character.moves[name])
        data['poses'] = [{'time': pose['time']} | self.body.full(pose)
                         for pose in data['poses']]
        self.data = data
        self.undos, self.redos = [], []
        self._move = None

    def save(self):
        new = self.file.with_suffix('.new')
        new.write_text(json.dumps(self.extras, indent=1), 'utf-8')
        new.replace(self.file)
        self.saved = self._copy()

    @property
    def draft_name(self):
        return ''       # The settings of all moves are together

    def restore(self, name, text):
        extras = json.loads(text)
        extras['hits'].items(), extras['areas'][:]
        self.remember()
        self.extras = extras

    def replace(self, body, character):
        """There is a new export. The settings stay."""
        self.body, self.character = body, character
        names = self.names()
        self.open(self.name if self.name in names else names[0])

    def problems(self):
        """Settings that don't fit to the export. They are kept."""
        found = []
        moves = self.character.moves
        names = {area['name'] for area in self.extras['areas']}
        for name, hit in self.extras['hits'].items():
            if name not in moves:
                found.append(f'The move {name} is gone.')
                continue
            poses = moves[name]['poses']
            if hit['to'] > moves[name].get('length', poses[-1]['time']) + .001:
                found.append(f'{name} ends before it hits.')
            if hit['with'] not in names:
                found.append(f'{name} hits with {hit["with"]}, and there is '
                             'no such touch area.')
        for area in self.extras['areas']:
            if area['bone'] not in self.body.bones:
                found.append(f'The bone {area["bone"]} is gone. The touch '
                             f'area {area["name"]} needs it.')
        return found

    # Undo

    def _copy(self):
        return json.dumps(self.extras)

    def _load(self, text):
        self.extras = json.loads(text)

    def move(self):
        # The poses never change, so it is calculated only once
        if self._move is None:
            self._move = super().move()
        return self._move

    # When it hits

    @property
    def hit(self):
        return self.extras['hits'].get(self.name)

    def _put_hit(self, hit):
        if hit is None:
            self.extras['hits'].pop(self.name, None)
        else:
            self.extras['hits'][self.name] = hit

    # Touch areas

    @property
    def areas(self):
        """Those that can be shown"""
        return [area for area in self.extras['areas']
                if area['bone'] in self.body.bones]

    def area(self, name):
        return next((area for area in self.areas if area['name'] == name),
                    None)

    def places_for_areas(self):
        """The bones, without the small ones that only turn a picture"""
        return [name for name in self.body.bones
                if name in self.character.rig.bones]

    def add_area(self, name, bone):
        if not self.NAME.fullmatch(name):
            raise ValueError('Use small letters, numbers and _ in the name, '
                             'for example left_ear')
        if any(area['name'] == name for area in self.extras['areas']):
            raise ValueError(f'There already is a touch area {name}')
        if len(self.extras['areas']) >= MOST_AREAS:
            raise ValueError(f'Only {MOST_AREAS} touch areas are possible')
        self.extras['areas'].append(
            dict(name=name, bone=bone, start=0, end=20, radius=10))

    def delete_area(self, name):
        used = [move for move, hit in self.extras['hits'].items()
                if hit['with'] == name]
        if used:
            raise ValueError(f'{", ".join(used)} hits with {label(name)}. '
                             'Choose something else there first.')
        self.extras['areas'] = [area for area in self.extras['areas']
                                if area['name'] != name]

    def drag_area(self, name, what, x, y):
        """what is 'start', 'end' or 'all'. x and y are seen from the bone,
        and for 'all', they are how far it moves."""
        area = self.area(name)
        if what == 'all':
            area['start'] = round(area['start'] + x, 2)
            area['end'] = round(area['end'] + x, 2)
            area['y'] = round(area.get('y', 0) + y, 2)
        else:
            area[what] = round(x, 2)

    def find_area(self, spots, x, y, areas=None):
        """The smallest touch area at this point, or None"""
        found = []
        for area in self.areas if areas is None else areas:
            a, b = self.body.local(spots[area['bone']], x, y)
            low, high = sorted((area['start'], area['end']))
            far = ((a - min(max(a, low), high)) ** 2
                   + (b - area.get('y', 0)) ** 2) ** .5
            if far <= area['radius']:
                found.append((area['radius'], area['name']))
        return min(found)[1] if found else None
