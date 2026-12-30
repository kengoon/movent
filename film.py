"""
Makes a GIF or a video of a move. It shows only the fighter, and the other one
if there is one: no dots, no touch areas, and never the photo or the video
behind them, because that can be somebody else's.
"""
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
from collections import namedtuple

from kivy.graphics import Canvas, ClearBuffers, ClearColor, Fbo
from kivy.metrics import dp
from PIL import Image

import hearing
from playing import WAIT, Playing, Row
from stage import Stage

KINDS = {'GIF': '.gif', 'Video': '.mp4'}
FPS = {'.gif': 25, '.mp4': 60}
HEIGHT = {'.gif': 480, '.mp4': 720}
SHARP = 2           # It is drawn so many times bigger, so the edges are smooth
LEAST = 3           # Seconds of a video. Short moves are shown several times.
NARROW, WIDE = 1, 16 / 9
NO_FFMPEG = ('For a video, the program ffmpeg is needed. On a Mac: brew install '
             'ffmpeg. A GIF works without it.')

# Everything that is drawn at one moment
# hit: what hits just now, or None. shown: see editing.is_seen
Moment = namedtuple(
    'Moment', 'spots way shown other other_way other_shown hit')


class Problem(Exception):
    """It can't be made. The text is for the person who uses Movent."""


def folder(found=None):
    """The last one, or the one of the computer for videos"""
    home = pathlib.Path.home()
    for place in found and pathlib.Path(found), home / 'Movies', home / 'Videos':
        if place and place.is_dir():
            return place
    return home


def short(folder):
    """~/Movies is easier to read than the whole way"""
    try:
        return f'~/{pathlib.Path(folder).relative_to(pathlib.Path.home())}'
    except ValueError:
        return str(folder)


def good_name(name):
    """Names of moves from Rigby2D can have big letters and spaces"""
    return bool(re.fullmatch(r'\w[\w \-]*', name))


def free_name(folder, name, ending):
    """Never the name of a file that is already there"""
    file, number = folder / (name + ending), 2
    while file.exists():
        file, number = folder / f'{name}_{number}{ending}', number + 1
    return file


def watch(document, partner, fps, row=None, soon=False, skin='default'):
    """All moments of the move, or of a row of moves"""
    playing = Row(document, row, partner, soon) if row else (
        Playing(document, partner))
    loop = document.loop and not row
    in_place = loop and not partner
    if loop:
        count = max(round(document.length * fps), 2)
        dt = document.length / count
        if in_place:
            # The loose bones already swing, so the end fits to the start
            for _ in range(count):
                playing.step(dt)
    else:
        length = playing.seconds if row else document.length
        count, dt = math.ceil((length + WAIT) * fps), 1 / fps
    moments = []
    for i in range(count):
        # The first picture is the start, if nothing was played before
        if i or in_place:
            playing.step(dt)
        else:
            playing.hits = not row and playing.impact == 0
        if not loop and playing.rounds:
            break           # That is already the next round
        other = partner and partner.player
        moments.append(Moment(
            playing.spots, 0 if in_place else playing.way, playing.shown(skin),
            other and other.spots, other.way if other else 0,
            other and partner.shown(), playing.hits and playing.hit or None))
    return moments


class Actor:
    """What the stage wants to know from the editor"""
    has_picture = shows_areas = has_dots = moves_picture = False
    playing = True

    def __init__(self, editor):
        self.document, self.body = editor.document, editor.body
        self.images, self.skin = editor.images, editor.skin
        self.has_sword, self.size_of_body = (
            editor.has_sword, editor.size_of_body)
        self.has_partner = editor.has_partner
        self.partner = editor.partner if editor.has_partner else None
        self.can_edit = editor.can_edit
        self.row = editor.row_names()
        self.soon = editor.soon
        self.spots, self.moment = {}, None

    def go(self, moment):
        self.moment = moment
        self.spots = moment.spots

    def shown(self):
        return self.moment.shown


class FilmStage(Stage):
    """The same drawing as in the window, but only what belongs to the film"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # That of the window hides what is outside, but a frame too late
        self.canvas = Canvas()

    def fit(self, *_):
        """The film says what is seen, see frame"""

    def draw_grid(self):
        self.grid = 0       # No lines, only the ground
        super().draw_grid()

    def draw_partner(self):
        partner, moment = self.editor.partner, self.editor.moment
        self.draw_body(moment.other, (1, 1, 1, 1), lambda x, y: self.beside(
            *partner.place(x, y, moment.other_way)), moment.other_shown)

    def edges(self, moments):
        """left, bottom, right and top of all that is ever seen"""
        actor, points = self.editor, []
        for moment in moments:
            actor.go(moment)
            for _, corners in self.seen_parts(moment.spots, actor.shown(),
                                              actor.has_sword):
                points += [(x + moment.way, y) for x, y in corners]
            if moment.other:
                for _, corners in self.seen_parts(
                        moment.other, moment.other_shown, False):
                    points += [actor.partner.place(x, y, moment.other_way)
                               for x, y in corners]
        across, up = zip(*points)
        return min(across), min(*up, 0), max(across), max(up)

    def frame(self, moments, height):
        """Everything fits in, with some room around it"""
        left, bottom, right, top = self.edges(moments)
        tall = (top - bottom) * 1.2
        wide = max((right - left) + .2 * (top - bottom), tall * NARROW)
        if wide > tall * WIDE:
            tall = wide / WIDE
        # The width of a video has to be an even number
        step = 2 * SHARP
        width = step * round(height * wide / tall / step)
        self.pos, self.size = (0, 0), (width, height)
        self.zoom = height / tall
        middle = (left + right) / 2
        ground = (tall - (top - bottom)) / 2 - bottom
        if tall > (top - bottom) * 1.2:
            ground = .1 * (top - bottom) - bottom + (
                tall - (top - bottom) * 1.2) * .3
        self.origin = [.5 - middle * self.zoom / width,
                       ground * self.zoom / dp(1)]


class Film:
    """
    Makes the file, one picture after the other, so the window doesn't stand
    still:

        for part in Film(editor, file).make():      # From 0 to 1
            ...

    If you stop in the middle, or if something goes wrong, there is no file.
    """

    def __init__(self, editor, file, with_sound=True):
        self.file, self.ending = pathlib.Path(file), pathlib.Path(file).suffix
        self.program = shutil.which('ffmpeg')
        if self.ending == '.mp4' and not self.program:
            raise Problem(NO_FFMPEG)
        self.with_sound = with_sound
        self.actor = Actor(editor)
        self.fps = FPS[self.ending]

    def make(self):
        actor = self.actor
        self.moments = watch(
            actor.document, actor.partner, self.fps, actor.row, actor.soon,
            actor.skin)
        self.stage = FilmStage(editor=actor)
        self.stage.frame(self.moments, HEIGHT[self.ending] * SHARP)
        self.size = tuple(int(side) for side in self.stage.size)
        self.fbo = Fbo(size=self.size)
        with self.fbo:
            ClearColor(0, 0, 0, 1)
            ClearBuffers()
        self.fbo.add(self.stage.canvas)
        done = False
        try:
            yield from (self.gif if self.ending == '.gif' else self.video)()
            done = True
        finally:
            if not done:
                self.file.unlink(missing_ok=True)

    def pixels(self, moment):
        """The rows are upside down"""
        self.actor.go(moment)
        self.stage.way = moment.way
        self.stage.draw()
        self.fbo.ask_update()
        self.fbo.draw()
        return self.fbo.pixels

    def picture(self, moment):
        image = Image.frombytes('RGBA', self.size, self.pixels(moment))
        return image.convert('RGB').transpose(Image.FLIP_TOP_BOTTOM).resize(
            [side // SHARP for side in self.size], Image.LANCZOS)

    def gif(self):
        # All pictures have the same 256 colors, or it flickers
        some = [self.picture(self.moments[i * (len(self.moments) - 1) // 3])
                for i in range(4)]
        w, h = some[0].size
        colors = Image.new('RGB', (w, 4 * h))
        for i, image in enumerate(some):
            colors.paste(image, (0, i * h))
        colors = colors.quantize(256)
        images = []
        for i, moment in enumerate(self.moments):
            images.append(self.picture(moment).quantize(
                palette=colors, dither=Image.Dither.NONE))
            yield .9 * (i + 1) / len(self.moments)
        try:
            images[0].save(self.file, save_all=True, append_images=images[1:],
                           duration=round(1000 / self.fps), loop=0)
        except OSError as error:
            raise Problem(f'It can not be saved: {error.strerror or error}')
        yield 1

    def video(self):
        count = len(self.moments)
        times = max(math.ceil(LEAST * self.fps / count), 1)
        w, h = self.size
        command = [
            self.program, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt',
            'rgba', '-s', f'{w}x{h}', '-r', str(self.fps), '-i', '-']
        with tempfile.TemporaryDirectory() as place:
            hits = [(i / self.fps, moment.hit)
                    for i, moment in enumerate(self.moments) if moment.hit]
            sound = []
            if self.with_sound and hits:
                track = pathlib.Path(place) / 'hits.wav'
                hearing.write_track(
                    track, times * count / self.fps,
                    [(time + again * count / self.fps, hit)
                     for again in range(times) for time, hit in hits])
                command += ['-i', str(track)]
                sound = ['-c:a', 'aac', '-b:a', '160k']
            look = (f'vflip,scale={w // SHARP}:{h // SHARP}:flags=lanczos:'
                    f'out_color_matrix=bt709,format=yuv420p,loop=loop={times - 1}:size={count}')
            command += [
                '-vf', look, '-c:v', 'libx264', '-preset', 'medium', '-crf',
                '18', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                '-color_primaries', 'bt709', '-color_trc', 'bt709', *sound, '-movflags',
                '+faststart', str(self.file)]
            errors = open(pathlib.Path(place) / 'errors.txt', 'w+b')
            work = subprocess.Popen(command, stdin=subprocess.PIPE,
                                    stdout=subprocess.DEVNULL, stderr=errors)
            try:
                try:
                    for i, moment in enumerate(self.moments):
                        work.stdin.write(self.pixels(moment))
                        yield .9 * (i + 1) / count
                    work.stdin.close()
                except OSError:
                    pass        # It has stopped. Below, it says why.
                while work.poll() is None:
                    yield .95
                if work.returncode:
                    errors.seek(0)
                    text = errors.read().decode('utf-8', 'replace').strip()
                    raise Problem('The video can not be made: '
                                  + (text.splitlines() or ['?'])[0])
            finally:
                if work.poll() is None:
                    work.kill()
                    work.wait()
                errors.close()
        yield 1
