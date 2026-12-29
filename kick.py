"""The kick of the splash screen and of the icon: where her
bones are, and the shape around them"""
import math

# Where her bones begin and end. The ground is at 0. Every line of bones starts
# at the hip or at the neck.
# She kicks like in the video of a Taekwondo champion: she turns, and her
# straight leg flies in a big half circle over the top. turn: 1 is when she
# looks to the right, and -1 to the left. Her front foot stays on its place.
STAND = {       # The same strong stance as on the icon
    'hip': (-50, 66), 'turn': 1,
    'body': [(-46, 122), (-42, 146)],
    'back_arm': [(-71, 137), (-79, 164)],
    'back_leg': [(-88, 42), (-125, 15), (-112, 4)],
    'front_leg': [(-7, 55), (-8, 6), (10, 4)],
    'front_arm': [(-18, 126), (9, 135)]}
READY = {       # Lower, and her fist is far back, before she explodes
    'hip': (-60, 57), 'turn': 1,
    'body': [(-64, 113), (-62, 137)],
    'back_arm': [(-92, 119), (-109, 141)],
    'back_leg': [(-95, 35), (-125, 15), (-112, 4)],
    'front_leg': [(-12, 51), (-8, 6), (10, 4)],
    'front_arm': [(-36, 118), (-9, 125)]}
TURN = {     # She turns around, and lifts her leg behind her
    'hip': (3, 91),
    'turn': -1,
    'body': [(-23, 140), (-32, 162)],
    'back_arm': [(6, 145), (32, 154)],
    'back_leg': [(-41, 78), (-65, 40), (-82, 34)],
    'front_leg': [(0, 49), (-8, 6), (-24, 3)],
    'front_arm': [(-50, 130), (-78, 134)]}
WHIP = {     # The leg flies up
    'hip': (6, 92),
    'turn': -0.1,
    'body': [(-28, 136), (-39, 158)],
    'back_arm': [(1, 138), (29, 141)],
    'back_leg': [(-30, 120), (-59, 155), (-77, 159)],
    'front_leg': [(1, 49), (-8, 6), (-25, 3)],
    'front_arm': [(-54, 122), (-56, 150)]}
TOP = {     # ... over the top
    'hip': (8, 92),
    'turn': 0.7,
    'body': [(-29, 134), (-40, 156)],
    'back_arm': [(0, 137), (28, 140)],
    'back_leg': [(5, 138), (2, 183), (-11, 196)],
    'front_leg': [(2, 49), (-8, 6), (-25, 3)],
    'front_arm': [(-55, 122), (-59, 150)]}
KICK = {     # ... and hits. Her body leans to the other side
    'hip': (9, 92),
    'turn': 1,
    'body': [(-30, 132), (-41, 154)],
    'back_arm': [(-1, 136), (27, 139)],
    'back_leg': [(40, 126), (71, 159), (79, 175)],
    'front_leg': [(3, 49), (-8, 6), (-25, 3)],
    'front_arm': [(-57, 121), (-62, 148)]}
DOWN = {     # ... and swings down
    'hip': (6, 90),
    'turn': 1,
    'body': [(-22, 138), (-29, 161)],
    'back_arm': [(7, 142), (28, 160)],
    'back_leg': [(47, 68), (84, 43), (101, 49)],
    'front_leg': [(0, 48), (-8, 6), (-20, 3)],
    'front_arm': [(-44, 119), (-30, 143)]}
LAND = {     # She stands strong again, and the leg that kicked is in front now
    'hip': (38, 68), 'turn': 1,
    'body': [(42, 124), (46, 148)],
    'back_arm': [(71, 123), (99, 122)],
    'back_leg': [(80, 57), (79, 8), (97, 4)],
    'front_leg': [(12, 40), (-8, 6), (10, 4)],
    'front_arm': [(15, 114), (38, 99)]}
# The icon: the last moment before her fist comes down
STRIKE = {
    'hip': (0, 64),
    'body': [(5, 120), (9, 144)],
    'back_arm': [(-20, 135), (-29, 162)],
    'back_leg': [(-38, 40), (-75, 14), (-62, 3)],
    'front_leg': [(43, 54), (42, 7), (60, 4)],
    'front_arm': [(33, 124), (60, 133)]}
# (from this second, this pose, and how she goes to the next one)
STORY = [(0, STAND, 'soft'), (.5, READY, 'faster'), (.68, TURN, 'even'),
         (.76, WHIP, 'even'), (.803, TOP, 'even'), (.84, KICK, 'even'),
         # For a blink everything stands still: that is what makes it hard
         (.91, KICK, 'faster'), (1.02, DOWN, 'even'), (1.1, LAND, 'soft'),
         (9, LAND, 'soft')]
WAYS = {'soft': lambda part: part * part * (3 - 2 * part),
        'even': lambda part: part,
        'faster': lambda part: part ** 1.8,
        'slower': lambda part: 1 - (1 - part) ** 2}
HIT = .84       # When the foot is there
SLAM = 1.1      # When it is on the ground again
COLORS = {'shadow': '#0b0b10', 'belt': '#0b0b10', 'band': '#d8283f',
          'seam': '#8a4a63', 'light': '#ffc98a'}
# How thick she is around every line of bones: (where, how thick, how far to
# the side). Where: 0 is the start, 1 the first joint, 2 the next one, and so
# on. The side is her front for the body, and the back for a leg.
SHAPE = {
    'body': [(-.02, 10.4, -1.6), (.1, 11.4, -1.4), (.5, 7, 0),
             (.8, 8.2, .6), (1, 6.2, .2), (1.3, 3.4, 0), (1.7, 3.4, 0)],
    'back_arm': [(0, 5.8, 0), (.4, 4.9, 0), (1, 3.8, 0), (1.3, 4.1, 0),
                 (1.8, 3, 0), (2, 4.4, 0), (2.12, 4.4, 0)],
    'back_leg': [(-.02, 13.2, 2.4), (.14, 13.4, 2.8), (.42, 10.2, .4),
                 (1, 6, 0), (1.35, 6.2, .8), (1.9, 3.6, 0), (2.1, 3.7, 0),
                 (2.6, 3.3, 0), (3, 2.4, 0)]}
SHAPE |= {'front_arm': SHAPE['back_arm'], 'front_leg': SHAPE['back_leg']}


def turned(a, b, part):
    """Between two bones (x, y): it turns, and doesn't get shorter"""
    first, last = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])
    angle = first + math.remainder(last - first, math.tau) * part
    long = math.hypot(*a) + (math.hypot(*b) - math.hypot(*a)) * part
    return long * math.cos(angle), long * math.sin(angle)


def between(time):
    """The two poses around this time, and how much of the way is done"""
    i = max(i for i, one in enumerate(STORY[:-1]) if one[0] <= time)
    (start, a, way), (end, b, _) = STORY[i:i + 2]
    return a, b, WAYS[way]((time - start) / (end - start))


def facing(time):
    a, b, part = between(time)
    return a['turn'] + (b['turn'] - a['turn']) * part


def lines(time):
    """Name -> the points of these bones, at this time"""
    a, b, part = between(time)
    hip = [m + (n - m) * part for m, n in zip(a['hip'], b['hip'])]
    found, neck = {}, None
    for name in ('body', 'back_arm', 'back_leg', 'front_leg', 'front_arm'):
        arm = name.endswith('arm')
        # Where it starts in both poses, and now
        old, new = ((pose['body'][0] if arm else pose['hip'])
                    for pose in (a, b))
        x, y = neck if arm else hip
        points = [(x, y)]
        if name == 'front_leg':     # She stands on it, so it can not slide
            points += [tuple(m + (n - m) * part for m, n in zip(one, two))
                       for one, two in zip(a[name], b[name])]
            found[name] = points
            continue
        for one, two in zip(a[name], b[name]):
            dx, dy = turned((one[0] - old[0], one[1] - old[1]),
                            (two[0] - new[0], two[1] - new[1]), part)
            x, y, old, new = x + dx, y + dy, one, two
            points.append((x, y))
        found[name] = points
        neck = neck or points[1]
    return found


def smooth(keys, at):
    """The numbers of these keys at this place, with a soft line between"""
    i = max([0] + [i for i, key in enumerate(keys[:-1]) if key[0] <= at])
    before, a, b, after = (keys[min(max(n, 0), len(keys) - 1)]
                           for n in range(i - 1, i + 3))
    long = b[0] - a[0]
    part = min((at - a[0]) / long, 1)
    found = []
    for o, m, n, p in list(zip(before, a, b, after))[1:]:
        # How steep the line is at both ends
        first = (n - o) / (b[0] - before[0]) * long
        last = (p - m) / (after[0] - a[0]) * long
        found.append(m + part * (first + part * (
            3 * (n - m) - 2 * first - last + part * (
                2 * (m - n) + first + last))))
    return found


def along(points, keys, turn=1, step=.06):
    """Circles (x, y, r) that follow some bones"""
    found, count = [], round((keys[-1][0] - keys[0][0]) / step)
    for n in range(count + 1):
        at = keys[0][0] + (keys[-1][0] - keys[0][0]) * n / count
        i = min(max(int(at), 0), len(points) - 2)
        (ax, ay), (bx, by) = points[i:i + 2]
        r, front = smooth(keys, at)
        front *= turn
        long = math.hypot(bx - ax, by - ay) or 1
        found.append((ax + (bx - ax) * (at - i) + (by - ay) / long * front,
                      ay + (by - ay) * (at - i) - (bx - ax) / long * front, r))
    return found


def soft(row):
    """More circles between the ones of a row, for a soft line"""
    keys = [(i, *one) for i, one in enumerate(row)]
    return [tuple(smooth(keys, n / 5)) for n in range(5 * len(row) - 4)]


def still(pose):
    """The same as lines, for one pose"""
    hip, neck = pose['hip'], pose['body'][0]
    return {name: [neck if name.endswith('arm') else hip, *points]
            for name, points in pose.items() if name not in ('hip', 'turn')}


def shapes(bones, time, turn=1):
    """All of her, as (color, row of circles (x, y, r)), the farthest first.
    Fill the space between two circles of a row, and you have her."""
    limbs = {name: ('shadow', along(points, SHAPE[name], turn))
             for name, points in bones.items()}
    (hx, hy), (nx, ny), (x, y) = bones['body']
    long = math.hypot(nx - hx, ny - hy)

    def side(at, front, r):
        """at: 0 is her hip, and 1 her neck"""
        front *= turn
        return (hx + (nx - hx) * at + (ny - hy) / long * front,
                hy + (ny - hy) * at - (nx - hx) / long * front, r)

    def down(leg):
        """1 is a leg that stands on the ground, and 0 one in the air"""
        return min(max((34 - leg[2][1]) / 18, 0), 1)

    # Her hips go over into the leg that stands farther back
    legs = []
    for leg in bones['back_leg'], bones['front_leg']:
        (ax, ay), (bx, by) = leg[:2]
        size = math.dist((ax, ay), (bx, by))
        legs.append(((bx - ax) / size, (by - ay) / size, down(leg)))
    (lx, ly, part), (ox, oy, _) = sorted(legs)
    lx, ly = lx * part + ox * (1 - part), ly * part + oy * (1 - part)
    lx, ly = lx / math.hypot(lx, ly), ly / math.hypot(lx, ly)
    # In a wide stance, her bottom is rounder. 0 is a leg straight down.
    wide = max(-(lx * (ny - hy) - ly * (nx - hx)) / long * turn, 0)
    # And the thigh in front of her is slim below, up to the knee
    ahead = max(('back_leg', 'front_leg'),
                key=lambda name: (bones[name][1][0] - hx) * turn)
    if down(bones[ahead]):
        slim = min(1.3 * wide, 1) * down(bones[ahead])
        limbs[ahead] = 'shadow', along(bones[ahead], [
            (at, r - max(.6 - at, 0) * 7.5 * slim, back * (1 - 1.3 * slim))
            if at < .6 else (at, r, back)
            for at, r, back in SHAPE[ahead]], turn)
    # The thigh behind her is slim in front. Its back stays where it is.
    behind = 'back_leg' if ahead == 'front_leg' else 'front_leg'
    apart = min(abs(bones[ahead][1][0] - bones[behind][1][0]) / 40, 1)
    slim = 2.1 * min(1.3 * wide, 1) * down(bones[behind]) * apart
    limbs[behind] = 'shadow', along(bones[behind], [
        (at, r - slim * min(max(1.5 - at, 0), 1),
         back + slim * min(max(1.5 - at, 0), 1))
        for at, r, back in SHAPE[behind]], turn)
    limbs['body'] = 'shadow', along(bones['body'], [
        (at, r - 1.5 * slim, front) if at < .3 else (at, r, front)
        for at, r, front in SHAPE['body']], turn)
    tx, ty = lx, ly     # Along her thigh
    # Half of the way between this leg and straight down
    lx, ly = lx - (nx - hx) / long, ly - (ny - hy) / long
    lx, ly = lx / math.hypot(lx, ly), ly / math.hypot(lx, ly)

    def hip(down, back, r):
        back *= turn
        return hx + lx * down + ly * back, hy + ly * down - lx * back, r

    def thigh(down, back, r):
        back *= turn
        down *= max(1 - 4 * part * (1 - part), 0)   # Not between her legs
        return hx + tx * down + ty * back, hy + ty * down - tx * back, r

    def edge(row, way, first, last, r):
        """A thin line of light on the edge of some circles"""
        row = soft(row)
        found = []
        for (ax, ay, _), (x, y, size), (bx, by, _) in zip(
                row, row[1:], row[2:]):
            long = math.dist((ax, ay), (bx, by)) or 1
            far = way * turn * (size - .5) / long
            found.append((x + (ay - by) * far, y + (bx - ax) * far, 0))
        row = found
        row = row[round(first * len(row)):round(last * len(row))]
        r *= max(4 * abs(turn) - 3, 0)      # Not while she turns
        return [(a, b, r * math.sin(math.pi * (i + .5) / len(row)) + .12)
                for i, (a, b, _) in enumerate(row)] if r else [(hx, hy, 0)]
    hips = [side(.46, -.2, 5.8), side(.34, -.9, 6.7),
            side(.2, -3.6 - 2.4 * wide, 8.6),
            side(.05, -6.4 - 7 * wide, 10.8),
            hip(6 + 5.5 * wide, 6 + 6 * wide, 10.6), thigh(22, 4.2, 8.7),
            thigh(29, 3, 6.4), thigh(38, 1.8, 4.8)]
    chest = [side(.98, 1.5, 4), side(.86, 4.8, 4.9), side(.75, 8.2, 6),
             side(.67, 9, 6.2), side(.58, 5.8, 5.5), side(.46, 1.2, 5)]
    body = [limbs['body'], ('shadow', soft(hips)), ('shadow', soft(chest))]
    # Her clothes: the edges of her top, and a sash that flies in the wind
    body += [
        ('seam', soft([side(1.02, 4, .5), side(.9, 3.4, .55),
                       side(.8, 5, .55), side(.72, 9, .5)])),
        ('seam', soft([side(.55, -5.6, .5), side(.53, 0, .6),
                       side(.56, 7.4, .5)])),
        ('light', edge(chest, 1, .2, .84, .7)),
        ('light', edge(hips, -1, .26, .6, .5))]
    calm = 1 - abs(turn)        # Then it hangs more
    sash = []
    kx, ky, _ = side(.4, -7, 0)
    for far, drop, late in (40, 12, 0), (31, 24, 1.1):
        row = []
        for i in range(15):
            part = i / 14
            row.append((kx - far * part * turn,
                        ky - (drop + 14 * calm) * part ** 1.5 + 4 * part
                        * math.sin(time * 14 - part * 5 + late),
                        1.2 + 1.3 * part * (1.6 - part)))
        sash.append(('belt', row))
    belt = [('seam', soft([side(.42, -6.6, 2.3), side(.39, 0, 2.6),
                           side(.42, 6, 2.3)])),
            ('belt', soft([side(.42, -6.6, 1.8), side(.39, 0, 2.1),
                           side(.42, 6, 1.8)])),
            ('belt', [side(.43, -6.6, 2.2), side(.38, -7.4, 2.2)])]
    # Her head: up and front are its directions
    long = math.hypot(x - nx, y - ny)
    up = (x - nx) / long, (y - ny) / long

    def head(front, high, r):
        front *= turn
        return (x + up[1] * front + up[0] * high,
                y - up[0] * front + up[1] * high, r)
    face = [
        [head(-1.2, 2.4, 10.2), head(.8, 1.4, 9.4), head(2.8, -4.4, 5.8),
         head(4.9, -8.9, 2.7)],                             # Face and chin
        [head(6.4, 0, 3.2), head(10.8, -2.7, .9)],          # Nose
        [head(7.4, -5.2, 1.7), head(8.6, -5.9, .9)]]        # Lips
    # Her hair flies behind her
    sx, sy, _ = head(-9, 6.5, 0)
    face.append([head(-6, 5, 5), (sx, sy, 2.7)])
    for size, drop, late in (1, 0, 0), (.72, 7, .7), (.5, -5, 1.5):
        row = []
        for i in range(19):
            part = i / 18
            wave = math.sin(time * 15 - part * 5.4 + late) * part * 6.5
            row.append((sx - 46 * size ** .5 * part * turn,
                        sy + 5 * math.sin(part * 2.6) 
                        - (15 + drop + 22 * calm) * part ** 2
                        + wave, max(size * (3 + 17 * part * (1 - part) ** 1.3)
                                    * (1 - part ** 3), .45)))
        face.append(row)
    return [*sash, limbs['back_arm'], limbs['back_leg'], limbs['front_leg'],
            *body, *belt, *(('shadow', row) for row in face),
            ('band', [head(-9, 9, 1.5), head(-10.4, 4, 1.5)]),
            limbs['front_arm']]
