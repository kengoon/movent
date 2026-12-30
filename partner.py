"""Someone to hit. He stands in front of the fighter and looks at him, and you
see if a move reaches him. It is the same calculation as SkeletonSystem.touch,
so it is the same in the game.
"""
import json
import math
import re
from collections import namedtuple

import editing
from areas import label
from kivent_skeleton.skeleton import Move

FRAME = 1 / 60      # As in the game
BLEND = .12         # So long, he goes over from one move to the other
ALL, BODY = 'Everywhere', 'Head and body'
LIMBS = set('arm forearm elbow hand fist finger fingers leg thigh knee shin '
            'calf foot feet toe toes'.split())

# time: when it reaches him, or None. gap: how much is missing. area: which
# part of him, or the closest one. x, y: the place
Result = namedtuple('Result', 'time gap area x y')


def to_line(point, line):
    """The point on a line that is the closest one"""
    (x, y), (a, b, c, d) = point, line
    long = (c - a) ** 2 + (d - b) ** 2
    s = min(max(((x - a) * (c - a) + (y - b) * (d - b)) / long, 0), 1) if (
        long) else 0
    return a + s * (c - a), b + s * (d - b)


def between(one, two):
    """How far two lines are away from each other"""
    def side(line, x, y):
        a, b, c, d = line
        return (c - a) * (y - b) - (d - b) * (x - a)
    if (side(two, *one[:2]) * side(two, *one[2:]) < 0
            and side(one, *two[:2]) * side(one, *two[2:]) < 0):
        return 0
    return min(
        *(math.dist(end, to_line(end, two)) for end in (one[:2], one[2:])),
        *(math.dist(end, to_line(end, one)) for end in (two[:2], two[2:])))


def lines(spots, areas, place=lambda x, y: (x, y)):
    """Every touch area as a line: x, y, x, y"""
    found = []
    for area in areas:
        spot, y = spots[area['bone']], area.get('y', 0)
        found.append((*place(*editing.Body.point(spot, area['start'], y)),
                      *place(*editing.Body.point(spot, area['end'], y))))
    return found


class Player:
    """Plays a move, with the loose bones"""

    def __init__(self, body, move, time=0):
        self.body, self.move = body, move
        self.time, self.springs = time, editing.Springs()
        self.way = 0        # How far he has walked
        self.old, self.blend = None, 0      # The pose before this move
        self.pose = self.at(time)
        self.spots = body.places(self.pose, self.springs)

    def at(self, time):
        if self.move.loop:
            time %= self.move.length
        x, y, travel, *angles = self.move.pose_at(time)
        return {'x': x, 'y': y, 'travel': travel,
                'angles': dict(zip(self.body.bones, angles))}

    def play(self, move):
        self.old, self.blend = self.pose, 0
        self.move, self.time = move, move.start

    def update(self, dt):
        self.time += dt
        pose = self.at(self.time)
        if self.old:
            self.blend += dt / BLEND
            if self.blend >= 1:
                self.old = None
            else:
                pose = self.mix(self.old, pose, self.blend)
        self.pose = pose
        self.way += pose['travel'] * dt
        self.spots = self.body.places(pose, self.springs, dt)

    @staticmethod
    def mix(old, new, s):
        return {key: old[key] + (new[key] - old[key]) * s
                for key in ('x', 'y', 'travel')} | {'angles': {
                    name: angle + editing.shortest(
                        new['angles'][name] - angle) * s
                    for name, angle in old['angles'].items()}}


class Partner:
    """
    far: how far he is away
    does: the name of his move
    hurt: the name of the move that he plays when he is hit
    where: what counts: 'Everywhere', 'Head and body', or one area
    """

    def __init__(self, document, size=1):
        self.document, self.body = document, document.body
        self.far = round(150 * size)
        self.does, self.hurt = self.usual()
        self.where = ALL
        self.where = self.places()[0]
        self.key = self.result = self.stands = None
        self.player, self.hit_at = None, None

    def usual(self):
        """If the game has a move like hit_head, he plays it when he is hit"""
        names = self.document.names()
        does = 'stand' if 'stand' in names else names[0] if names else ''
        return does, next((n for n in names if n.startswith('hit')), does)

    def look(self):
        """Moves can be deleted, or have another name now"""
        names, usual = self.document.names(), self.usual()
        if self.does not in names:
            self.does = usual[0]
        if self.hurt not in names:
            self.hurt = usual[1]
        if self.where not in self.places():
            self.where = self.places()[0]

    def places(self):
        """What you can choose for where. The first one is the usual one."""
        names = [area['name'] for area in self.all_areas()]
        body = [name for name in names if not self.is_limb(name)]
        return ([BODY] if body and body != names else []) + [ALL] + [
            label(name) for name in names]

    @staticmethod
    def is_limb(name):
        return bool(LIMBS & set(re.findall('[a-z]+', name.lower())))

    def move(self, name):
        """One that can't be read is like standing still"""
        document = self.document
        try:
            if document.can_edit:
                data = json.loads((document.folder / f'{name}.json')
                                  .read_text('utf-8'))
            else:
                data = document.character.moves[name]
            return Move(name, self.body.skeleton.bones, data)
        except (OSError, ValueError, KeyError, TypeError):
            return Move('still', self.body.skeleton.bones,
                        {'poses': [self.body.full({}) | {'time': 0}]})

    def stamp(self, name):
        """Another one, if the move was saved again"""
        try:
            return (self.document.folder / f'{name}.json').stat().st_mtime
        except OSError:
            return 0

    def shown(self, time=None):
        """The parts that are seen, see editing.is_seen. time: as in at, or
        None for the one who plays."""
        if not self.document.can_edit:
            return self.document.character.shown(self.does)
        if time is None:
            return self.player.move.show_at(self.player.time)
        self.at(time)
        move = self.still.move
        return move.show_at(move.start + time)

    def at(self, time):
        """How he stands at this time, if nobody has hit him, and how far he
        has walked"""
        self.look()
        key = self.does, self.stamp(self.does), id(self.body)
        if key != self.stands:
            self.stands = key
            self.still = self.new_player()
        move = self.still.move
        return (self.body.places(self.still.at(move.start + time)),
                self.way_at(move, time, move.start))

    def new_player(self):
        """In the game, a move can begin in its middle"""
        move = self.move(self.does)
        return Player(self.body, move, move.start)

    def text(self):
        """What you want to know"""
        result = self.result
        if result is None:
            return 'Choose with what it hits'
        part = label(result.area).lower()
        if result.time is None:
            return f'Misses the {part} by {max(round(result.gap), 1)} px'
        return f'Hits the {part} after {result.time:.2f} s'

    def place(self, x, y, way=0):
        """He looks to the other side. way: how far he has walked"""
        return self.far - way - x, y

    def all_areas(self):
        """Where he can be hit. A sword isn't a part of him."""
        hidden = {part['bone'] for part in self.body.parts
                  if part.get('hidden')} - {
                      part['bone'] for part in self.body.parts
                      if not part.get('hidden')}
        return [area for area in self.document.areas
                if area['bone'] not in hidden]

    def areas(self):
        """Those that count now"""
        return [area for area in self.all_areas()
                if self.where in (ALL, label(area['name']))
                or self.where == BODY and not self.is_limb(area['name'])]

    def check(self):
        """Does the move reach him? None if it doesn't hit at all."""
        document = self.document
        hit = document.hit
        weapon = [area for area in document.areas
                  if hit and area['name'] == hit['with']]
        if not weapon:
            self.key = self.result = None
            return None
        self.look()
        key = json.dumps([document.data, hit, document.areas, self.far,
                          self.does, self.stamp(self.does), self.where])
        if key != self.key:
            self.key, self.result = key, self.calculate(hit, weapon)
        return self.result

    def calculate(self, hit, weapon):
        document = self.document
        move = document.move()
        one = Player(self.body, move)
        two = self.new_player()
        his, best = self.areas(), None
        if not his:
            return None
        length = min(hit['to'], document.length)

        def places():
            return (lines(one.spots, weapon),
                    lines(two.spots, his, self.place))
        now = places()
        while one.time < length - 1e-6:
            before = now
            one.update(FRAME)
            two.update(FRAME)
            now = places()
            if not hit['from'] <= one.time <= hit['to'] + 1e-6:
                continue
            best = self.closest(before, now, one.way, two.way, weapon, his,
                                best)
            if best.gap < 0:
                return best._replace(time=min(one.time, hit['to']))
        return best

    @staticmethod
    def closest(before, now, mine_way, his_way, weapon, his, best=None):
        """The closest place until now. before, now: the lines of the weapon
        and of him. Also on the way since the last picture, as the game does
        it."""
        for step in range(1, 5):
            (mine,), theirs = ([
                [a + (b - a) * step / 4 + way * (i % 2 == 0)
                 for i, (a, b) in enumerate(zip(old, new))]
                for old, new in zip(*both)] for both, way in zip(
                    zip(before, now), (mine_way, -his_way)))
            gap, i = min(
                (between(mine, line) - weapon[0]['radius'] - area['radius'], i)
                for i, (line, area) in enumerate(zip(theirs, his)))
            if best is None or gap < best.gap:
                best = Result(None, gap, his[i]['name'],
                              (mine[0] + mine[2]) / 2,
                              (mine[1] + mine[3]) / 2)
            if gap < 0:
                break
        return best

    @staticmethod
    def way_at(move, time, start=0):
        """How far someone has walked until then"""
        times = (start + (i + 1) * FRAME for i in range(round(time / FRAME)))
        return sum(move.pose_at(time % move.length if move.loop else time)[2]
                   for time in times) * FRAME

    # While it plays

    def start(self):
        self.check()
        self.hit_at, self.last = None, 0
        self.player = self.new_player()

    def tick(self, time, dt):
        """time: of the move of the fighter"""
        if time < self.last:    # It starts again
            self.hit_at, self.player.way = None, 0
            self.player.play(self.move(self.does))
        self.last = time
        hits = self.result and self.result.time
        if self.hit_at is None and hits is not None and hits <= time:
            self.hit_at = time
            self.player.play(self.move(self.hurt))
        steps = max(1, round(dt / FRAME))
        for _ in range(steps):
            self.player.update(dt / steps)

    # Several moves in a row, see playing.Row

    def go_on(self, dt):
        """After a hit, he does again what he did before"""
        player = self.player
        player.update(dt)
        if self.hit_at is not None and not player.move.loop and (
                player.time >= player.move.length):
            self.hit_at = None
            player.play(self.move(self.does))

    def take_hit(self, time):
        self.hit_at = time
        self.player.play(self.move(self.hurt))
