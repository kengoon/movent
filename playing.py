"""Plays a move, or several in a row, step by step: for the window, and for a GIF
or a video"""
import math

import editing
from areas import label
from partner import lines

WAIT = .5       # Seconds at the end, so you can see the last pose
BLEND = .15     # So long, he goes over to the next move, as in the game
STEP = 1 / 60
SLIDES = 8      # Pixels that a foot can slide, and nobody sees it


def impact(document, partner=None):
    """The second when it hits, or None. If there is another fighter, the move
    has to reach them. If not, it is the start of the red part."""
    hit = document.hit
    if not hit:
        return None
    if partner:
        result = partner.check()
        return result and result.time
    return hit['from']


class Playing:
    """
    name: of the move that plays now
    time: of this move
    way: how far the fighter has gone
    spots: where all bones are now
    hit: when this move hits, or None
    hits: if it has hit in the last step
    rounds: how often it was over
    """

    def __init__(self, document, partner=None):
        self.document, self.partner = document, partner
        self.name, self.hit = document.name, document.hit
        self.move = document.move()
        self.springs = editing.Springs()
        self.time = self.waited = self.way = self.rounds = 0
        self.spots = document.body.places(document.pose_at(0), self.springs)
        if partner:
            partner.start()
        self.impact = impact(document, partner)
        self.before = -1        # So it can hit in the first moment too
        self.hits = False

    @property
    def length(self):
        return self.document.length

    def shown(self, skin='default'):
        """The pictures that are seen now, see editing.is_seen"""
        if self.document.can_edit:
            return self.move.show_at(self.time)
        return self.document.character.shown(self.name, self.time, skin)

    def step(self, dt, early=0):
        """early: so many seconds before the hit, hits is already True"""
        document, time = self.document, self.time + dt
        if document.loop:
            time %= document.length
        elif time >= document.length:
            self.waited += dt
            time = document.length
            if self.waited > WAIT:
                time = self.waited = self.way = 0
        again = time < self.time
        self.rounds += again
        if self.partner:
            if again:
                self.way = 0        # So he comes as close as the first time
            self.partner.tick(time, dt)
        self.hits = self.passes(time, again, early)
        self.time = self.before = time
        pose = document.pose_at(time, self.move)
        if not self.waited:
            self.way += pose['travel'] * dt
        # Small steps, or the springs aren't exact
        steps = max(1, round(dt * 60))
        for _ in range(steps):
            self.spots = document.body.places(pose, self.springs, dt / steps)

    def passes(self, time, again, early):
        if self.impact is None:
            return False
        moment = max(self.impact - early, 0)
        if again:
            return moment > self.before or moment <= time
        return self.before < moment <= time


class Row(Playing):
    """
    Several moves, one after the other. It goes over from one to the next like
    SkeletonSystem.play in the game.

    names: of the moves. A loop is played once.
    soon: the next move begins right after the hit, and not at the end
    """

    def __init__(self, document, names, partner=None, soon=False):
        self.document, self.partner = document, partner
        self.pieces = [document.piece(name) for name in names]
        self.soon = soon
        body = document.body
        # Those he is holding, if a move hits with it
        self.weapons = {part.get('name', part['bone']) for part in body.parts
                        if part['bone'] == 'sword'}
        self.his = partner.areas() if partner else []
        self.rounds = 0
        self.begin()

    def begin(self):
        """From the start"""
        self.springs = editing.Springs()
        self.number = self.way = self.waited = 0
        self.results = {}       # What the moves have hit, by their number
        self.offset = None
        self.start(0)
        self.pose = self.move.pose_at(self.time)
        self.speed = [0] * len(self.pose)
        if self.partner:
            self.partner.start()
        self.place(0)
        self.hits = False

    def start(self, number):
        self.number = number
        self.name, self.move, self.hit = self.pieces[number]
        self.time = self.move.start if number else 0
        self.before = -1

    @property
    def length(self):
        return self.move.length

    @property
    def end(self):
        """When the next one begins"""
        if self.number + 1 < len(self.pieces) and self.soon and self.hit:
            return self.hit['to']
        if self.move.loop:
            return self.length + (self.move.start if self.number else 0)
        return self.length

    @property
    def seconds(self):
        """Of the whole row, without the wait at the end"""
        now, total = self.number, 0
        for i, piece in enumerate(self.pieces):
            self.number, (self.name, self.move, self.hit) = i, piece
            total += self.end - (self.move.start if i else 0)
        self.number, (self.name, self.move, self.hit) = now, self.pieces[now]
        return total

    def shown(self, skin='default'):
        if not self.document.can_edit:
            return self.document.character.shown(
                self.name, self.time % self.length if self.move.loop
                else self.time, skin)
        holds = bool(self.hit and self.hit['with'] == 'sword')
        return dict.fromkeys(self.weapons, holds) | self.move.show_at(
            self.time)

    def go_over(self):
        """Remembers how far the body is away from the next move. This fades
        away. See SkeletonSystem.start."""
        self.start(self.number + 1)
        first, later = (self.move.pose_at(self.time + more)
                        for more in (0, .004))
        self.offset = [a - b if i < 3 else editing.shortest(a - b)
                       for i, (a, b) in enumerate(zip(self.pose, first))]
        self.offset_speed = [
            old - (b - a) / .004
            for old, a, b in zip(self.speed, first, later)]
        self.offset_speed[2] = 0
        self.blend = 0

    def place(self, dt):
        x, y, travel, *angles = self.pose
        self.spots = self.document.body.places(
            {'x': x, 'y': y, 'travel': travel,
             'angles': dict(zip(self.document.body.bones, angles))},
            self.springs, dt)

    def step(self, dt, early=0):
        self.hits = False
        steps = max(1, math.ceil(dt / STEP - 1e-6))
        for _ in range(steps):
            self.small_step(dt / steps, early)

    def small_step(self, dt, early):
        self.time += dt
        if self.time >= self.end:
            if self.number + 1 < len(self.pieces):
                more = self.time - self.end
                self.go_over()
                self.time += more
            else:
                self.waited += dt
                self.time = self.end
                if self.waited > WAIT:
                    self.rounds += 1
                    self.begin()
                    return
        pose = self.move.pose_at(self.time)
        if self.offset:
            self.blend += dt
            if self.blend < BLEND:
                s = self.blend / BLEND
                fade = (2 * s - 3) * s * s + 1
                fast = ((s - 2) * s + 1) * s * BLEND
                pose = [value + fade * a + fast * b for value, a, b in zip(
                    pose, self.offset, self.offset_speed)]
            else:
                self.offset = None
        self.speed = [(b - a if i < 3 else editing.shortest(b - a)) / dt
                      for i, (a, b) in enumerate(zip(self.pose, pose))]
        self.pose = pose
        if not self.waited:
            self.way += pose[2] * dt
        before = self.spots
        self.place(dt)
        if self.partner:
            self.reach(before, dt)
        elif self.hit:
            moment = max(self.hit['from'] - early, 0)
            self.hits |= self.before < moment <= self.time
        self.before = self.time

    def reach(self, before, dt):
        """Does it touch the other one now?"""
        partner, hit = self.partner, self.hit
        his_before = partner.player.spots
        partner.go_on(dt)
        done = self.results.get(self.number)
        weapon = [area for area in self.document.areas
                  if hit and area['name'] == hit['with']]
        if not weapon or not self.his or done and done.gap < 0 or not (
                hit['from'] <= self.time <= hit['to'] + 1e-6):
            return
        both = [(lines(mine, weapon), lines(theirs, self.his, partner.place))
                for mine, theirs in ((before, his_before),
                                     (self.spots, partner.player.spots))]
        result = self.results[self.number] = partner.closest(
            *both, self.way, partner.player.way, weapon, self.his, done)
        if result.gap < 0:
            self.hits = True
            partner.take_hit(self.time)


def report(row):
    """Plays the row once, very fast, and says how it was: a few sentences"""
    body, found = row.document.body, []
    feet = [name for name in body.bones if name.startswith('foot')]
    number, seen = 0, None
    for _ in range(60 * 120):
        row.small_step(STEP, 0)
        if row.rounds or row.waited:
            break
        if row.number != number:
            # Both feet on the ground, but at another place: they slide
            a, b = row.pieces[number].name, row.name
            goal = row.move.pose_at(row.time)
            spots = body.places({
                'x': goal[0], 'y': goal[1],
                'angles': dict(zip(body.bones, goal[3:]))})
            low = min((spot[1] for spot in spots.values()), default=0)
            far = [(abs(spots[foot][0] - seen[foot][0]), foot)
                   for foot in feet if all(
                       one[foot][1] < low + 12 for one in (spots, seen))]
            far = max(far, default=(0, ''))
            found.append(f'{a} to {b}: ' + (
                f'the {label(far[1]).lower()} slides {far[0]:.0f} px.'
                if far[0] > SLIDES else 'fits well.'))
            number = row.number
        seen = row.spots
    if row.partner:
        for i, piece in enumerate(row.pieces):
            result = row.results.get(i)
            if piece.hit:
                found.append(f'{piece.name} ' + (
                    'has nothing to hit with.' if result is None
                    else 'hits.' if result.gap < 0
                    else f'misses by {max(round(result.gap), 1)} px.'))
    return found
