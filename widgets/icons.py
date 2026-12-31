"""
Icons that are only lines, so they need no pictures and are always sharp.

Every icon is a list of shapes on a field of 24 x 24, from the lower left:

    ('line', x1, y1, x2, y2, ...)
    ('fill', x1, y1, x2, y2, ...)       a shape without holes or dents
    ('circle', x, y, radius)
    ('dot', x, y, radius)
    ('arc', x, y, radius, from, to)     degrees with the clock, 0 is above
"""
import math

from kivy.graphics import Color, Ellipse, Line, Mesh
from kivy.metrics import dp

ICONS = {
    'play': [('fill', 8, 5, 8, 19, 19, 12)],
    'pause': [('fill', 7, 5, 7, 19, 10.5, 19, 10.5, 5),
              ('fill', 13.5, 5, 13.5, 19, 17, 19, 17, 5)],
    'first': [('line', 6, 6, 6, 18), ('fill', 18, 6, 18, 18, 9, 12)],
    'last': [('line', 18, 6, 18, 18), ('fill', 6, 6, 6, 18, 15, 12)],
    'left': [('line', 14.5, 6, 8.5, 12, 14.5, 18)],
    'right': [('line', 9.5, 6, 15.5, 12, 9.5, 18)],
    'down': [('line', 6, 14.5, 12, 8.5, 18, 14.5)],
    'up': [('line', 6, 9.5, 12, 15.5, 18, 9.5)],
    'plus': [('line', 12, 5, 12, 19), ('line', 5, 12, 19, 12)],
    'minus': [('line', 5, 12, 19, 12)],
    'close': [('line', 6, 6, 18, 18), ('line', 6, 18, 18, 6)],
    'bigger': [('line', 6, 6, 6, 18, 18, 18, 18, 6, 6, 6)],
    'smaller': [('line', 5.5, 5.5, 5.5, 15, 15, 15, 15, 5.5, 5.5, 5.5),
                ('line', 9, 18.5, 18.5, 18.5, 18.5, 9)],
    'check': [('line', 5, 12, 10, 7, 19, 17)],
    'undo': [('line', 9, 19, 4.5, 14.5, 9, 10),
             ('line', 4.5, 14.5, 14, 14.5), ('arc', 14, 9.75, 4.75, 0, 180),
             ('line', 14, 5, 9, 5)],
    'redo': [('line', 15, 19, 19.5, 14.5, 15, 10),
             ('line', 19.5, 14.5, 10, 14.5),
             ('arc', 10, 9.75, 4.75, 180, 360), ('line', 10, 5, 15, 5)],
    'save': [('line', 5, 5, 5, 19, 16, 19, 19, 16, 19, 5, 5, 5),
             ('line', 8, 5, 8, 11, 16, 11, 16, 5),
             ('line', 8.5, 19, 8.5, 15.5, 14, 15.5, 14, 19)],
    'send': [('line', 4, 11.5, 20, 19.5, 13.5, 4, 11, 11, 4, 11.5),
             ('line', 11, 11, 20, 19.5)],
    'trash': [('line', 5, 17.5, 19, 17.5),
              ('line', 9.5, 17.5, 9.5, 20, 14.5, 20, 14.5, 17.5),
              ('line', 6.5, 17.5, 7.5, 4.5, 16.5, 4.5, 17.5, 17.5),
              ('line', 10.3, 14, 10.3, 8), ('line', 13.7, 14, 13.7, 8)],
    'pencil': [('line', 5, 5, 6, 9, 16, 19, 19, 16, 9, 6, 5, 5),
               ('line', 13.5, 16.5, 16.5, 13.5)],
    'copy': [('line', 9, 4.5, 9, 15, 19, 15, 19, 4.5, 9, 4.5),
             ('line', 15, 15, 15, 19.5, 5, 19.5, 5, 9, 9, 9)],
    'paste': [('line', 8.5, 18, 5.5, 18, 5.5, 4.5, 18.5, 4.5, 18.5, 18,
               15.5, 18),
              ('line', 8.5, 16, 8.5, 20, 15.5, 20, 15.5, 16, 8.5, 16),
              ('line', 9, 11.5, 15, 11.5), ('line', 9, 8, 13, 8)],
    'folder': [('line', 4, 6, 4, 18, 10, 18, 12, 16, 20, 16, 20, 6, 4, 6)],
    'picture': [('line', 4, 5, 4, 19, 20, 19, 20, 5, 4, 5),
                ('line', 4, 8, 9, 13, 13, 9, 15.5, 11.5, 20, 7.5),
                ('dot', 15, 15.3, 1.5)],
    'film': [('line', 4, 5, 4, 19, 20, 19, 20, 5, 4, 5),
             ('line', 8, 5, 8, 19), ('line', 16, 5, 16, 19),
             ('line', 4, 9.7, 8, 9.7), ('line', 4, 14.3, 8, 14.3),
             ('line', 16, 9.7, 20, 9.7), ('line', 16, 14.3, 20, 14.3)],
    'loop': [('line', 16, 21, 19.5, 17.5, 16, 14),
             ('line', 19.5, 17.5, 7, 17.5, 4.5, 15, 4.5, 12),
             ('line', 8, 10, 4.5, 6.5, 8, 3),
             ('line', 4.5, 6.5, 17, 6.5, 19.5, 9, 19.5, 12)],
    'bone': [('line', 8, 8, 16, 16), ('circle', 6.2, 8.2, 2),
             ('circle', 8.2, 6.2, 2), ('circle', 17.8, 15.8, 2),
             ('circle', 15.8, 17.8, 2)],
    'game': [('line', 8, 17, 16, 17, 19, 15, 21, 8, 19, 6, 16.5, 7, 14.5, 9.5,
              9.5, 9.5, 7.5, 7, 5, 6, 3, 8, 5, 15, 8, 17),
             ('line', 8.5, 14.8, 8.5, 11.2), ('line', 6.7, 13, 10.3, 13),
             ('dot', 14.7, 12.2, .9), ('dot', 16.9, 14, .9)],
    'move': [('circle', 14, 19, 2.2), ('line', 13, 15.5, 11, 9.5),
             ('line', 12.6, 14.5, 16.5, 12, 19.5, 14),
             ('line', 12.6, 14.5, 8, 14.5, 6, 11),
             ('line', 11, 9.5, 15, 7.5, 15, 3.5),
             ('line', 11, 9.5, 8.5, 6.5, 4.5, 6)],
    'target': [('circle', 12, 12, 7), ('dot', 12, 12, 2.2),
               ('line', 12, 21.5, 12, 17), ('line', 12, 7, 12, 2.5),
               ('line', 2.5, 12, 7, 12), ('line', 17, 12, 21.5, 12)],
    'mirror': [('line', 12, 4, 12, 20), ('fill', 9, 7, 9, 17, 3.5, 7),
               ('line', 15, 7, 15, 17, 20.5, 7, 15, 7)],
    'swap': [('line', 4, 15.5, 19.5, 15.5), ('line', 15.5, 19.5, 19.5, 15.5),
             ('line', 20, 8.5, 4.5, 8.5), ('line', 8.5, 4.5, 4.5, 8.5)],
    'less': [('line', 4, 12, 20, 12), ('dot', 4.5, 12, 2.2),
             ('dot', 19.5, 12, 2.2), ('circle', 12, 12, 2.2)],
    'help': [('circle', 12, 12, 8.5), ('arc', 12, 13.8, 2.6, -90, 130),
             ('line', 13.9, 12, 12, 10.6, 12, 9.6), ('dot', 12, 7, 1)],
    'info': [('circle', 12, 12, 8.5), ('line', 12, 7.5, 12, 12.5),
             ('dot', 12, 16, 1.1)],
    'warning': [('line', 12, 20, 21, 4.5, 3, 4.5, 12, 20),
                ('line', 12, 14.5, 12, 10), ('dot', 12, 7.4, 1)],
    'sun': [('circle', 12, 12, 3.8),
            *(('line', 12 + 6.6 * x, 12 + 6.6 * y, 12 + 8.8 * x, 12 + 8.8 * y)
              for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1), (.707, .707),
                           (-.707, .707), (-.707, -.707), (.707, -.707)))],
    'moon': [('arc', 12, 12, 8, 100, 350),
             ('arc', 15.2, 15.2, 6.6, 135, 315)],
    'home': [('line', 3.5, 11.5, 12, 19.5, 20.5, 11.5),
             ('line', 6, 13.5, 6, 5, 18, 5, 18, 13.5)],
}


def draw_icon(name, x, y, size, color, width=1.25):
    """Draws an icon. x and y are its middle, size is in pixels."""
    if name not in ICONS:
        return
    part = size / 24
    x, y = x - size / 2, y - size / 2
    Color(*color)
    for kind, *numbers in ICONS[name]:
        if kind in ('line', 'fill'):
            points = [(x if i % 2 == 0 else y) + number * part
                      for i, number in enumerate(numbers)]
            if kind == 'line':
                Line(points=points, width=dp(width) * .5 + part * .35,
                     cap='round', joint='round')
            else:
                corners = [n for i in range(0, len(points), 2)
                           for n in (*points[i:i + 2], 0, 0)]
                Mesh(vertices=corners, indices=range(len(points) // 2),
                     mode='triangle_fan')
            continue
        a, b, r, *angles = (number for number in numbers)
        a, b, r = x + a * part, y + b * part, r * part
        if kind == 'dot':
            Ellipse(pos=(a - r, b - r), size=(2 * r, 2 * r))
        elif kind == 'circle':
            Line(circle=(a, b, r), width=dp(width) * .5 + part * .35)
        else:
            start, end = angles
            steps = max(int(abs(end - start) / 12), 2)
            points = []
            for i in range(steps + 1):
                angle = math.radians(start + (end - start) * i / steps)
                points += a + r * math.sin(angle), b + r * math.cos(angle)
            Line(points=points, width=dp(width) * .5 + part * .35,
                 cap='round', joint='round')
