"""The kick of the splash screen and of the icon: where his bones are"""
import math

# Where his bones begin and end. The ground is at 0. Every line of bones starts
# at the hip or at the neck.
STAND = {
    'hip': (0, 92),
    'body': [(6, 148), (13, 171)],
    'back_arm': [(12, 116), (32, 138)],
    'back_leg': [(-12, 50), (-34, 8), (-17, 3)],
    'front_leg': [(20, 52), (16, 6), (34, 4)],
    'front_arm': [(28, 122), (45, 147)]}
KNEE = {
    'hip': (3, 95),
    'body': [(-6, 150), (-5, 174)],
    'back_arm': [(-22, 122), (-6, 138)],
    'back_leg': [(36, 122), (24, 80), (41, 75)],
    'front_leg': [(8, 50), (0, 6), (18, 4)],
    'front_arm': [(14, 122), (27, 148)]}
KICK = {
    'hip': (5, 95),
    'body': [(-28, 141), (-39, 162)],
    'back_arm': [(-50, 120), (-68, 101)],
    'back_leg': [(48, 119), (90, 146), (97, 163)],
    'front_leg': [(4, 50), (-3, 6), (15, 4)],
    'front_arm': [(-6, 121), (6, 147)]}
STORY = [(0, STAND), (.45, STAND), (.68, KNEE), (.84, KICK), (1.2, KICK),
         (1.4, KNEE), (1.68, STAND), (9, STAND)]
HIT = .84       # When the foot is there
# How thick he is around every line of bones: at its start, and at each joint
THICK = {
    'body': (11, 14, 5), 'back_arm': (7, 5.5, 5), 'front_arm': (7, 5.5, 5),
    'back_leg': (11, 8, 5, 3.5), 'front_leg': (11, 8, 5, 3.5)}


def turned(a, b, part):
    """Between two bones (x, y): it turns, and doesn't get shorter"""
    first, last = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])
    angle = first + math.remainder(last - first, math.tau) * part
    long = math.hypot(*a) + (math.hypot(*b) - math.hypot(*a)) * part
    return long * math.cos(angle), long * math.sin(angle)


def lines(time):
    """Name -> the points of these bones, at this time"""
    i = max(i for i, (start, _) in enumerate(STORY[:-1]) if start <= time)
    (start, a), (end, b) = STORY[i:i + 2]
    part = (time - start) / (end - start)
    part = part * part * (3 - 2 * part)     # Slow, fast, slow
    hip = [m + (n - m) * part for m, n in zip(a['hip'], b['hip'])]
    found, neck = {}, None
    for name in list(a)[1:]:
        arm = name.endswith('arm')
        # Where it starts in both poses, and now
        old, new = ((pose['body'][0] if arm else pose['hip'])
                    for pose in (a, b))
        x, y = neck if arm else hip
        points = [(x, y)]
        for one, two in zip(a[name], b[name]):
            dx, dy = turned((one[0] - old[0], one[1] - old[1]),
                            (two[0] - new[0], two[1] - new[1]), part)
            x, y, old, new = x + dx, y + dy, one, two
            points.append((x, y))
        found[name] = points
        neck = neck or points[1]
    return found
