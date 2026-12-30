"""The part of Movent that needs no window: the body, and a move."""
import copy
import json
import math
import pathlib
from collections import namedtuple

from areas import NAME, Areas
from kivent_skeleton.skeleton import Move, Skeleton

SIDES = 'front', 'back'
# If a limb is straight, it bends to this side
NATURAL = {'lower_arm': 1, 'shin': -1}


def shortest(angle):
    """The same angle, between -180 and 180"""
    return (angle + 180) % 360 - 180


def turn_to(x, y):
    return math.degrees(math.atan2(y, x))


def keep(file):
    """Copies a file into the folder backup next to it"""
    old, folder = file.read_bytes(), file.parent / 'backup'
    folder.mkdir(exist_ok=True)
    number = 1
    while True:
        copied = folder / (file.name if number == 1
                           else f'{file.stem}_{number}{file.suffix}')
        if not copied.exists():
            copied.write_bytes(old)
            return
        if copied.read_bytes() == old:
            return
        number += 1


def _way(far, speed, *times):
    return [(s, far(s), speed(s)) for s in times]


# How he goes from one pose to the next. For each pose in between: when it is,
# how far he is then (both from 0 to 1), and how fast he is compared to an even
# way.
WAYS = {
    'slow_start': _way(lambda s: s ** 2, lambda s: 2 * s, .2, .4, .6, .8),
    'slow_end': _way(lambda s: 1 - (1 - s) ** 2, lambda s: 2 * (1 - s),
                     .2, .4, .6, .8),
    # He nearly waits, and then it bursts out of him
    'explode': _way(lambda s: s ** 4, lambda s: 4 * s ** 3,
                    .3, .5, .65, .78, .9)}


def is_seen(part, shown=None, has_sword=False):
    """shown: a set with the names of all parts that are seen, or a dict with
    those that are different now: {'hand_front': False}"""
    name = part.get('name', part['bone'])
    if isinstance(shown, dict):
        if name in shown:
            return shown[name]
    elif shown is not None:
        return name in shown
    return not part.get('hidden') or has_sword and part['bone'] == 'sword'


def other_side(name):
    """'foot_back' is 'foot_front', and the other way round"""
    for one, other in SIDES, SIDES[::-1]:
        if name.endswith(f'_{one}'):
            return name.removesuffix(one) + other
    return name


class Body:
    """The skeleton. A pose is a dict with x, y, travel and angles."""

    def __init__(self, data):
        """data is a dict, or the file with the bones"""
        if not isinstance(data, dict):
            data = json.loads(pathlib.Path(data).read_text('utf-8'))
        self.data = data
        self.skeleton = Skeleton('editor', self.data)
        self.bones = {bone['name']: bone for bone in self.data['bones']}
        self.parts = self.data['parts']

    def full(self, pose):
        """A pose in which every bone has an angle"""
        angles = pose.get('angles', {})
        return {'x': pose.get('x', 0), 'y': pose.get('y', 0),
                'travel': pose.get('travel', 0),
                'angles': {name: angles.get(name, 0) for name in self.bones}}

    def places(self, pose, springs=None, dt=0):
        """Where every bone is: x, y, and its angle, seen from the ground"""
        spots = {}
        for name, bone in self.bones.items():
            x, y = bone['x'], bone['y']
            angle = bone['angle'] + pose['angles'][name]
            if bone['parent'] is None:
                x, y = x + pose['x'], y + pose['y']
            else:
                x, y = self.point(spots[bone['parent']], x, y)
                angle += spots[bone['parent']][2]
            if springs is not None and 'follow' in bone:
                angle = springs.move(name, bone, angle, dt)
            spots[name] = x, y, angle
        return spots

    @staticmethod
    def point(spot, x, y=0):
        """A point on a bone, seen from the ground"""
        left, bottom, angle = spot
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return left + c * x - s * y, bottom + s * x + c * y

    @staticmethod
    def local(spot, x, y):
        """The other way round: a point on the ground, seen from the bone"""
        left, bottom, angle = spot
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        x, y = x - left, y - bottom
        return c * x + s * y, c * y - s * x

    def turn(self, pose, name, angle):
        """Turns a bone, so that it has this angle seen from the ground"""
        bone = self.bones[name]
        above = self.places(pose)[bone['parent']][2] if bone['parent'] else 0
        pose['angles'][name] = shortest(angle - above - bone['angle'])

    def aim(self, pose, name, x, y):
        """Turns a bone, so that it points there"""
        left, bottom, _ = self.places(pose)[name]
        self.turn(pose, name, turn_to(x - left, y - bottom))

    def reach(self, pose, limb, side, x, y):
        """Bends an arm or a leg, so that the hand or the foot is there. If it
        is too far away, the limb is stretched out."""
        upper, lower, end = (f'{name}_{side}' for name in {
            'arm': ('upper_arm', 'lower_arm', 'hand'),
            'leg': ('thigh', 'shin', 'foot')}[limb])
        spots = self.places(pose)
        left, bottom, _ = spots[upper]
        a, b = self.bones[lower]['x'], self.bones[end]['x']
        far = math.hypot(x - left, y - bottom)
        far = min(max(far, abs(a - b) + 1), a + b - .5)
        bend = shortest(pose['angles'][lower])
        if abs(bend) < 3:
            bend = NATURAL[lower.removesuffix(f'_{side}')]
        bend = math.copysign(1, bend)
        corner = math.degrees(math.acos(
            (a * a + far * far - b * b) / (2 * a * far)))
        knee = math.degrees(math.acos((a * a + b * b - far * far)
                                      / (2 * a * b)))
        angle = turn_to(x - left, y - bottom) - bend * corner
        self.turn(pose, upper, angle)
        self.turn(pose, lower, angle + bend * (180 - knee))
        # The hand or the foot itself doesn't turn
        self.turn(pose, end, spots[end][2])

    def with_feet(self, pose, change):
        """Does something, and puts the feet back to where they were"""
        before = self.places(pose)
        change()
        for side in SIDES:
            x, y, angle = before[f'foot_{side}']
            self.reach(pose, 'leg', side, x, y)
            self.turn(pose, f'foot_{side}', angle)

    def same(self, pose, what, bone, old, new, feet=False):
        """Something was changed from old to new. This makes the same change in
        another pose. what: as in HANDLES, or 'shoulders', 'hips', 'travel'"""
        def change():
            if what == 'body':
                for key in 'x', 'y':
                    pose[key] += new[key] - old[key]
            elif what == 'travel':
                pose[what] += new[what] - old[what]
            elif what in ('shoulders', 'hips'):
                self.twist(pose, what, self.twist(pose, what) + self.twist(
                    new, what) - self.twist(old, what))
            else:
                pose['angles'][bone] = shortest(
                    pose['angles'][bone] + new['angles'][bone]
                    - old['angles'][bone])
        if what in ('arm', 'leg'):
            # The hand or the foot goes the same way
            (x, y, _), a, b = (self.places(one)[bone]
                               for one in (pose, old, new))
            self.reach(pose, what, bone.rsplit('_', 1)[1],
                       x + b[0] - a[0], y + b[1] - a[1])
        elif feet and what in ('body', 'waist', 'hips'):
            self.with_feet(pose, change)
        else:
            change()

    def swap(self, pose):
        """The front side does what the back side did, and the other way
        round. Bones that are there only once, such as a sword, stay."""
        old = dict(pose['angles'])
        for name, bone in self.bones.items():
            other = self.bones.get(other_side(name), bone)
            # The two sides can be built differently
            more = other['angle'] - bone['angle']
            angle = old[other['name']]
            pose['angles'][name] = shortest(angle + more) if more else angle

    def twist(self, pose, what, value=None):
        """How far the shoulders or the hips are turned. With a value, it turns
        them."""
        name = {'shoulders': 'shoulder', 'hips': 'pelvis'}[what]
        sign = {'shoulders': 1, 'hips': -1}[what]
        angles = pose['angles']
        if value is not None:
            angles[f'{name}_back'] = sign * value
            angles[f'{name}_front'] = -sign * value
        return sign * (angles[f'{name}_back'] - angles[f'{name}_front']) / 2


    # Pictures that can change

    def names(self):
        """The names of all parts"""
        return {part.get('name', part['bone']) for part in self.parts}

    def known(self, show):
        """Without the names that don't exist any more. If one of them was
        shown instead of the usual picture, the usual one is there again."""
        names = self.names()
        left = {name: bool(seen) for name, seen in show.items()
                if name in names}
        if len(left) < len(show):
            for choices in self.choices().values():
                places = {name for wanted in choices.values()
                          for name in wanted}
                if len(places) > 1 and not any(map(left.get, places)):
                    left = {name: seen for name, seen in left.items()
                            if name not in places}
        return left

    def choices(self):
        """What a pose can show. For every place, all that you can choose
        there: {'hand_front': {'': {}, 'open': {'hand_front': False,
        'open_hand_front': True}}}. The first one is the usual look."""
        found = {}
        for part in self.parts:
            name, usual = part.get('name', part['bone']), part.get('instead')
            if usual:
                found.setdefault(usual, []).append(name)
            elif part.get('hidden') and '/' not in name.replace(
                    '/default/', ''):
                found.setdefault(name, [])
        result = {}
        for place, others in found.items():
            result[place] = {'': {}}
            if not others:
                result[place] |= {'show': {place: True},
                                  'hide': {place: False}}
            for name in others:
                result[place][name.removesuffix(f'_{place}')] = {
                    place: False} | {one: one == name for one in others}
        return result


class Springs:
    """The loose bones, exactly as in the game"""

    def __init__(self):
        self.angles, self.speeds = {}, {}

    def move(self, name, bone, angle, dt):
        if name in self.angles and dt > 0:
            pull = (2 * math.pi * bone['follow']) ** 2
            brake = 4 * math.pi * bone['follow'] * bone.get('calm', .6)
            behind = shortest(angle - self.angles[name])
            speed = self.speeds[name]
            speed += dt * (pull * behind - brake * speed)
            self.speeds[name] = speed
            angle -= min(max(behind - dt * speed, -45), 45)
        else:
            self.speeds[name] = 0
        self.angles[name] = angle
        return angle


# A move that is played: its name, the move of the game, and when it hits
Piece = namedtuple('Piece', 'name move hit')
LOOK = 'x', 'y', 'width', 'height'      # Of a picture on its bone


class Document(Areas):
    """A move that is edited, with undo. The touch areas belong to all moves.
    """
    can_edit = True

    def __init__(self, body, folder, file=None):
        """folder: the moves. file: the one with the bones, or None if the
        touch areas are never saved"""
        self.body, self.folder = body, pathlib.Path(folder)
        self.bones_file = file
        self.saved_areas = copy.deepcopy(self.all_areas)
        self.saved_looks = self.looks
        self.name = None
        self.data = None
        self.undos, self.redos = [], []
        self.saved = None

    # Files

    def names(self):
        return sorted(file.stem for file in self.folder.glob('*.json'))

    def open(self, name):
        self._start(name, self._read_move(name))
        self.saved = json.dumps([self.data, self.saved_areas,
                                 self.saved_looks])

    def _read_move(self, name):
        """Reads the file of a move. If it is broken, it says so, and the move
        that is open stays open."""
        try:
            data = json.loads(
                (self.folder / f'{name}.json').read_text('utf-8'))
            for pose in data['poses']:
                self.body.full(pose)
            Move(name, self.body.skeleton.bones, data)
        except KeyError as error:
            raise ValueError(f'{name}.json is broken: {error} is missing'
                             ) from None
        except (ValueError, TypeError, AttributeError, IndexError) as error:
            raise ValueError(f'{name}.json is broken: {error}') from None
        return data

    def new(self, name):
        """A new move starts and ends as he stands"""
        self.check_name(name)
        first = self._read_move('stand')['poses'][0] if (
            self.folder / 'stand.json').exists() else self.body.full({})
        self._start(name, {'loop': False, 'poses': [
            self.body.full(first) | {'time': time} for time in (0, .6)]})

    def _start(self, name, data):
        self.name = name
        travel = data.pop('travel', 0)
        # Movent makes the poses in between again when they are needed
        data['poses'] = [
            {'time': pose['time']}
            | self.body.full({'travel': travel} | pose)
            | ({'way': pose['way']} if pose.get('way') in WAYS else {})
            | self.known(pose)
            for pose in data['poses'] if not pose.get('between')]
        self.data = data
        self.undos, self.redos, self.saved = [], [], None
        self.put_areas(self.saved_areas)
        self.put_looks(self.saved_looks)

    def check_name(self, name):
        if not NAME.fullmatch(name):
            raise ValueError('Use small letters, numbers and _ in the name, '
                             'for example jump_kick')
        if (self.folder / f'{name}.json').exists():
            raise ValueError(f'There already is a move {name}')

    def rename(self, name):
        """The file gets another name. What isn't saved yet stays like that."""
        self.check_name(name)
        file = self.folder / f'{self.name}.json'
        if file.exists():
            file.rename(self.folder / f'{name}.json')
        self.name = name

    def delete(self):
        """Takes the move away. A copy goes to moves/backup. Then another move
        has to be opened."""
        others = [name for name in self.names() if name != self.name]
        if not others:
            raise ValueError('This is the only move. A character needs one.')
        file = self.folder / f'{self.name}.json'
        if file.exists():
            keep(file)
            file.unlink()

    # Work that isn't saved yet, see drafts.py

    @property
    def draft_name(self):
        return self.name

    def restore(self, name, text):
        """Brings back work that wasn't saved"""
        data, areas, looks = json.loads(text), None, {}
        if isinstance(data, list):      # Before, it was only the move
            data, areas, *more = data
            looks = more[0] if more else {}
            for x, y, w, h in looks.values():
                x + y + w + h
            for area in areas:
                area['name'], area['start'], area['end'], area['radius']
                self.body.bones[area['bone']]
        Move(name, self.body.skeleton.bones, data)      # Does it fit?
        for pose in data['poses']:
            pose['angles'].keys(), pose['travel']
        if name in self.names():
            self.open(name)
            self.remember()     # Undo goes back to what is saved
        else:
            self.name, self.saved = name, None
            self.undos, self.redos = [], []
        self.data = data
        self.put_looks(looks)
        if areas is not None:
            self.put_areas(areas)

    def save(self):
        """Saves it. The first time, the original goes into the folder backup.
        """
        bones_too, move_too = self.bones_changed, self.move_changed
        if bones_too:
            self._save_bones()
        if move_too or not bones_too:
            self._save_move()
        self.saved = self._copy()

    def _save_move(self):
        data = copy.deepcopy(self.written(self.data))
        self.move()     # It complains if something is wrong
        speeds = {round(pose['travel'], 1) for pose in data['poses']}
        for pose in data['poses']:
            for key in ('x', 'y'):
                pose[key] = round(pose[key], 2)
            pose['time'] = round(pose['time'], 4)
            pose['travel'] = round(pose['travel'], 1)
            pose['angles'] = {name: round(angle, 2)
                              for name, angle in pose['angles'].items()}
            if len(speeds) == 1:
                del pose['travel']
        if len(speeds) == 1 and speeds != {0}:
            data['travel'] = speeds.pop()
        # A script that makes moves can leave it alone then
        data['edited'] = True
        self._write(self.folder / f'{self.name}.json', data)

    def _save_bones(self):
        """Only the touch areas, and the size and place of pictures, in the
        file with the bones. Everything else stays as it is there now."""
        if self.bones_file is None:
            raise ValueError('There is no file for the touch areas')
        data = json.loads(self.bones_file.read_text('utf-8'))
        if self.areas_changed:
            data['areas'] = copy.deepcopy(self.all_areas)
        self._put(data['parts'], self.looks)
        try:
            Skeleton('editor', data)        # Does the game take them?
        except KeyError as error:
            raise ValueError(f'{self.bones_file.name} is different now: '
                             f'{error} is missing') from None
        self._write(self.bones_file, data)
        self.saved_areas = copy.deepcopy(self.all_areas)
        self.saved_looks = self.looks

    @staticmethod
    def _write(file, data):
        if file.exists():
            old = file.parent / 'backup' / file.name
            if not old.exists():
                old.parent.mkdir(exist_ok=True)
                old.write_bytes(file.read_bytes())
        # If something goes wrong in between, the old file is still there
        new = file.with_suffix('.new')
        new.write_text(json.dumps(data, indent=1), 'utf-8')
        new.replace(file)

    @property
    def changed(self):
        return self.data is not None and self.saved != self._copy()

    @property
    def areas_changed(self):
        return self.all_areas != self.saved_areas

    @property
    def bones_changed(self):
        return self.areas_changed or self.looks != self.saved_looks

    @property
    def move_changed(self):
        return self.saved is None or (
            json.loads(self.saved)[0] != json.loads(json.dumps(self.data)))

    # Undo

    def _copy(self):
        return json.dumps([self.data, self.all_areas, self.looks])

    def _load(self, text):
        self.data, areas, looks = json.loads(text)
        for pose in self.poses:     # A picture can be deleted since then
            show = self.known(pose)
            pose.pop('show', None)
            pose.update(show)
        self.put_areas(areas)
        self.put_looks(looks)

    def remember(self):
        """Call this before every change"""
        now = self._copy()
        if not self.undos or self.undos[-1] != now:
            self.undos.append(now)
            del self.undos[:-200]
        self.redos.clear()

    def undo(self):
        self._step(self.undos, self.redos)

    def redo(self):
        self._step(self.redos, self.undos)

    def _step(self, source, target):
        now = self._copy()
        while source:
            other = source.pop()
            if other != now:
                target.append(now)
                self._load(other)
                return

    # Poses

    @property
    def poses(self):
        return self.data['poses']

    @property
    def loop(self):
        return self.data.get('loop', False)

    @property
    def length(self):
        return self.data['length'] if self.loop else self.poses[-1]['time']

    def move(self, data=None):
        """The same calculation as in the game"""
        return Move(self.name, self.body.skeleton.bones,
                    self.written(data or self.data))

    def piece(self, name):
        """One of the moves, to play several in a row. The open one is taken
        as it is now, also if it isn't saved."""
        data = self.data if name == self.name else self._read_move(name)
        return Piece(name, self.move() if name == self.name else Move(
            name, self.body.skeleton.bones, data), data.get('hit'))

    # Pictures that change

    def known(self, pose):
        """What this pose shows, without pictures that don't exist"""
        show = self.body.known(pose.get('show') or {})
        return {'show': show} if show else {}

    def show_at(self, time):
        """What the move shows and hides at this time"""
        before = [pose for pose in self.poses if pose['time'] <= time + .004]
        return (before or self.poses)[-1 if before else 0].get('show', {})

    def picture(self, i, place):
        """What a pose shows at a place, see Body.choices"""
        show, choices = self.poses[i].get('show', {}), self.body.choices()
        return next((name for name, wanted in choices[place].items() if name
                     and all(show.get(one) == seen
                             for one, seen in wanted.items())), '')

    def set_picture(self, i, place, name):
        choices = self.body.choices()[place]
        show = dict(self.poses[i].get('show', {}))
        for wanted in choices.values():
            for one in wanted:
                show.pop(one, None)
        show |= choices[name]
        self.poses[i].pop('show', None)
        if show:
            self.poses[i]['show'] = show

    @property
    def looks(self):
        """Place and size of the pictures that are shown instead of others"""
        return {part['name']: [part[key] for key in LOOK]
                for part in self.body.parts if 'instead' in part}

    def looks_changed(self):
        """There is a new picture in the files, or one less"""
        now = self.looks
        self.saved_looks = {name: self.saved_looks.get(name, look)
                            for name, look in now.items()}
        for pose in self.poses:
            show = self.known(pose)
            pose.pop('show', None)
            pose.update(show)
        if self.saved is not None:
            data, areas, _ = json.loads(self.saved)
            for pose in data['poses']:
                show = self.known(pose)
                pose.pop('show', None)
                pose.update(show)
            self.saved = json.dumps([data, areas, self.saved_looks])

    @staticmethod
    def _put(parts, looks):
        for part in parts:
            if part.get('name') in looks and 'instead' in part:
                part.update(zip(LOOK, looks[part['name']]))

    def put_looks(self, looks):
        self._put(self.body.parts, looks)

    def set_look(self, name, wide=None, x=None, y=None):
        """Makes a picture bigger or smaller, or moves it: x is where it
        begins on the bone, y its middle. The one on the other side does the
        same."""
        image = next(part['image'] for part in self.body.parts
                     if part.get('name') == name)
        for part in self.body.parts:
            if part['image'] != image or 'instead' not in part:
                continue
            begin = part['x'] - part['width'] / 2 if x is None else x
            if wide is not None:
                part['height'] = round(
                    part['height'] * wide / part['width'], 2)
                part['width'] = round(wide, 2)
            if y is not None:
                part['y'] = round(y, 2)
            part['x'] = round(begin + part['width'] / 2, 2)

    # The speed between two poses

    def legs(self, data=None):
        """Every pose together with the next one. In a loop, the first one
        comes after the last one."""
        data = data or self.data
        poses = data['poses']
        after = poses[1:]
        if data.get('loop'):
            after = after + [poses[0] | {'time': data['length']}]
        return list(zip(poses, after))

    def leg_at(self, time):
        """Index of the pose where the way at this time begins. None after
        the last one."""
        return next((i for i, (a, b) in enumerate(self.legs())
                     if a['time'] - .004 <= time < b['time'] - .004), None)

    def way(self, i):
        return self.poses[i].get('way')

    def set_way(self, i, way):
        """How he goes from this pose to the next one: a name in WAYS, or
        None for even"""
        if way is None:
            self.poses[i].pop('way', None)
        else:
            WAYS[way]
            self.poses[i]['way'] = way

    def written(self, data):
        """What the game gets. It only knows poses, so a way becomes a few
        poses in between."""
        if not any('way' in pose for pose in data['poses']):
            return data
        poses = []
        for a, b in self.legs(data):
            poses.append(a)
            for s, far, speed in WAYS.get(a.get('way'), ()):
                def mix(old, new):
                    return old + (new - old) * far
                poses.append({
                    'time': a['time'] + (b['time'] - a['time']) * s,
                    'between': True,
                    **({'show': a['show']} if 'show' in a else {}),
                    'x': mix(a['x'], b['x']), 'y': mix(a['y'], b['y']),
                    # If the legs are faster, the ground is faster too
                    'travel': mix(a['travel'], b['travel']) * speed,
                    'angles': {
                        name: angle + shortest(b['angles'][name] - angle) * far
                        for name, angle in a['angles'].items()}})
        if not data.get('loop'):
            poses.append(data['poses'][-1])
        return data | {'poses': poses}

    def pose_at(self, time, move=None):
        values = (move or self.move()).pose_at(time)
        x, y, travel, *angles = values
        return {'x': x, 'y': y, 'travel': travel, 'angles': {
            name: shortest(angle)
            for name, angle in zip(self.body.bones, angles)}}

    def pose_near(self, time, near=.004):
        """Index of the pose at this time, or None"""
        for i, pose in enumerate(self.poses):
            if abs(pose['time'] - time) <= near:
                return i
        return None

    def add_pose(self, time):
        """A new pose that looks like the move at this time"""
        i = self.pose_near(time)
        if i is not None:
            return i
        if not 0 < time:
            raise ValueError('A move starts at 0')
        pose = {'time': round(time, 4)} | self.pose_at(time)
        if self.show_at(time):
            pose['show'] = dict(self.show_at(time))
        if self.loop and time >= self.length:
            raise ValueError('This is after the end')
        self.poses.append(pose)
        self.poses.sort(key=lambda pose: pose['time'])
        return self.poses.index(pose)

    def delete_pose(self, i):
        if i == 0:
            raise ValueError('The first pose has to stay')
        if len(self.poses) <= (1 if self.loop else 2):
            raise ValueError('A move needs a first and a last pose')
        del self.poses[i]
        self._keep_hit()

    def delete_poses(self, numbers):
        if 0 in numbers:
            raise ValueError('The first pose has to stay')
        if len(self.poses) - len(numbers) < (1 if self.loop else 2):
            raise ValueError('A move needs a first and a last pose')
        for i in sorted(numbers, reverse=True):
            del self.poses[i]
        self._keep_hit()

    def set_times(self, numbers, i, time):
        """Moves several poses together, so that pose i comes to this time.
        They don't go past the others, and the first one stays."""
        moving = {j for j in numbers if j}
        if i not in moving:
            return
        times = [pose['time'] for pose in self.poses]
        last = self.length - .01 if self.loop else 20
        least = max(times[j - 1] + .01 - times[j]
                    for j in moving if j - 1 not in moving)
        most = min(times[j + 1] - .01 - times[j] if j + 1 < len(times)
                   else last - times[j]
                   for j in moving if j + 1 not in moving)
        more = round(max(least, min(most, time - times[i])), 4)
        for j in moving:
            self.poses[j]['time'] = round(times[j] + more, 4)
        self._keep_hit()

    def set_time(self, i, time):
        """Moves a pose in time, but not past the ones next to it"""
        if i == 0:
            return
        least = self.poses[i - 1]['time'] + .01
        if i + 1 < len(self.poses):
            most = self.poses[i + 1]['time'] - .01
        else:
            most = self.length - .01 if self.loop else 20
        self.poses[i]['time'] = round(max(least, min(most, time)), 4)
        self._keep_hit()

    def set_end(self, time):
        """When a loop starts again"""
        self.data['length'] = round(
            min(max(time, self.poses[-1]['time'] + .01), 20), 4)
        self._keep_hit()

    def set_loop(self, loop):
        if loop == self.loop:
            return
        if loop:
            # The last pose is the first one again, so it isn't needed
            self.data['length'] = self.length
            if len(self.poses) > 1:
                del self.poses[-1]
        else:
            last = copy.deepcopy(self.poses[0]) | {'time': self.length}
            last.pop('way', None)
            self.poses.append(last)
            self.data.pop('length')
            self.data.pop('start', None)
        self.data['loop'] = loop

    def stretch(self, length):
        """Makes the whole move slower or faster. The way stays the same."""
        if not .05 <= length <= 20:
            raise ValueError('Use a time from 0.05 to 20 seconds')
        slower = length / self.length
        if 'behind' in self.data:
            # The video still fits to the poses
            self.data['behind']['speed'] /= slower
        for pose in self.poses:
            pose['time'] = round(pose['time'] * slower, 4)
            pose['travel'] /= slower
        for place, keys in ((self.data, ('length', 'start')),
                            (self.data.get('hit', {}), ('from', 'to'))):
            for key in keys:
                if key in place:
                    place[key] = round(place[key] * slower, 4)

    def _error(self, i, now):
        """How much a pose is different, 1 is just too much"""
        pose = self.poses[i]
        return max(abs(pose['x'] - now['x']) / 2.5,
                   abs(pose['y'] - now['y']) / 2.5,
                   abs(pose['travel'] - now['travel']) / 40,
                   max(abs(shortest(angle - now['angles'][name])) / 5
                       for name, angle in pose['angles'].items()))

    def fewer(self):
        """Keeps only the poses that matter, so that it looks almost the same.
        """
        every = self.poses
        last = len(every) - 1
        keep = {0} if self.loop else {0, last}
        # Where you have chosen a speed, both poses stay
        keep |= {j for i in range(last + 1) if self.way(i)
                 for j in (i, i + 1) if j <= last}
        # And where a picture changes
        keep |= {i for i in range(1, last + 1)
                 if every[i].get('show') != every[i - 1].get('show')}
        while True:
            data = self.data | {'poses': [every[i] for i in sorted(keep)]}
            move = self.move(data)
            errors = [(self._error(i, self.pose_at(every[i]['time'], move)), i)
                      for i in range(last + 1) if i not in keep]
            if not errors or max(errors)[0] <= 1:
                break
            keep.add(max(errors)[1])
        self.data['poses'] = data['poses']

    def swap_pose(self, i):
        pose, names = self.poses[i], self.body.names()
        self.body.swap(pose)
        if 'show' in pose:
            pose['show'] = {
                other_side(name) if other_side(name) in names else name: seen
                for name, seen in pose['show'].items()}

    def swap(self):
        """The whole move, and what it hits with. If it begins or ends like
        'stand', this stays: in the game, it comes from there, and the legs
        would jump. Returns if something stayed."""
        hit = self.hit
        if hit and hit['with'] == 'sword':
            raise ValueError('The sword is always in the front hand, so a '
                             'move with the sword can not be swapped')
        stays = [i for i in {0, len(self.poses) - 1}
                 if self._is_stand(self.poses[i])]
        for i in range(len(self.poses)):
            if i not in stays:
                self.swap_pose(i)
        if hit and other_side(hit['with']) in [
                area['name'] for area in self.areas]:
            hit['with'] = other_side(hit['with'])
        return bool(stays)

    def _is_stand(self, pose):
        if self.name == 'stand' or self.loop:
            return False
        try:
            stand = self._read_move('stand')['poses'][0]
        except (OSError, ValueError):
            return False
        angles = self.body.full(stand)['angles']
        return all(abs(shortest(angle - pose['angles'][name])) < 3
                   for name, angle in angles.items()
                   if other_side(name) in angles and other_side(name) != name)

    # When it hits

    @property
    def hit(self):
        return self.data.get('hit')

    def _put_hit(self, hit):
        if hit is None:
            self.data.pop('hit', None)
        else:
            self.data['hit'] = hit

    def set_hit(self, limb, power, time=0):
        """limb is None, or for example 'foot_back'"""
        if limb is None:
            self._put_hit(None)
            return
        hit = self.hit or {'from': time - .05, 'to': time + .05}
        self._put_hit(hit | {'with': limb, 'power': power})
        self._keep_hit()

    def move_hit(self, end, time):
        """end is 'from' or 'to'"""
        hit = self.hit
        if end == 'from':
            hit['from'] = min(time, hit['to'] - .02)
        else:
            hit['to'] = max(time, hit['from'] + .02)
        self._keep_hit()

    def _keep_hit(self):
        """The hit has to be inside of the move"""
        hit = self.hit
        if hit:
            hit['to'] = round(min(max(hit['to'], .02), self.length), 4)
            hit['from'] = round(
                max(min(hit['from'], hit['to'] - .02), 0), 4)

    # Touch areas

    @property
    def all_areas(self):
        return self.body.data.setdefault('areas', [])

    def put_areas(self, areas):
        self.all_areas[:] = copy.deepcopy(areas)

    def hits_with(self):
        """What every move hits with, also those that aren't open"""
        found = {}
        for name in self.names():
            try:
                hit = self._read_move(name).get('hit')
            except (OSError, ValueError):
                continue
            if hit:
                found[name] = hit.get('with')
        found.pop(self.name, None)
        return found | ({self.name: self.hit['with']} if self.hit else {})
