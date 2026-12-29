"""A photo or a video behind the bones, to copy a real move from.

A video is cut into single pictures first. They are saved in behind/, so the
editor can go to every moment quickly, and the original can be moved away.
"""
import json
import pathlib
import re
import shutil
import subprocess

from PIL import Image, ImageOps

FOLDER = pathlib.Path(__file__).parent / 'behind'
PHOTOS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.heic', '.tif', '.tiff'}
VIDEOS = {'.mp4', '.mov', '.m4v', '.avi', '.mkv', '.webm', '.gif', '.mpg',
          '.mpeg', '.3gp'}
FPS = 30
SECONDS = 60        # Of a longer video, only the first minute is used
HEIGHT = 720


class Problem(Exception):
    """Something the user can read"""


def load(path, folder=FOLDER):
    """
    Makes the pictures out of a photo or a video. It can take a while.

    Return:
        str: The name to open it with **Behind**.
    """
    path = pathlib.Path(path)
    kind = path.suffix.lower()
    if kind not in PHOTOS | VIDEOS:
        raise Problem(f'{path.name} is not a photo or a video that I know')
    if not path.is_file():
        raise Problem(f'{path} is not there')
    base = re.sub(r'[^a-z0-9]+', '_', path.stem.lower()).strip('_') or 'picture'
    name, number = base, 2
    while (folder / name).exists():
        name, number = f'{base}_{number}', number + 1
    new = folder / name
    new.mkdir(parents=True)
    try:
        info = (_photo if kind in PHOTOS else _video)(path, new)
        (new / 'info.json').write_text(json.dumps(info, indent=1))
    except BaseException:
        shutil.rmtree(new)      # Only half of it is there
        raise
    return name


def _photo(path, new):
    try:
        image = Image.open(path)
    except OSError:
        # Pillow can't read the photos of an iPhone, but a Mac can
        if not shutil.which('sips'):
            raise Problem(f'{path.name} can not be read. Save it as .jpg '
                          'first') from None
        copy = new / 'copy.png'
        subprocess.run(['sips', '-s', 'format', 'png', str(path), '--out',
                        str(copy)], capture_output=True)
        try:
            image = Image.open(copy)
            image.load()
        except OSError:
            raise Problem(f'{path.name} can not be read') from None
        copy.unlink()
    # A phone saves which side is up, and doesn't turn the photo
    image = ImageOps.exif_transpose(image).convert('RGB')
    image.thumbnail((2000, 1400))
    image.save(new / '00001.jpg', quality=90)
    return {'count': 1, 'fps': 0, 'width': image.width,
            'height': image.height}


def _video(path, new):
    program = shutil.which('ffmpeg')
    if not program:
        raise Problem('For videos, the program ffmpeg is needed. On a Mac: '
                      'brew install ffmpeg')
    result = subprocess.run(
        [program, '-nostdin', '-v', 'error', '-t', str(SECONDS), '-i',
         str(path), '-vf', f"fps={FPS},scale=-2:'min({HEIGHT},ih)'",
         '-q:v', '4', str(new / '%05d.jpg')], capture_output=True, text=True)
    files = sorted(new.glob('*.jpg'))
    if not files:
        raise Problem(f'{path.name} can not be read: '
                      + (result.stderr.strip().splitlines() or ['?'])[-1])
    with Image.open(files[0]) as image:
        width, height = image.size
    return {'count': len(files), 'fps': FPS, 'width': width, 'height': height}


def settings(name):
    """How it is placed at the start. It is saved in the move."""
    return {'name': name,
            'x': 0, 'y': -20,       # Middle and bottom, seen from the fighter
            'size': 370,            # Height
            'flip': False,
            'fighter': .5,          # 0: you see only the photo, 1: he is black
            'start': 0,             # Second in the video when the move starts
            'speed': 1}


class Behind:
    """The pictures of one photo or video"""

    def __init__(self, name, folder=FOLDER):
        self.name, self.folder = name, folder / name
        info = json.loads((self.folder / 'info.json').read_text())
        self.count, self.fps = info['count'], info['fps']
        self.width, self.height = info['width'], info['height']

    @property
    def is_video(self):
        return self.count > 1

    @property
    def seconds(self):
        return (self.count - 1) / self.fps if self.is_video else 0

    def number(self, place, time):
        """Which picture belongs to this time of the move, 0 is the first"""
        if not self.is_video:
            return 0
        second = place['start'] + time * place['speed']
        return max(0, min(self.count - 1, round(second * self.fps)))

    def file(self, number):
        return self.folder / f'{number + 1:05d}.jpg'

    def box(self, place):
        """left, bottom, width and height, seen from the fighter"""
        height = place['size']
        width = height * self.width / self.height
        return place['x'] - width / 2, place['y'], width, height


def zoom(place, factor, x, y):
    """Bigger or smaller. The point x, y stays where it is."""
    new = max(40, min(4000, place['size'] * factor))
    factor = new / place['size']
    place['size'] = new
    place['x'] = x + (place['x'] - x) * factor
    place['y'] = y + (place['y'] - y) * factor
