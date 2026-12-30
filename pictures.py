"""More pictures for a fighter: for example, an open hand instead of a fist.

A picture goes into the atlas of the game, and gets a hidden part in the file
with the bones. A pose can show it with "show". Every file that changes is kept
in the folder backup first.
"""
import io
import json
import math

from PIL import Image

from areas import NAME
from editing import Body
from send import as_text, write

GAP = 4
MOST_PARTS = 48         # As in KivEnt
LARGEST = 4096          # Many phones can't draw a bigger picture
ENDINGS = {'.png', '.webp'}     # Those that can be transparent


def places(body):
    """The pictures that can have another one: its image by its name"""
    found = {}
    for part in body.parts:
        if 'instead' not in part and not part.get('hidden'):
            found.setdefault(part['image'].split('/')[-1], part['image'])
    return found


def load(file, high):
    """Without the empty space around it. If its size is very different, it gets
    about as high as the usual one."""
    try:
        with Image.open(file) as image:
            image = image.convert('RGBA')
    except (OSError, ValueError, Image.DecompressionBombError):
        raise ValueError('This picture can not be opened') from None
    box = image.getchannel('A').getbbox()
    if box is None:
        raise ValueError('This picture is empty')
    if image.getchannel('A').getextrema()[0] > 250:
        raise ValueError('This picture has a background. Save it with a '
                         'transparent one, as PNG.')
    image = image.crop(box)
    if not .4 < image.height / high < 2.5:
        factor = high / image.height
        image = image.resize([max(round(side * factor), 1)
                              for side in image.size], Image.LANCZOS)
    return image


def free_place(boxes, size, page):
    """The lowest place where nothing is yet. The page can get higher."""
    w, h = size
    across = sorted({GAP} | {x + a + GAP for x, _, a, _ in boxes})
    up = sorted({GAP} | {y + b + GAP for _, y, _, b in boxes})
    for y in up:
        for x in across:
            if x + w + GAP <= page and all(
                    x >= a + c + GAP or a >= x + w + GAP
                    or y >= b + d + GAP or b >= y + h + GAP
                    for a, b, c, d in boxes):
                return x, y
    raise ValueError('This picture is too wide')


def add(opened, usual, name, file):
    """
    Args:
        opened: the character, see character.Opened

        usual: which picture it replaces, for example 'hand'

        name: for example 'open'

        file: the picture. It has to lie like the usual one: the arm comes
        from the left.

    Return:
        The names of the new parts, for example open_hand_front.
    """
    if not NAME.fullmatch(name):
        raise ValueError('Use small letters, numbers and _ in the name, for '
                         'example open')
    if name in ('show', 'hide'):
        raise ValueError(f'{name} means something else. Use another name.')
    bones = json.loads(opened.file.read_text('utf-8'))
    atlas = json.loads(opened.atlas_file.read_text('utf-8'))
    parts, image = bones['parts'], f'{usual}_{name}'
    before = [part for part in parts if part['image'] == usual
              and 'instead' not in part and not part.get('hidden')]
    if any(image in inside for inside in atlas.values()) or any(
            part.get('name') == f'{name}_{part.get("instead")}'
            and part.get('instead') in {
                one.get('name', one['bone']) for one in before}
            for part in parts):
        raise ValueError(f'There already is a picture {name}')
    if len(parts) + len(before) > MOST_PARTS:
        raise ValueError(f'A character can not have more than {MOST_PARTS} '
                         'pictures')
    page = next(page for page, inside in atlas.items() if usual in inside)
    inside = atlas[page]
    sharp = inside[usual][2] / before[0]['width']   # Pixels for one of the game
    picture = load(file, inside[usual][3])
    with Image.open(opened.atlas_file.parent / page) as old:
        old = old.convert('RGBA')
    x, y = free_place(inside.values(), picture.size, old.width)
    high = y + picture.height + GAP
    if high > old.height:
        if math.log2(old.height).is_integer():
            high = 2 ** math.ceil(math.log2(high))
        if high > LARGEST:
            raise ValueError('There is no room for more pictures')
    else:
        high = old.height
    # Kivy counts from the bottom, so the others stay where they are
    new = Image.new('RGBA', (old.width, high), old.getpixel((0, 0))[:3] + (0,))
    new.paste(old, (0, high - old.height))
    new.paste(picture, (x, high - y - picture.height))
    inside[image] = [x, y, *picture.size]
    w, h = (round(side / sharp, 2) for side in picture.size)
    added = []
    for part in before:
        there = part.get('name', part['bone'])
        added.append({
            'name': f'{name}_{there}', 'bone': part['bone'], 'image': image,
            # The arm goes on where it did before
            'x': round(part.get('x', 0) - part['width'] / 2 + w / 2, 2),
            'y': part.get('y', 0), 'width': w, 'height': h, 'hidden': True,
            'instead': there})
        parts.insert(parts.index(part) + 1, added[-1])
    data = io.BytesIO()
    new.save(data, 'PNG', optimize=True)
    write(opened.atlas_file.parent / page, data.getvalue())
    write(opened.atlas_file, as_text(atlas))
    write(opened.file, as_text(bones))
    _take(opened, atlas, added)
    return [part['name'] for part in added]


def _take(opened, atlas, added=(), gone=()):
    """The open character gets the same, and what isn't saved yet stays"""
    parts = opened.body.parts
    parts[:] = [part for part in parts if part.get('name') not in gone]
    for part in added:
        i = next(i for i, one in enumerate(parts)
                 if one.get('name', one['bone']) == part['instead'])
        parts.insert(i + 1, part)
    opened.atlas = atlas


def same(body, name):
    """All parts with the picture of this one"""
    image = next(part['image'] for part in body.parts
                 if part.get('name') == name)
    return image, {part['name'] for part in body.parts
                   if part['image'] == image and 'instead' in part}


def used_by(opened, names):
    """The files of the moves that show one of these parts"""
    found = []
    for file in sorted(opened.moves.glob('*.json')):
        try:
            data = json.loads(file.read_text('utf-8'))
            if any(names & set(pose.get('show') or {})
                   for pose in data['poses']):
                found.append(file)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    return found


def remove(opened, name):
    """Takes a picture away, also out of the moves. The usual one is seen
    there again."""
    image, gone = same(opened.body, name)
    files = used_by(opened, gone)
    bones = json.loads(opened.file.read_text('utf-8'))
    atlas = json.loads(opened.atlas_file.read_text('utf-8'))
    bones['parts'] = [part for part in bones['parts']
                      if part.get('name') not in gone]
    # The moves come first: the game stops if a move shows what isn't there
    left = Body(bones)
    for file in files:
        data = json.loads(file.read_text('utf-8'))
        for pose in data['poses']:
            show = left.known(pose.pop('show', None) or {})
            if show:
                pose['show'] = show
        write(file, as_text(data))
    write(opened.file, as_text(bones))
    for inside in atlas.values():
        inside.pop(image, None)
    write(opened.atlas_file, as_text(atlas))
    _take(opened, atlas, gone=gone)
    return gone
