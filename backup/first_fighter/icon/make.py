"""
Draws the icon of Movent: the kick of the splash screen, in front of the sun.

    python icon/make.py

It writes the layers of Movent.icon. macOS makes the glass, the light and the
shadows by itself, and also the dark and the clear look. You can open the file
in Apple's Icon Composer. movent.png is the finished picture, for the README and
for computers without layered icons. It needs a Mac with Xcode.
"""
import io
import json
import math
import pathlib
import shutil
import subprocess
import sys

from PIL import Image, ImageCms

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from kick import HIT, KICK, THICK, lines  # noqa: E402

ICON = HERE / 'Movent.icon'
BLUE, ORANGE, WHITE, BLACK = '#3f9bff', '#ffa033', '#ffffff', '#0b0b10'
SIZE, MIDDLE = 4.25, (15, 84)       # The middle of the kick
FAT = 1.16      # A bit thicker than on the splash screen: icons are small


def spot(point):
    return (512 + (point[0] - MIDDLE[0]) * SIZE,
            512 - (point[1] - MIDDLE[1]) * SIZE)


SUN = spot((8, 98))


def text(points):
    return ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)


def circle(point, r, color, more=''):
    x, y = point
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" '
            f'{more}/>')


def shape(points, color, more=''):
    return f'<polygon points="{text(points)}" fill="{color}" {more}/>'


def flesh(points, sizes):
    """The body around some bones"""
    shapes = []
    for a, b, r, s in zip(points, points[1:], sizes, sizes[1:]):
        (ax, ay), (bx, by) = a, b
        r, s = r * SIZE * FAT, s * SIZE * FAT
        long = math.hypot(bx - ax, by - ay)
        x, y = (ay - by) / long, (bx - ax) / long
        shapes += [circle(a, r, BLACK), circle(b, s, BLACK), shape(
            [(ax + x * r, ay + y * r), (bx + x * s, by + y * s),
             (bx - x * s, by - y * s), (ax - x * r, ay - y * r)], BLACK)]
    return ''.join(shapes)


def bones(color, points):
    """A line, and a ball at every joint"""
    return (f'<polyline points="{text(points)}" fill="none" stroke="{color}" '
            'stroke-width="12" stroke-linecap="round" '
            'stroke-linejoin="round"/>' + ''.join(
                circle(point, 14.5, color, f'stroke="{BLACK}" '
                       'stroke-width="6"') for point in points))


def band(x, y):
    """The band around his head flies in the wind: two ends, thin at the end"""
    ends = []
    for long, down, wave in (128, -2, 17), (112, 58, -14):
        high, low = [], []
        for i in range(25):
            part = i / 24
            mx = x - long * part
            my = y + down * part + wave * math.sin(part * 5.6) * part ** .5
            thick = 13 * (1 - .6 * part)
            high.append((mx, my - thick))
            low.append((mx, my + thick))
        ends.append(shape(high + low[::-1], BLACK)
                    + circle(high[-1][:1] + (my,), thick, BLACK))
    return ''.join(ends)


def trail():
    """The light behind the foot that kicks. Every shape goes up to the foot,
    so it is brighter there."""
    steps, long = 24, .2
    outer, inner = [], []
    for i in range(steps + 1):
        leg = lines(HIT - long * (1 - i / steps))['back_leg']
        outer.append(spot(leg[3]))
        inner.append(spot([a + (b - a) * .3 for a, b in zip(leg[2], leg[1])]))
    return ''.join(shape(outer[i:] + inner[i:][::-1], '#ffe9b0',
                         'opacity="0.085"') for i in range(4, steps))


def light(name, point, r, color, strong):
    """A round light that is weaker outside"""
    return (f'<defs><radialGradient id="{name}">' + ''.join(
        f'<stop offset="{far}" stop-color="{color}" '
        f'stop-opacity="{strong * (1 - far) ** 2:.3f}"/>'
        for far in (0, .2, .4, .6, .8, 1)) + '</radialGradient></defs>'
        + circle(point, r, f'url(#{name})'))


def hit():
    """A flash, a ring and sparks where the foot hits"""
    x, y = middle = spot(KICK['back_leg'][-1])
    rays = []
    for i in range(20):
        angle = i * math.tau / 20 + .1
        near, far = 48, (112, 82, 98, 74)[i % 4]
        side = 4.5
        dx, dy = math.cos(angle), math.sin(angle)
        rays.append(shape([
            (x + dx * near, y + dy * near),
            (x + dx * (far - 14) - dy * side, y + dy * (far - 14) + dx * side),
            (x + dx * far, y + dy * far),
            (x + dx * (far - 14) + dy * side, y + dy * (far - 14) - dx * side)],
            '#fff0c4'))
    return light('flash', middle, 150, '#fff6de', 1) + ''.join(rays)


def hills():
    """The ground, like on the splash screen"""
    found = []
    for high, wave, turns, color in (
            (17, 26, 1.1, '#6b2a4c'), (7, 20, 1.5, '#3a1838'),
            (1, 0, 1, BLACK)):
        points = [(x, spot((0, high))[1] + wave * math.sin(
            x / 1024 * math.tau * turns + high)) for x in range(-20, 1050, 10)]
        found.append(shape(points + [(1044, 1044), (-20, 1044)], color))
    return ''.join(found)


def svg(content):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" '
            f'height="1024" viewBox="0 0 1024 1024">{content}</svg>')


def color(code):
    return 'srgb:' + ','.join(f'{int(code[i:i + 2], 16) / 255:.5f}'
                              for i in (1, 3, 5)) + ',1.00000'


def sky(high, low):
    return {'linear-gradient': [color(high), color(low)],
            'orientation': {'start': {'x': .5, 'y': 0},
                            'stop': {'x': .5, 'y': 1}}}


def draw():
    """The groups, the nearest first: (name, picture, is it glass?) of all
    their layers"""
    now = {name: [spot(point) for point in points]
           for name, points in lines(HIT).items()}
    x, y = now['body'][-1]
    head = (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{11 * SIZE * FAT:.1f}" '
            f'ry="{13 * SIZE * FAT:.1f}" fill="{BLACK}"/>')
    fists = ''.join(circle(now[name][-1], 7.4 * SIZE * FAT, BLACK)
                    for name in ('back_arm', 'front_arm'))
    colors = {'back': ORANGE, 'fron': BLUE, 'body': WHITE}
    return [
        [('bones', ''.join(bones(colors[name[:4]], now[name]) for name in (
            'back_arm', 'back_leg', 'body', 'front_leg', 'front_arm')),
          False)],
        [('fighter', band(x - 20, y - 12) + head + fists + ''.join(
            flesh(points, THICK[name]) for name, points in now.items()),
          True)],
        [('hit', hit() + trail(), False)],
        [('hills', hills(), True),
         ('sun', '<defs><linearGradient id="sun" x1="0" y1="0" x2="0" y2="1">'
          '<stop offset="0" stop-color="#ffc46e"/>'
          '<stop offset="1" stop-color="#ff6a38"/></linearGradient></defs>'
          + circle(SUN, 78 * SIZE, 'url(#sun)'), True),
         ('glow', light('glow', SUN, 620, '#ff8a4a', .9), False)]]


def write():
    shutil.rmtree(ICON, ignore_errors=True)
    (ICON / 'Assets').mkdir(parents=True)
    groups = []
    for layers in draw():
        for name, content, _ in layers:
            (ICON / f'Assets/{name}.svg').write_text(svg(content), 'utf-8')
        glass = any(one[2] for one in layers)
        groups.append({
            'layers': [{'image-name': f'{name}.svg', 'name': name,
                        'glass': glass} for name, _, glass in layers],
            'shadow': {'kind': 'neutral' if glass else 'none', 'opacity': .5},
            'specular': glass,
            'translucency': {'enabled': False, 'value': .5}})
    (ICON / 'icon.json').write_text(json.dumps({
        'fill-specializations': [
            {'value': sky('#33204f', '#d2562f')},
            {'appearance': 'dark', 'value': sky('#14122a', '#7a2f45')}],
        'groups': groups,
        'supported-platforms': {'squares': ['macOS']}}, indent=1), 'utf-8')


def picture(file, look='Default', size=824):
    """In a picture of 1024, an icon is 824 wide, and the rest is empty.
    look: Default, Dark, TintedLight, TintedDark, ClearLight, ClearDark"""
    xcode = pathlib.Path(subprocess.run(
        ['xcode-select', '-p'], capture_output=True, text=True,
        check=True).stdout.strip()).parent
    tool = (xcode / 'Applications/Icon Composer.app/Contents/Executables'
            / 'ictool')
    subprocess.run([
        str(tool), str(ICON), '--export-image', '--output-file', str(file),
        '--platform', 'macOS', '--rendition', look, '--width', str(size),
        '--height', str(size), '--scale', '1'], check=True,
        capture_output=True)
    with Image.open(file) as icon:
        # The usual colors of a screen, because Kivy knows only those
        profile = icon.info.get('icc_profile')
        icon = ImageCms.profileToProfile(
            icon.convert('RGBA'), ImageCms.ImageCmsProfile(io.BytesIO(profile)),
            ImageCms.createProfile('sRGB')) if profile else icon
        whole = Image.new('RGBA', (1024, 1024))
        whole.paste(icon, ((1024 - size) // 2,) * 2)
    whole.save(file, optimize=True)


if __name__ == '__main__':
    write()
    picture(HERE / 'movent.png')
    for look in sys.argv[2:]:       # To compare: a folder, and some looks
        picture(pathlib.Path(sys.argv[1]) / f'{look}.png', look)
