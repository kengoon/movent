"""The start of the editor: bones become a fighter, and she kicks"""
import math
import pathlib
import random
from functools import lru_cache

from kivy.graphics import (
    Color, Ellipse, Line, Mesh, PopMatrix, PushMatrix, Quad, Rectangle, Scale)
from kivy.graphics.texture import Texture
from kivy.metrics import dp
from kivy.utils import get_color_from_hex as color_of

import speaker
from kick import COLORS, HIT, SLAM, facing, lines, shapes
from widgets import Splash, theme

BLUE, ORANGE = (.22, .58, 1), (1, .6, .16)
SOUNDS = pathlib.Path(__file__).resolve().parent / 'sounds'
SHADOW = color_of(COLORS['shadow'])
SCENES = {
    'dark': {'sky': ['#c2552d', '#7a2f45', '#2c1c3b', '#12121f'],
             'sun': ['#ffb35c', '#ff6f3d'], 'glow': '#ff8a4a',
             'hills': ['#3f2038', '#231528', '#0b0b10'],
             'ink': '#fff6ea', 'muted': '#e8c9bd', 'spark': '#ffe2a8'},
    'light': {'sky': ['#ffd9b0', '#fbe6d2', '#e3ecf6', '#c6dbf1'],
              'sun': ['#ffffff', '#ffc583'], 'glow': '#ffffff',
              'hills': ['#d9b9a6', '#a98a86', '#2a2630'],
              'ink': '#231d26', 'muted': '#5b4c55', 'spark': '#ff8a2a'}}


@lru_cache(8)
def gradient(*colors):
    """A picture of a few pixels, from the lowest color to the highest. The
    window makes smooth steps between them."""
    texture = Texture.create(size=(1, len(colors)), colorfmt='rgba')
    texture.blit_buffer(bytes(
        round(n * 255) for color in colors for n in color_of(color)),
        colorfmt='rgba', bufferfmt='ubyte')
    texture.wrap = 'clamp_to_edge'
    return texture


@lru_cache(1)
def glow():
    """A round light that is weaker outside"""
    size, data = 64, bytearray()
    for y in range(size):
        for x in range(size):
            far = math.hypot(x - 31.5, y - 31.5) / 31.5
            data += bytes((255, 255, 255, round(
                255 * max(1 - far, 0) ** 2)))
    texture = Texture.create(size=(size, size), colorfmt='rgba')
    texture.blit_buffer(bytes(data), colorfmt='rgba', bufferfmt='ubyte')
    return texture


def fill(row):
    """Fills the space between the circles (x, y, r) of a row, in one go"""
    points, balls = [], [row[0], row[-1]]
    last = None
    for i, (x, y, r) in enumerate(row):
        (ax, ay, _), (bx, by, _) = row[max(i - 1, 0)], row[
            min(i + 1, len(row) - 1)]
        long = math.hypot(bx - ax, by - ay) or 1
        dx, dy = (bx - ax) / long, (by - ay) / long
        points += (x - dy * r, y + dx * r, 0, 0, x + dy * r, y - dx * r, 0, 0)
        # Where it bends, like at a knee, a ball makes it round
        if last and last[0] * dx + last[1] * dy < .985:
            balls += row[i - 1], row[i]
        last = dx, dy
    Mesh(vertices=points, indices=range(2 * len(row)), mode='triangle_strip')
    for x, y, r in balls:
        Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r), segments=28)


class KickSplash(Splash):
    title = 'Movent'
    text = 'Make your KivEnt fighters move'
    # The first one ends when the foot hits. sounds/make.py makes them.
    sounds = {HIT - .74: SOUNDS / 'rise.wav', HIT: SOUNDS / 'hit.wav'}

    def __init__(self, **kwargs):
        speaker.prepare()       # It loads the sounds
        super().__init__(**kwargs)
        dice = random.Random(7)     # Always the same
        # Direction, speed, size and life of the sparks of the kick
        self.sparks = [(dice.uniform(-1.3, 2.1), dice.uniform(60, 420),
                        dice.uniform(.8, 2.2), dice.uniform(.25, .6))
                       for _ in range(80)]
        # Place, speed and size of the dust in the light
        self.dust = [(dice.random(), dice.random(), dice.uniform(.03, .1),
                      dice.uniform(.8, 2)) for _ in range(26)]

    def draw_words(self):
        super().draw_words(color_of(self.scene['ink']),
                           color_of(self.scene['muted']))

    def draw_art(self):
        self.scene = SCENES[theme.mode]
        self.unit = self.height / 235
        # The kick shakes the picture, and also the foot that comes down
        shake = 0
        for start, strong in (HIT, 15), (SLAM, 5):
            after = self.time - start
            if after > 0:
                shake += dp(strong) * math.exp(-after * 13) * math.sin(
                    after * 75)
        self.zero = (self.x + self.width * .66 + shake,
                     self.y + self.height * .15 + shake * .6)
        # And the camera jumps to where she hits
        after = self.time - HIT
        near = 1 + (.11 * math.exp(-after * 7) if after >= 0 else 0)
        PushMatrix()
        Scale(near, near, 1, origin=self.target())
        self.draw_sky()
        self.draw_sun()
        self.draw_hills()
        if 0 <= after < .16:    # A flash behind her, so she stays black
            Color(1, .9, .72, .6 * (1 - after / .16) ** 2)
            Rectangle(pos=self.pos, size=self.size)
        self.draw_dust()
        self.draw_trail()
        self.draw_fighter()
        self.draw_hit()
        PopMatrix()

    def spot(self, point):
        return (self.zero[0] + point[0] * self.unit,
                self.zero[1] + point[1] * self.unit)

    def target(self):
        """Where her foot hits"""
        heel, toes = lines(HIT)['back_leg'][2:]
        x, y = self.spot([(m + n) / 2 for m, n in zip(heel, toes)])
        return x + 5 * self.unit, y

    def draw_sky(self):
        Color(1, 1, 1)
        Rectangle(pos=self.pos, size=self.size,
                  texture=gradient(*self.scene['sky']))
        for x, y, speed, r in self.dust:
            y = (y + speed * self.time) % 1
            Color(*color_of(self.scene['spark'])[:3], .5 * math.sin(
                math.pi * y))
            Ellipse(pos=(self.x + x * self.width, self.y + y * self.height),
                    size=(dp(r), dp(r)))

    def draw_sun(self):
        """It comes up behind her, and lights up when she hits"""
        up = self.since(0, .9)
        x, y = self.spot((0, 60 + 52 * up))
        flash = math.exp(-(self.time - HIT) * 6) if self.time > HIT else 0
        light = color_of(self.scene['glow'])[:3]
        for r, strong in (205, .5), (135, .45):
            r *= self.unit * (1 + .25 * flash)
            Color(*light, (strong + .4 * flash) * up)
            Rectangle(pos=(x - r, y - r), size=(2 * r, 2 * r),
                      texture=glow())
        r = 78 * self.unit
        Color(1, 1, 1)
        low, high = self.scene['sun'][::-1]
        Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r),
                texture=gradient(low, high))

    def draw_hills(self):
        """The nearer hills move more: that looks deep"""
        for i, color in enumerate(self.scene['hills'][:2]):
            Color(*color_of(color))
            points, count = [], 48
            move = (i + 1) * dp(9) * self.time
            for n in range(count + 1):
                x = self.width * n / count
                wave = (x + move) / self.width * math.tau
                high = self.height * (
                    .27 - .07 * i + (.05 - .012 * i) * math.sin(
                        wave * (1.1 + .5 * i) + 1 + 2 * i)
                    + .018 * math.sin(wave * (3.1 + i) + i))
                points += self.x + x, self.y, 0, 0
                points += self.x + x, self.y + high, 0, 0
            Mesh(vertices=points, indices=range(2 * count + 2),
                 mode='triangle_strip')
        Color(*color_of(self.scene['hills'][2]))
        Rectangle(pos=self.pos, size=(self.width, self.zero[1] - self.y))

    def draw_dust(self):
        """It flies up where her foot comes down, and where she turns"""
        dice = random.Random(3)
        light = color_of(self.scene['spark'])[:3]
        for start, middle, count in (.64, -8, 12), (SLAM, 86, 22):
            after = self.time - start
            for _ in range(count):
                way, high = dice.uniform(-1, 1), dice.uniform(.2, 1)
                size, life = dice.uniform(5, 12), dice.uniform(.3, .6)
                if not 0 < after < life:
                    continue
                part = after / life
                x, y = self.spot((
                    middle + way * 52 * (1 - (1 - part) ** 2),
                    2 + high * 17 * math.sin(part * 2.2)))
                r = size * (.5 + part) * self.unit
                Color(*light, .6 * (1 - part) ** 1.5)
                Rectangle(pos=(x - r, y - r), size=(2 * r, 2 * r),
                          texture=glow())

    def draw_trail(self):
        """The light behind the foot that kicks"""
        steps, long = 22, .2
        spark = color_of(self.scene['spark'])[:3]
        if not .6 < self.time < HIT + long:
            return
        last = None
        for i in range(steps + 1):
            time = min(max(self.time - long * (1 - i / steps), .6), HIT)
            leg = lines(time)['back_leg']
            edge = self.spot(leg[3]), self.spot(
                [a + (b - a) * .45 for a, b in zip(leg[2], leg[1])])
            if last:
                Color(*spark, .85 * (i / steps) ** 1.4)
                Quad(points=(*last[0], *last[1], *edge[1], *edge[0]))
            last = edge

    def draw_fighter(self):
        """First only her bones, and then the shadow grows around them"""
        found = {name: [self.spot(point) for point in points]
                 for name, points in lines(self.time).items()}
        grown = self.since(.12, .38)
        if grown:
            thick = self.unit * grown
            color = None
            for name, row in shapes(
                    lines(self.time), self.time, facing(self.time)):
                if name != color:
                    Color(*color_of(COLORS[name]))
                    color = name
                fill([(*self.spot(one), one[2] * thick) for one in row])
        for name, points in found.items():
            color = (ORANGE if name.startswith('back') else
                     BLUE if name.startswith('front') else (1, 1, 1))
            drawn = self.since(0, .3)
            # The bones grow out of the hip
            seen = [points[0]]
            for a, b in zip(points, points[1:]):
                seen.append([m + (n - m) * drawn for m, n in zip(a, b)])
            Color(*color, .22)
            Line(points=[n for point in seen for n in point], width=dp(3.4),
                 cap='round', joint='round')
            Color(*color)
            Line(points=[n for point in seen for n in point], width=dp(1.3),
                 cap='round', joint='round')
            for x, y in seen:
                r = dp(2.7)
                Color(*SHADOW)
                Ellipse(pos=(x - r - dp(1), y - r - dp(1)),
                        size=(2 * r + dp(2), 2 * r + dp(2)))
                Color(*color)
                Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r))

    def draw_hit(self):
        """A flash, a ring and sparks where the foot hits"""
        after = self.time - HIT
        if after < 0:
            return
        x, y = self.target()
        spark = color_of(self.scene['spark'])[:3]
        if after < .35:
            r = (52 + 200 * after) * self.unit
            Color(1, 1, 1, 1 - after / .35)
            Rectangle(pos=(x - r, y - r), size=(2 * r, 2 * r),
                      texture=glow())
        if after < .2:      # A star, big at once and then thin
            part = after / .2
            Color(1, .97, .88, 1 - part ** 2)
            for i in range(12):
                angle = i * math.tau / 12 + .2
                far = (74, 34, 52)[i % 3] * (.75 + .5 * part) * self.unit
                side = (6, 4, 5)[i % 3] * (1 - part) * self.unit
                dx, dy = math.cos(angle), math.sin(angle)
                near = 26 * part * self.unit
                Mesh(vertices=(
                    x + dx * near - dy * side, y + dy * near + dx * side, 0, 0,
                    x + dx * far, y + dy * far, 0, 0,
                    x + dx * near + dy * side, y + dy * near - dx * side, 0, 0
                    ), indices=(0, 1, 2), mode='triangles')
        for start, far, long, thick in (0, 150, .42, 4.5), (.06, 95, .4, 2):
            part = (after - start) / long
            if 0 < part < 1:    # Two waves in the air
                Color(*spark, (1 - part) ** 1.4)
                Line(circle=(x, y, (8 + far * (1 - (1 - part) ** 3))
                             * self.unit), width=dp(thick) * (1 - part) + .5)
        for angle, speed, size, life in self.sparks:
            if after > life:
                continue
            # They fly away, get slower, and fall
            far = speed * (1 - math.exp(-after * 5)) / 5 * self.unit * 1.7
            tail = max(far - speed * .055 * self.unit, 0)
            fall = 130 * after * after * self.unit
            Color(*spark, 1 - after / life)
            Line(points=(x + math.cos(angle) * tail,
                         y + math.sin(angle) * tail - fall * .8,
                         x + math.cos(angle) * far,
                         y + math.sin(angle) * far - fall),
                 width=dp(size) * .5, cap='round')
