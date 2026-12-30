"""What a game needs to know about a character from Rigby2D: when a move hits,
and where the body can be touched.

It is saved in a file of its own next to the export, for example
fighter.extras.json. So a new export doesn't delete it, and the files of
Rigby2D are never written.
"""
import copy
import json

from areas import FIGHTER, MOST_AREAS, usual
from editing import Document, Piece
from kivent_skeleton.skeleton import Move


def suggest(character):
    """Touch areas to start with"""
    bones = {bone['name'] for bone in character.bones}
    areas = usual(bones)
    if len(areas) >= len(FIGHTER) / 2:
        return areas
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
        self.character = character
        self.file = character.file.with_name(f'{character.name}.extras.json')
        self.extras = self._read()
        super().__init__(body, character.file.parent)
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

    def piece(self, name):
        moves, hits = self.character.moves, self.extras['hits']
        return Piece(name, self.move() if name == self.name else Move(
            name, self.body.skeleton.bones, moves[name]), hits.get(name))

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
    def all_areas(self):
        return self.extras['areas']

    def hits_with(self):
        return {move: hit['with'] for move, hit in self.extras['hits'].items()}

    def places_for_areas(self):
        """The bones, without the small ones that only turn a picture"""
        return [name for name in self.body.bones
                if name in self.character.rig.bones]
