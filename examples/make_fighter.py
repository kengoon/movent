"""Draws the example fighter, and writes everything that belongs to her:

    fighter_game/       bones, pictures and moves, as a KivEnt game loads them
    rigby2d_fighter/    the same fighter as an export of Rigby2D

Run it again after a change:

    python examples/make_fighter.py

Everything is seen from a bone: x goes along the bone. She looks to the right.
Lengths are pixels, and angles are degrees against the clock.
"""
import copy
import json
import math
import pathlib
import sys

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from editing import Body, shortest  # noqa: E402
from kick import soft               # noqa: E402

SHARP = 3       # Pixels of the picture for one on the screen
SMOOTH = 4      # Drawn bigger first, then made smaller
INK, BAND = (11, 11, 16, 255), (216, 40, 63, 255)
SEAM, LIGHT = (138, 74, 99, 255), (255, 201, 138, 255)
SIDES = 'back', 'front'

# Bones

# name: parent, place on the parent, angle to the parent
BONES = {'hip': (None, 0, 0, 90), 'chest': ('hip', 27, 0, 0),
         'head': ('chest', 63, 0, 0)}
# Loose bones: how fast they follow, and how calm they are
LOOSE = {'chest': (7.5, .8), 'head': (5.5, .75)}
for _side in SIDES:
    # These two have no picture. They turn her shoulders and her hips.
    BONES |= {f'shoulder_{_side}': ('chest', 42, 0, 0),
              f'pelvis_{_side}': ('hip', 10, 0, 180)}
for _side in SIDES:
    BONES |= {
        f'upper_arm_{_side}': (f'shoulder_{_side}', 12, 0, 180),
        f'lower_arm_{_side}': (f'upper_arm_{_side}', 50, 0, 0),
        f'hand_{_side}': (f'lower_arm_{_side}', 45, 0, 0),
        f'thigh_{_side}': (f'pelvis_{_side}', 10, 0, 0),
        f'shin_{_side}': (f'thigh_{_side}', 82, 0, 0),
        f'foot_{_side}': (f'shin_{_side}', 80, 0, 90)}
    LOOSE |= {f'upper_arm_{_side}': (7, .7), f'lower_arm_{_side}': (6.5, .65),
              f'hand_{_side}': (6, .6)}
BONES['sword'] = 'hand_front', 8, 0, 0
# Her hair, and the two ends of her belt. They fly behind her.
BONES |= {'hair_a': ('head', 32, 13, 126), 'hair_b': ('hair_a', 26, 0, 20),
          'hair_c': ('hair_b', 26, 0, 16),
          'belt_a': ('hip', 19, 13, 128), 'belt_b': ('belt_a', 27, 0, 14),
          'belt_c': ('hip', 17, 13, 150), 'belt_d': ('belt_c', 23, 0, 12)}
LOOSE |= {'hair_a': (2.8, .4), 'hair_b': (2.3, .35), 'hair_c': (2, .3),
          'belt_a': (2.5, .35), 'belt_b': (2, .3),
          'belt_c': (2.2, .35), 'belt_d': (1.8, .3)}

# Pictures

# A row of circles (along the bone, to the left of it, how thick). The space
# between them is filled. In an arm or a leg, left is the front. In her body
# and her head, left is the back.
PICTURES = {
    'hip': [(INK, [(-9, 6.5, 14.5), (2, 5, 15), (14, 1.5, 13), (28, 0, 11.5)]),
            (INK, [(-4, -4, 13), (10, -2, 12), (28, 0, 11)]),
            (INK, [(17, 9, 4), (18, 0, 6), (17, -7, 5)]),
            (SEAM, [(24, 10, .7), (22.5, 0, .8), (24, -10.5, .7)])],
    'chest': [(INK, [(-4, 0, 11), (14, 0, 12.5), (34, 1, 15), (46, 1, 12),
                     (58, 1, 6)]),
              (INK, [(8, -3, 9), (22, -11.4, 9.5), (30, -12.9, 9), (42, -6, 8),
                     (52, -1, 6)]),
              (LIGHT, [(15, -17.4, .2), (21, -20, .9), (29, -21, 1.1),
                       (36, -18.8, .7), (41, -15.6, .2)]),
              (SEAM, [(48, -6, .6), (40, -6, .8), (32, -8, .8)])],
    'head': [(INK, [(-6, 1, 6), (8, 0, 6)]),
             (INK, [(25, 2.5, 16.5), (22, -2, 14.5), (13, -7.5, 8),
                    (7, -10, 4)]),
             (INK, [(20, -12, 5), (16.5, -18.5, 1.6)]),
             (INK, [(11, -13, 2.8), (10.5, -15.5, 1.5)]),
             (INK, [(32, 9, 9), (33, 15, 5)]),
             (BAND, [(40, 13, 2.4), (32, 17, 2.6), (26.5, 17, 2.2)])],
    'upper_arm': [(INK, [(-3, 0, 9), (8, 0, 9.5), (28, 0, 8), (50, 0, 6.6)])],
    'lower_arm': [(INK, [(0, 0, 6.8), (12, 0, 7.4), (30, 0, 5.8),
                         (46, 0, 4.8)])],
    'hand': [(INK, [(0, 0, 5), (8, 0, 7.6), (13, -.5, 7)])],
    'hand_open': [(INK, [(0, 0, 5), (7, 0, 6.6), (12, 0, 6)]),
                  (INK, [(11, 3.8, 2.3), (19, 5.4, 2), (25, 5.8, 1.5)]),
                  (INK, [(12, 1, 2.4), (21, 1.6, 2.1), (28, 1.6, 1.6)]),
                  (INK, [(12, -2.2, 2.4), (20, -2.8, 2.1), (26, -3, 1.6)]),
                  (INK, [(5, -4, 2.8), (11, -8.5, 2.2), (15.5, -10.5, 1.6)])],
    'thigh': [(INK, [(-3, -2.5, 16), (12, -2, 17), (36, 0, 14),
                     (62, 0, 10.8), (82, 0, 9.6)])],
    'shin': [(INK, [(0, 0, 9.6), (16, -2.4, 10), (30, -2.6, 9.4),
                    (56, 0, 6.4), (80, 0, 5.6)])],
    'foot': [(INK, [(-7, -5, 6), (2, -2, 7.2), (14, -6, 5.2), (26, -8.6, 3),
                    (32, -8.8, 2.6)])],
    'hair': [(INK, [(-3, 0, 4.5), (6, 0, 7), (16, 0, 7.6), (27, 0, 6.4)])],
    'hair_end': [(INK, [(-2, 0, 6.4), (10, .5, 5), (24, 2, 2.4),
                        (34, 4, .5)]),
                 (INK, [(-2, -2, 4), (10, -4, 2.8), (24, -8, .5)])],
    'belt': [(INK, [(-2, 0, 2.6), (12, 0, 3.4), (28, 0, 3.8)])],
    'sword': [(INK, [(-13, 0, 2.8), (12, 0, 2.6)]),
              (BAND, [(13, -6, 1.6), (13, 6, 1.6)]),
              (INK, [(14, 0, 3.2), (60, .8, 2.9), (92, 2.6, 2),
                     (106, 4, .5)]),
              (LIGHT, [(20, -2.2, .2), (60, -1.3, .5), (96, 1.4, .2)])],
    # Clothes
    'trousers_thigh': [(INK, [(-4, -1, 18), (16, -1, 20), (48, -1, 20.5),
                              (84, -1, 20)])],
    'trousers_shin': [(INK, [(-2, -1, 20), (20, -2, 21), (52, -3, 24)]),
                      (BAND, [(63, 17, .2), (65, 8, 1.3), (65.5, -4, 1.4),
                              (65, -16, 1.3), (62, -26, .2)])],
    'hat': [(INK, [(33, 34, 1.2), (37, 18, 4), (40, 1, 8), (37, -16, 4),
                   (33, -34, 1.2)]),
            (INK, [(40, 1, 10), (52, 1, 2.5)]),
            (BAND, [(38.5, 15, 1), (41.5, 1, 1.2), (38.5, -13, 1)])]}
ORDER = [('upper_arm', 'upper_arm_back'), ('lower_arm', 'lower_arm_back'),
         ('hand', 'hand_back'), ('hair', 'hair_a'), ('hair', 'hair_b'),
         ('hair_end', 'hair_c'), ('belt', 'belt_a'), ('belt', 'belt_b'),
         ('belt', 'belt_c'), ('belt', 'belt_d'),
         ('thigh', 'thigh_back'), ('shin', 'shin_back'), ('foot', 'foot_back'),
         ('head', 'head'), ('hip', 'hip'), ('chest', 'chest'),
         ('thigh', 'thigh_front'), ('shin', 'shin_front'),
         ('foot', 'foot_front'),
         ('upper_arm', 'upper_arm_front'), ('lower_arm', 'lower_arm_front'),
         ('sword', 'sword'), ('hand', 'hand_front')]
# Pictures that a move can show instead of others
OTHERS = {'hand': [('open', 'hand_open')]}
# They are worn over her body
CLOTHES = {'trousers': [('trousers_thigh', 'thigh_back'),
                        ('trousers_shin', 'shin_back'),
                        ('trousers_thigh', 'thigh_front'),
                        ('trousers_shin', 'shin_front')],
           'hat': [('hat', 'head')]}
# Where she can be hit, and what she hits with: bone, start, end, radius
AREAS = {'head': ('head', 10, 34, 15), 'chest': ('chest', 4, 48, 17),
         'belly': ('hip', -4, 26, 16), 'sword': ('sword', 16, 102, 4)}
for _side in SIDES:
    AREAS |= {f'thigh_{_side}': (f'thigh_{_side}', 10, 76, 13),
              f'shin_{_side}': (f'shin_{_side}', 4, 72, 9),
              f'foot_{_side}': (f'foot_{_side}', -4, 24, 8),
              f'arm_{_side}': (f'lower_arm_{_side}', 12, 42, 7),
              f'hand_{_side}': (f'hand_{_side}', 2, 14, 8)}


def draw(layers):
    """The picture, and its middle and its size seen from the bone"""
    rows = [(color, soft(row)) for color, row in layers]
    every = [one for _, row in rows for one in row]
    x0 = math.floor(min(x - r for x, _, r in every)) - 1
    x1 = math.ceil(max(x + r for x, _, r in every)) + 1
    y0 = math.floor(min(y - r for _, y, r in every)) - 1
    y1 = math.ceil(max(y + r for _, y, r in every)) + 1
    k = SHARP * SMOOTH
    size = (x1 - x0) * k, (y1 - y0) * k
    # The space around her has the same color, so her edges don't get grey
    picture = Image.new('RGBA', size, INK[:3] + (0,))
    pen = ImageDraw.Draw(picture)
    for color, row in rows:
        spots = [((x - x0) * k, (y1 - y) * k, max(r, .1) * k)
                 for x, y, r in row]
        for x, y, r in spots:
            pen.ellipse((x - r, y - r, x + r, y + r), fill=color)
        for (ax, ay, r), (bx, by, s) in zip(spots, spots[1:]):
            long = math.dist((ax, ay), (bx, by))
            if long:
                u, v = (ay - by) / long, (bx - ax) / long
                pen.polygon([
                    (ax + u * r, ay + v * r), (bx + u * s, by + v * s),
                    (bx - u * s, by - v * s), (ax - u * r, ay - v * r)],
                    fill=color)
    picture = picture.resize((size[0] // SMOOTH, size[1] // SMOOTH),
                             Image.LANCZOS)
    return picture, {'x': (x0 + x1) / 2, 'y': (y0 + y1) / 2,
                     'width': x1 - x0, 'height': y1 - y0}


def pack(pictures, wide=1024, gap=4):
    """All pictures in one, and where each of them is, seen from the top"""
    places, x, y, row = {}, gap, gap, 0
    for name, picture in sorted(pictures.items(),
                                key=lambda one: -one[1].height):
        if x + picture.width + gap > wide:
            x, y, row = gap, y + row + gap, 0
        places[name] = x, y, *picture.size
        x += picture.width + gap
        row = max(row, picture.height)
    high = 2 ** math.ceil(math.log2(y + row + gap))
    page = Image.new('RGBA', (wide, high), INK[:3] + (0,))
    for name, picture in pictures.items():
        page.paste(picture, places[name][:2])
    return page, places


def skeleton(boxes):
    bones = []
    for name, (parent, x, y, angle) in BONES.items():
        bone = {'name': name, 'parent': parent, 'x': x, 'y': y,
                'angle': angle}
        if name in LOOSE:
            bone['follow'], bone['calm'] = LOOSE[name]
        bones.append(bone)
    parts = []
    for image, bone in ORDER:
        parts.append({'bone': bone, 'image': image} | boxes[image]
                     | ({'hidden': True} if image == 'sword' else {}))
        parts += [{'name': f'{name}_{bone}', 'bone': bone, 'image': other}
                  | boxes[other] | {'hidden': True, 'instead': bone}
                  for name, other in OTHERS.get(image, ())]
    for name, pieces in CLOTHES.items():
        parts += [{'name': name, 'bone': bone, 'image': image}
                  | boxes[image] | {'hidden': True} for image, bone in pieces]
    areas = [dict(zip(('name', 'bone', 'start', 'end', 'radius'),
                      (name, *area))) for name, area in AREAS.items()]
    return {'bones': bones, 'parts': parts, 'areas': areas}


# Moves

# hip: where her hips are. lean, bend, look: how far her hips, her back and
# her head lean forward. shoulders, hips: how far she turns them. The hands are
# seen from between her shoulders, and the feet from the ground: x, y, angle.
GUARD = dict(hip=(0, 158), lean=5, bend=4, look=2, shoulders=24, hips=-20,
             hand_back=(25, 4), hand_front=(48, 10),
             foot_back=(-40, 22, -20), foot_front=(36, 14, 0),
             fist_back=70, fist_front=62, sword=0, travel=0)


def pose(body, time, **changes):
    want = GUARD | changes
    made = body.full({'x': want['hip'][0], 'y': want['hip'][1],
                      'travel': want['travel']})
    body.turn(made, 'hip', 90 - want['lean'])
    body.turn(made, 'chest', 90 - want['lean'] - want['bend'])
    body.turn(made, 'head', 90 - want['look'])
    body.twist(made, 'shoulders', want['shoulders'])
    body.twist(made, 'hips', want['hips'])
    x, y = body.point(body.places(made)['chest'], 42)
    for side in SIDES:
        a, b = want[f'hand_{side}']
        body.reach(made, 'arm', side, x + a, y + b)
        body.turn(made, f'hand_{side}', want[f'fist_{side}'])
        a, b, angle = want[f'foot_{side}']
        body.reach(made, 'leg', side, a, b)
        body.turn(made, f'foot_{side}', angle)
    made['angles']['sword'] = want['sword']
    made['angles'] = {name: round(angle, 2)
                      for name, angle in made['angles'].items()}
    return {'time': time, 'x': round(made['x'], 2), 'y': round(made['y'], 2)
            } | ({'travel': want['travel']} if want['travel'] else {}) | {
                'angles': made['angles']}


def hit(first, last, limb, power):
    return {'from': first, 'to': last, 'with': limb, 'power': power}


def walk(body):
    """Her feet stay on the ground while she goes on"""
    length, step, poses = .84, 44, []
    for i in range(12):
        part = i / 12
        feet = {}
        for side, late in ('front', 0), ('back', .5):
            at = (part + late) % 1
            if at < .5:         # On the ground
                roll = max(at - .32, 0) / .18
                feet[f'foot_{side}'] = (
                    step * (1 - 4 * at), 14 + 13 * roll ** 2, -34 * roll ** 2)
            else:               # In the air
                go = 2 * at - 1
                go = go * go * (3 - 2 * go)
                feet[f'foot_{side}'] = (
                    step * (2 * go - 1),
                    14 + 13 * (1 - go) ** 2 + 22 * math.sin(math.pi * go),
                    -34 * (1 - go) ** 2 + 12 * go * math.sin(math.pi * go))
        swing = math.cos(math.tau * part)
        poses.append(pose(
            body, round(length * part, 4), **feet,
            hip=(0, 163 - 3.5 * math.cos(2 * math.tau * part)), lean=4,
            bend=3, look=1, hips=-20 * swing, shoulders=15 * swing + 4,
            hand_front=(34 - 12 * swing, -8 + 5 * swing),
            hand_back=(30 + 12 * swing, -10 - 5 * swing)))
    return {'loop': True, 'length': length, 'start': .28,
            'travel': round(4 * step / length, 2), 'poses': poses}


def opened(move, first, last):
    """Her hands are open from one pose until another one"""
    for number in range(first, last):
        move['poses'][number]['show'] = {
            name: seen for side in SIDES for name, seen in (
                (f'hand_{side}', False), (f'open_hand_{side}', True))}
    return move


def moves(body):
    def one(*times, **more):
        return {'loop': False, 'poses': [
            pose(body, time, **changes) for time, changes in times]} | more
    lying = dict(hip=(-46, 19), lean=-86, bend=-4, look=-84, shoulders=10,
                 hips=-8, hand_back=(-26, 2), hand_front=(38, -4),
                 fist_back=170, fist_front=-10, foot_back=(98, 15, 62),
                 foot_front=(64, 14, 6))
    sword = dict(fist_front=78, sword=0)
    return {
        'stand': {'loop': True, 'length': 1.7, 'poses': [
            pose(body, 0),
            pose(body, .8, hip=(1, 154.5), bend=6, look=3,
                 hand_back=(25, 1), hand_front=(47, 7))]},
        'walk': walk(body),
        'jab': one(
            (0, {}),
            (.07, dict(hip=(-3, 156), shoulders=18, hand_front=(40, 6))),
            (.16, dict(hip=(12, 155), lean=9, bend=7, shoulders=-22,
                       hand_front=(103, 8), fist_front=0,
                       hand_back=(20, 8))),
            (.21, dict(hip=(12, 155), lean=9, bend=7, shoulders=-22,
                       hand_front=(103, 8), fist_front=0,
                       hand_back=(20, 8))),
            (.4, {}), hit=hit(.12, .22, 'hand_front', .35)),
        'cross': one(
            (0, {}),
            (.1, dict(hip=(-6, 153), shoulders=38, hips=-26,
                      hand_back=(6, -2), hand_front=(46, 8))),
            (.21, dict(hip=(20, 152), lean=13, bend=9, look=6, shoulders=-34,
                       hips=20, hand_back=(104, 9), fist_back=0,
                       hand_front=(24, 6), foot_back=(-34, 27, -36))),
            (.28, dict(hip=(20, 152), lean=13, bend=9, look=6, shoulders=-34,
                       hips=20, hand_back=(104, 9), fist_back=0,
                       hand_front=(24, 6), foot_back=(-34, 27, -36))),
            (.54, {}), hit=hit(.17, .29, 'hand_back', .75)),
        'kick': one(
            (0, {}),
            (.12, dict(hip=(8, 152), lean=8, shoulders=32,
                       foot_back=(-26, 34, -40), hand_front=(50, 6))),
            (.22, dict(hip=(20, 162), lean=-8, bend=2, look=0, shoulders=0,
                       hips=10, foot_back=(62, 122, -48),
                       hand_front=(34, -10), hand_back=(34, 4))),
            (.31, dict(hip=(30, 162), lean=-34, bend=6, look=-12,
                       shoulders=-26, hips=26, foot_back=(148, 262, 58),
                       hand_front=(-34, -46), fist_front=-140,
                       hand_back=(44, 6), foot_front=(36, 14, 0))),
            (.38, dict(hip=(30, 162), lean=-34, bend=6, look=-12,
                       shoulders=-26, hips=26, foot_back=(149, 261, 58),
                       hand_front=(-36, -46), fist_front=-140,
                       hand_back=(44, 6), foot_front=(36, 14, 0))),
            (.52, dict(hip=(20, 162), lean=-8, bend=2, look=0, shoulders=0,
                       hips=8, foot_back=(66, 112, -36),
                       hand_front=(26, -16), hand_back=(34, 4))),
            (.68, dict(hip=(4, 152), lean=6, foot_back=(-30, 32, -30))),
            (.84, {}), hit=hit(.26, .39, 'foot_back', 1)),
        'hammer': one(          # Her fist comes down, as on the icon
            (0, {}),
            (.2, dict(hip=(4, 112), lean=-6, bend=-6, look=2, shoulders=30,
                      hand_back=(-42, 66), fist_back=108,
                      hand_front=(84, 14), fist_front=12,
                      foot_back=(-104, 26, -34), foot_front=(74, 14, 0),
                      hips=-26)),
            (.34, dict(hip=(2, 110), lean=-7, bend=-8, look=2, shoulders=34,
                       hand_back=(-46, 68), fist_back=112,
                       hand_front=(86, 16), fist_front=12,
                       foot_back=(-104, 26, -34), foot_front=(74, 14, 0),
                       hips=-26)),
            (.45, dict(hip=(30, 104), lean=20, bend=16, look=14, shoulders=-34,
                       hand_back=(86, -26), fist_back=-24,
                       hand_front=(4, -34), fist_front=60,
                       foot_back=(-98, 30, -42), foot_front=(74, 14, 0),
                       hips=16)),
            (.54, dict(hip=(30, 103), lean=21, bend=17, look=14, shoulders=-34,
                       hand_back=(84, -32), fist_back=-28,
                       hand_front=(4, -34), fist_front=60,
                       foot_back=(-98, 30, -42), foot_front=(74, 14, 0),
                       hips=16)),
            (.86, {}), hit=hit(.41, .54, 'hand_back', 1)),
        'block': opened(one(
            (0, {}),
            (.09, dict(hip=(-6, 151), lean=2, bend=9, look=10,
                       hand_back=(29, 20), hand_front=(37, 24),
                       fist_back=84, fist_front=92)),
            (.4, dict(hip=(-7, 150), lean=2, bend=10, look=11,
                      hand_back=(29, 20), hand_front=(37, 24),
                      fist_back=84, fist_front=92)),
            (.6, {})), 1, 3),
        'hit_head': one(
            (0, {}),
            (.08, dict(travel=-150, hip=(-8, 158), lean=-6, bend=-14, look=-46,
                       shoulders=-6, hand_back=(6, -34),
                       hand_front=(32, -20))),
            (.2, dict(travel=-40, hip=(-16, 152), lean=-10, bend=-10, look=-26,
                      hand_back=(4, -40), hand_front=(38, -24),
                      foot_back=(-52, 18, -10))),
            (.5, {})),
        'fall': one(
            (0, {}),
            (.12, dict(hip=(-10, 156), lean=-18, bend=-12, look=-48,
                       hand_back=(-10, 40), hand_front=(48, 32),
                       foot_front=(44, 20, 14))),
            (.34, dict(hip=(-34, 92), lean=-52, bend=-8, look=-44,
                       hand_back=(-52, 34), hand_front=(34, 56),
                       foot_back=(-6, 16, -4), foot_front=(76, 66, 48))),
            (.52, dict(hip=(-46, 24), lean=-78, bend=-8, look=-64,
                       hand_back=(-44, 24), hand_front=(28, 48),
                       foot_back=(66, 44, 60), foot_front=(72, 60, 52))),
            (.64, lying | dict(hip=(-46, 23), look=-70, hand_front=(30, 22),
                               foot_back=(94, 28, 66))),
            (.78, lying), (1, lying)),
        'slash': one(
            (0, sword),
            (.18, dict(hip=(-8, 156), lean=-4, bend=-4, shoulders=34,
                       hand_front=(-6, 62), fist_front=128,
                       hand_back=(14, 50), foot_back=(-46, 22, -20))),
            (.31, dict(hip=(22, 144), lean=16, bend=12, look=8, shoulders=-24,
                       hand_front=(84, -14), fist_front=-20,
                       hand_back=(16, -20), foot_front=(58, 14, 0),
                       foot_back=(-42, 28, -36))),
            (.38, dict(hip=(24, 142), lean=18, bend=13, look=8, shoulders=-26,
                       hand_front=(70, -42), fist_front=-52,
                       hand_back=(12, -24), foot_front=(58, 14, 0),
                       foot_back=(-42, 28, -36))),
            (.7, sword), hit=hit(.24, .37, 'sword', 1)),
        'bow': one(
            (0, dict(hip=(0, 172), lean=0, bend=0, look=0, shoulders=6,
                     hips=-4, hand_back=(4, -84), hand_front=(8, -86),
                     fist_back=-84, fist_front=-84,
                     foot_back=(-6, 14, 0), foot_front=(8, 14, 0))),
            (.5, dict(hip=(-16, 169), lean=30, bend=16, look=54, shoulders=6,
                      hips=-4, hand_back=(-12, -84), hand_front=(-8, -86),
                      fist_back=-84, fist_front=-84,
                      foot_back=(-6, 14, 0), foot_front=(8, 14, 0))),
            (.8, dict(hip=(-16, 169), lean=30, bend=16, look=54, shoulders=6,
                      hips=-4, hand_back=(-12, -84), hand_front=(-8, -86),
                      fist_back=-84, fist_front=-84,
                      foot_back=(-6, 14, 0), foot_front=(8, 14, 0))),
            (1.3, dict(hip=(0, 172), lean=0, bend=0, look=0, shoulders=6,
                       hips=-4, hand_back=(4, -84), hand_front=(8, -86),
                       fist_back=-84, fist_front=-84,
                       foot_back=(-6, 14, 0), foot_front=(8, 14, 0))))}


# The export of Rigby2D

def slopes(times, values, loop):
    """How fast KivEnt lets a value change at every key, see Move"""
    count, found = len(times), []
    speed = [(values[i + 1] - values[i]) / (times[i + 1] - times[i])
             for i in range(count - 1)]
    for i in range(count):
        if 0 < i < count - 1:
            before, after = i - 1, i
        elif loop:
            before, after = count - 2, 0
        else:
            found.append(0)
            continue
        a, b = speed[before], speed[after]
        if a * b <= 0:
            found.append(0)
            continue
        m, n = (times[k + 1] - times[k] for k in (before, after))
        found.append(3 * (m + n) / ((2 * n + m) / a + (n + 2 * m) / b))
    return found


def timeline(times, lines, loop, names):
    """The keys of Rigby2D for some values that belong together"""
    steep = [slopes(times, line, loop) for line in lines]
    keys = []
    for i, time in enumerate(times):
        key = ({'time': time} if time else {}) | {
            name: round(line[i], 3) for name, line in zip(names, lines)}
        if i + 1 < len(times):
            third = (times[i + 1] - time) / 3
            key['curve'] = [round(number, 4) for line, slope in zip(
                lines, steep) for number in (
                    time + third, line[i] + slope[i] * third,
                    times[i + 1] - third,
                    line[i + 1] - slope[i + 1] * third)]
        keys.append(key)
    return keys


def animation(data, first):
    """A move, as Rigby2D writes it"""
    poses = [*data['poses']]
    if data['loop']:
        poses.append(poses[0] | {'time': data['length']})
    times = [one['time'] for one in poses]
    bones = {}
    for name in BONES:
        line = [shortest(poses[0]['angles'][name] - first['angles'][name])]
        for one in poses[1:]:
            line.append(line[-1] + shortest(
                one['angles'][name] - first['angles'][name] - line[-1]))
        if any(abs(value) > .01 for value in line):
            bones[name] = {'rotate': timeline(
                times, [line], data['loop'], ['value'])}
    way = [[one[key] - first[key] for one in poses] for key in ('x', 'y')]
    bones.setdefault('hip', {})['translate'] = timeline(
        times, way, data['loop'], ['x', 'y'])
    return {'bones': bones}


def squat(body, first):
    """Only the hips move here. The feet are held by IK."""
    helpers = {f'{limb}_{side}': [{'mix': 1, 'bendPositive': False}]
               for limb in ('leg', 'foot') for side in SIDES}
    return {'ik': helpers, 'bones': {
        'hip': {'translate': timeline(
            [0, .45, .7, 1.2], [[0, -14, -14, 0], [0, -56, -56, 0]], False,
            ['x', 'y'])},
        'chest': {'rotate': timeline(
            [0, .45, .7, 1.2], [[0, -16, -16, 0]], False, ['value'])}}}


def rigby(data, all_moves, boxes, body):
    first = all_moves['stand']['poses'][0]
    spots = body.places(first)
    long = {'hip': 27, 'chest': 63, 'head': 48, 'sword': 106}
    bones = [{'name': 'root'}]
    for name, (parent, x, y, angle) in BONES.items():
        child = [one[1] for one in BONES.values() if one[0] == name]
        bone = {'name': name, 'parent': parent or 'root',
                'length': long.get(name, max(child, default=24)),
                'rotation': round(angle + first['angles'][name], 2)}
        x, y = (x, y) if parent else (first['x'], first['y'])
        bones.append(bone | {'x': x, 'y': y})
    helpers = []
    for side in SIDES:
        x, y, angle = spots[f'foot_{side}']
        toe = body.point((0, 0, angle), 24)
        bones += [{'name': f'target_foot_{side}', 'parent': 'root',
                   'length': 12, 'x': round(x, 2), 'y': round(y, 2)},
                  {'name': f'target_toe_{side}', 'length': 12,
                   'parent': f'target_foot_{side}',
                   'x': round(toe[0], 2), 'y': round(toe[1], 2)}]
        helpers += [
            {'name': f'leg_{side}', 'bones': [f'thigh_{side}', f'shin_{side}'],
             'target': f'target_foot_{side}', 'bendPositive': False, 'mix': 0},
            {'name': f'foot_{side}', 'bones': [f'foot_{side}'],
             'target': f'target_toe_{side}', 'mix': 0}]
    for i, helper in enumerate(helpers):
        helper['order'] = i
    slots, skins = [], {'default': {}}
    for part in data['parts']:
        if 'instead' in part:
            skins['default'][part['instead']][part['image']] = boxes[
                part['image']]
            continue
        clothes = part.get('name')
        name = (f'{clothes}_{part["bone"]}' if clothes else part['bone'])
        slot = {'name': name, 'bone': part['bone']}
        if clothes or not part.get('hidden'):
            slot['attachment'] = part['image']
        slots.append(slot)
        skins.setdefault(clothes or 'default', {})[name] = {
            part['image']: boxes[part['image']]}
    animations = {name: animation(move, first)
                  for name, move in all_moves.items()}
    animations['slash']['slots'] = {'sword': {'attachment': [
        {'name': 'sword'}]}}
    images = {part.get('name', part['bone']): part['image']
              for part in data['parts']}
    for name, move in all_moves.items():
        for number, one in enumerate(move['poses']):
            before = move['poses'][number - 1].get('show') if number else None
            if one.get('show') == before:
                continue
            for other, seen in (one.get('show') or before).items():
                # What is there now: this one, or the usual one again
                if seen:
                    bone = next(part['instead'] for part in data['parts']
                                if part.get('name') == other)
                    animations[name].setdefault('slots', {}).setdefault(
                        bone, {'attachment': []})['attachment'].append(
                            {'time': one['time'], 'name': images[
                                other if one.get('show') else bone]})
    animations['squat'] = squat(body, first)
    return {'skeleton': {'spine': '4.2.0', 'x': -80, 'y': 0, 'width': 200,
                         'height': 300, 'fps': 60},
            'bones': bones, 'slots': slots, 'ik': helpers,
            'skins': [{'name': name, 'attachments': pieces}
                      for name, pieces in skins.items()],
            'animations': animations}


def main():
    drawn = {name: draw(layers) for name, layers in PICTURES.items()}
    boxes = {name: box for name, (_, box) in drawn.items()}
    page, places = pack({name: picture for name, (picture, _)
                         in drawn.items()})
    data = skeleton(boxes)
    body = Body(copy.deepcopy(data))
    all_moves = moves(body)

    game, export = HERE / 'fighter_game', HERE / 'rigby2d_fighter'
    for folder in game / 'assets', game / 'moves', export:
        folder.mkdir(parents=True, exist_ok=True)

    def write(file, content):
        file.write_text(json.dumps(content, indent=1) + '\n', 'utf-8')
    page.save(game / 'assets/fighter.png', optimize=True)
    page.save(export / 'fighter.png', optimize=True)
    # Kivy counts from the bottom, and Rigby2D from the top
    write(game / 'assets/fighter.atlas', {'fighter.png': {
        name: [x, page.height - y - h, w, h]
        for name, (x, y, w, h) in places.items()}})
    lines = ['fighter.png', f'size: {page.width}, {page.height}',
             'filter: Linear, Linear']
    for name, place in places.items():
        lines += [name, 'bounds: ' + ', '.join(map(str, place))]
    (export / 'fighter.atlas').write_text('\n'.join(lines) + '\n', 'utf-8')
    write(game / 'assets/fighter.json', data)
    for name, move in all_moves.items():
        write(game / f'moves/{name}.json', move)
    write(export / 'fighter.json', rigby(data, all_moves, boxes, body))


if __name__ == '__main__':
    main()
