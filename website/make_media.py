"""Makes the pictures and the videos of the website and the README. It starts
Movent, clicks by itself, and records the window.

    python website/make_media.py            # All of them
    python website/make_media.py kick start # Only these

It needs ffmpeg. Your own settings, characters and drafts are not touched.
"""
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MEDIA = HERE / 'media'
FPS = 20
SCENES = {}


def scene(function):
    SCENES[function.__name__] = function
    return function


class Camera:
    """Takes pictures and videos of the window"""

    def pixels(self):
        from kivy.core.window import Window
        from kivy.graphics.opengl import (
            GL_RGBA, GL_UNSIGNED_BYTE, glFinish, glReadPixels)
        Window.dispatch('on_draw')
        glFinish()
        w, h = (int(side) for side in Window.size)
        return w, h, bytes(glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE))

    def picture(self, name, box=None):
        """box: left, top, right and bottom as parts of the window"""
        from PIL import Image
        w, h, data = self.pixels()
        image = Image.frombytes('RGBA', (w, h), data).convert('RGB')
        image = image.transpose(Image.FLIP_TOP_BOTTOM)
        if box:
            image = image.crop([round(side * part) for side, part in zip(
                (w, h, w, h), box)])
        if image.width > 1600:
            image = image.resize(
                (1600, round(image.height * 1600 / image.width)),
                Image.LANCZOS)
        image.save(MEDIA / f'{name}.webp', quality=88, method=6)
        print('made', name)

    def begin(self, name, wide=1280, fps=FPS):
        w, h, _ = self.pixels()
        self.name = name
        self.film = subprocess.Popen(
            ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo',
             '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
             '-vf', f'vflip,scale={wide}:-2:flags=lanczos', '-c:v', 'libx264',
             '-preset', 'slow', '-crf', '23', '-pix_fmt', 'yuv420p',
             '-movflags', '+faststart', str(MEDIA / f'{name}.mp4')],
            stdin=subprocess.PIPE)

    def shoot(self):
        self.film.stdin.write(self.pixels()[2])

    def end(self, gif=0):
        """gif: how wide the GIF is that you get too"""
        self.film.stdin.close()
        self.film.wait()
        if gif:
            subprocess.run(
                ['ffmpeg', '-y', '-loglevel', 'error', '-i',
                 str(MEDIA / f'{self.name}.mp4'), '-vf',
                 f'fps=15,scale={gif}:-1:flags=lanczos,split[a][b];'
                 '[a]palettegen=max_colors=96[p];[b][p]paletteuse='
                 'dither=bayer:bayer_scale=4:diff_mode=rectangle',
                 str(MEDIA / f'{self.name}.gif')], check=True)
        print('made', self.name, 'video')


class Mouse:
    """A mouse pointer that everybody can see in the video"""

    def __init__(self):
        from kivy.core.window import Window
        self.window, self.x, self.y, self.down = Window, 0, 0, False

    def draw(self):
        from kivy.graphics import Color, Ellipse, Line, Mesh
        from kivy.metrics import dp
        canvas = self.window.canvas.after
        canvas.remove_group('mouse')
        with canvas:
            if self.down:
                Color(1, .85, .3, .45, group='mouse')
                Ellipse(pos=(self.x - dp(16), self.y - dp(16)),
                        size=(dp(32), dp(32)), group='mouse')
            shape = [(0, 0), (0, -19), (4.6, -15), (8, -22), (11, -20.6),
                     (7.8, -14), (13.5, -13.5)]
            points = [(self.x + dp(x), self.y + dp(y)) for x, y in shape]
            Color(0, 0, 0, 1, group='mouse')
            Line(points=[n for point in points for n in point], close=True,
                 width=dp(1.6), group='mouse')
            Color(1, 1, 1, 1, group='mouse')
            for corners in (0, 1, 2), (0, 2, 5), (0, 5, 6), (2, 3, 4), (
                    2, 4, 5):
                Mesh(vertices=[n for i in corners
                               for n in (*points[i], 0, 0)],
                     indices=(0, 1, 2), mode='triangles', group='mouse')

    def hide(self):
        self.window.canvas.after.remove_group('mouse')

    def go(self, x, y, seconds=.6):
        """Goes there softly. One yield is one picture."""
        a, b = self.x, self.y
        count = max(round(seconds * FPS), 1)
        for i in range(1, count + 1):
            part = i / count
            part = part * part * (3 - 2 * part)
            self.x, self.y = a + (x - a) * part, b + (y - b) * part
            self.draw()
            yield

    def to(self, widget, seconds=.6):
        x, y = widget.to_window(*widget.center)
        yield from self.go(x, y, seconds)


def wait(seconds):
    for _ in range(round(seconds * FPS)):
        yield


class Studio:
    """Movent, with a copy of the examples"""

    def __init__(self, folder, look='dark', name='kick', start=None):
        import behind
        import character
        import drafts
        import send
        import settings
        self.home = pathlib.Path(tempfile.mkdtemp()).resolve() / 'games'
        self.home.mkdir()
        # The start screen shows ~/games, and not a long folder
        pathlib.Path.home = lambda: self.home.parent
        settings.FILE = self.home.parent / 'settings.json'
        settings.write(look=look)
        character.RECENT = self.home.parent / 'recent.json'
        character.PLACES = self.home.parent / 'places.json'
        drafts.FOLDER = self.home.parent / 'drafts'
        behind.FOLDER = self.home.parent / 'behind'
        behind.Behind.__init__.__defaults__ = (behind.FOLDER,)
        behind.load.__defaults__ = (behind.FOLDER,)
        for one in 'fighter_game', 'rigby2d_fighter':
            shutil.copytree(ROOT / 'examples' / one, self.home / one)
        found = character.nearby
        character.nearby = lambda: found(self.home, self.home / 'none')
        send.choose_game(self.home / 'fighter_game')

        import editor
        import hearing
        from kivy.clock import Clock
        from splash import KickSplash
        from widgets import Splash, Tip
        # Your own mouse could be above a button
        Tip.soon = lambda *_: None
        Splash.volume, KickSplash.sounds = 0, {}
        hearing.Hearing.play = lambda *_: None
        self.camera, self.mouse = Camera(), Mouse()
        self.app = editor.EditorApp(folder and self.home / folder, name)
        self.start, self.folder = start, folder
        self.clock = Clock

    def record(self, story):
        """story: a function that yields once for every picture"""
        def begin(_):
            editor = self.app.editor
            if self.folder and not editor:      # The computer is busy
                self.clock.schedule_once(begin, .5)
                return
            if editor:
                self.clock.unschedule(editor.tick)
            self.story = story(self, editor)
            self.clock.schedule_interval(step, 0)

        def step(_):
            try:
                next(self.story)
            except StopIteration:
                self.app.stop()
                return False
        self.clock.schedule_once(begin, 3.2)
        self.app.run()
        shutil.rmtree(self.home.parent)

    def film(self, steps):
        for _ in steps:
            yield           # Kivy draws the change first
            self.camera.shoot()

    def play(self, seconds):
        editor = self.app.editor
        if not editor.playing:
            editor.play()
        for _ in range(round(seconds * FPS)):
            editor.tick(1 / FPS)
            yield

    def dot(self, name):
        """The dot of the fighter with this name, and where it is"""
        stage = self.app.editor.ids.stage
        for handle, (x, y) in stage.dots():
            if handle[0].startswith(name):
                return handle, *stage.to_window(x, y)
        raise KeyError(name)

    def drag(self, name, x, y, seconds=.8):
        """Goes to a dot, and drags it: x, y in steps of the fighter"""
        editor, mouse = self.app.editor, self.mouse
        stage = editor.ids.stage
        handle, a, b = self.dot(name)
        yield from mouse.go(a, b, .5)
        stage.hover = handle
        stage.redraw()
        yield from wait(.15)
        mouse.down = True
        editor.begin_change()
        stage.dragged = handle
        p, q = stage.to_body(*stage.to_widget(a, b))
        for _ in mouse.go(a + x * stage.zoom, b + y * stage.zoom, seconds):
            u, v = stage.to_body(*stage.to_widget(mouse.x, mouse.y))
            editor.drag(handle, u, v)
            yield
        mouse.down = False
        stage.dragged = stage.hover = None
        mouse.draw()
        editor.show()
        yield from wait(.15)

    def click(self, widget, do=None):
        yield from self.mouse.to(widget)
        self.mouse.down = True
        self.mouse.draw()
        yield from wait(.15)
        self.mouse.down = False
        self.mouse.draw()
        if do:
            do()
        yield from wait(.25)

    def seek(self, time):
        """Clicks in the timeline"""
        editor = self.app.editor
        line = editor.ids.timeline
        yield from self.mouse.go(
            line.to_window(line.x_of(time), 0)[0],
            line.to_window(0, line.top - line.height * .16)[1], .5)
        editor.seek(time)
        yield from wait(.25)


def button(root, text='', icon=''):
    """The button with this text or icon"""
    from kivy.core.window import Window
    from widgets import FlatButton
    for top in root, *Window.children:
        for widget in top.walk():
            if isinstance(widget, FlatButton) and (
                    text and widget.text == text or
                    icon and widget.icon == icon and not text):
                return widget
    raise KeyError(text or icon)


# Pictures

@scene
def start():
    """The first window, in dark and light"""
    def story(studio, _):
        yield from wait(.3)
        studio.camera.picture('start')
    Studio(None).record(story)


def looks(look):
    def story(studio, editor):
        editor.go(.31)
        yield from wait(.4)
        studio.camera.picture(f'editor_{look}')
    Studio('fighter_game', look).record(story)


@scene
def dark():
    looks('dark')


@scene
def light():
    looks('light')


@scene
def parts():
    """Every part of the window, and some moves"""
    def story(studio, editor):
        shot = studio.camera.picture
        editor.go(.31)
        yield from wait(.3)
        from kivy.core.window import Window

        def box(widget, more=0):
            w, h = Window.size
            x, y = widget.to_window(*widget.pos)
            return (max(x - more, 0) / w, max(1 - (y + widget.height + more)
                                              / h, 0),
                    min(x + widget.width + more, w) / w,
                    min(1 - (y - more) / h, 1))
        bar = editor.children[-1]
        shot('part_top', box(bar))
        shot('part_moves', box(editor.ids.moves.parent))
        shot('part_stage', box(editor.ids.stage))
        shot('part_settings', box(editor.ids.settings))
        line = box(editor.ids.timeline)
        shot('part_timeline', (0, line[1] - .05, 1, 1))
        for name, time in (('hammer', .34), ('slash', .3), ('walk', .2),
                           ('fall', .4), ('cross', .22)):
            editor.open(name)
            editor.go(time)
            editor.shows_areas = name == 'cross'
            yield from wait(.3)
            shot(f'move_{name}', box(editor.ids.stage))
        editor.shows_areas = False
        editor.open('kick')
        editor.ask_new()
        yield from wait(.6)
        shot('ask_new')
        editor.popup.dismiss()
        yield from wait(.4)
        editor.ask_rename()
        yield from wait(.6)
        shot('ask_rename')
        editor.popup.dismiss()
        yield from wait(.4)
        editor.ask_delete()
        yield from wait(.6)
        shot('ask_delete')
    Studio('fighter_game').record(story)


@scene
def ways():
    """The same kick, first even, and then with Explode"""
    def story(studio, editor):
        shot, ids = studio.camera.picture, editor.ids
        kick = json.loads((studio.home / 'fighter_game/moves/kick.json'
                           ).read_text())['poses']
        near = [min(kick, key=lambda pose: abs(pose['time'] - time))
                for time in (0, .18, .32)]
        editor.document.new('my_kick')
        editor.document.data['poses'] = [
            {'time': time} | editor.body.full(pose) for time, pose in zip(
                (0, .3, .6, .7, 1.1), (*near, near[2], near[0]))]
        editor.document.set_hit('foot_back', 1, .6)
        editor.say('my_kick is open. Drag the dots.')
        editor.go(.3)
        yield from wait(.4)

        def steps():
            yield from studio.play(3.2)
            editor.stop()
            yield from studio.seek(.3)
            x, y = ids.way.to_window(ids.way.x + ids.way.width * .88,
                                     ids.way.center_y)
            yield from studio.mouse.go(x, y, .6)
            editor.set_way('Explode')
            yield from wait(1)
            studio.mouse.hide()
            yield from studio.play(3.2)
            editor.stop()
        studio.camera.begin('ways')
        yield from studio.film(steps())
        studio.camera.end()
        yield from wait(.3)
        shot('ways')
        from kivy.core.window import Window
        w, h = Window.size
        line = ids.timeline
        shot('part_ways', (0, 1 - (line.y + line.height) / h, 1,
                           1 - line.y / h))
    Studio('fighter_game').record(story)


@scene
def gif():
    """The question, and a GIF that Movent has made"""
    def story(studio, editor):
        import film
        import settings
        yield from wait(.5)
        (studio.home.parent / 'Movies').mkdir()
        editor.ask_film()
        yield from wait(.5)
        studio.camera.picture('ask_film')
        editor.popup.dismiss()
        editor.has_partner = True
        yield from wait(.2)
        for _ in film.Film(editor, MEDIA / 'saved_kick.gif').make():
            pass
        settings.write(films=None)
    Studio('fighter_game').record(story)


def scroll_to(editor, title):
    """A section of the settings comes to the top. Do it twice: the first
    time, it can still be folded."""
    from widgets import Section
    found = next(widget for widget in editor.ids.settings.walk()
                 if isinstance(widget, Section) and widget.title == title)
    found.opened = True
    settings, inside = editor.ids.settings, editor.ids.settings.children[0]
    room = inside.height - settings.height
    settings.scroll_y = min(max(
        1 - (inside.height - found.top) / room, 0), 1)
    return found


@scene
def pictures():
    """Her hands are open"""
    def story(studio, editor):
        editor.open('block')
        editor.go(editor.document.poses[1]['time'])
        yield from wait(.4)
        for _ in range(2):
            scroll_to(editor, 'Pictures')
            yield from wait(.4)
        studio.camera.picture('pictures')
    Studio('fighter_game').record(story)


@scene
def combo():
    """Three moves in a row"""
    def story(studio, editor):
        import film
        editor.open('jab')
        editor.has_partner = True
        editor.set_far(128)
        editor.row = ['jab', 'cross', 'kick', 'Nothing']
        editor.in_row = True
        yield from wait(.8)
        for _ in range(2):
            scroll_to(editor, 'Several moves in a row')
            yield from wait(.4)
        studio.camera.picture('row')
        for _ in film.Film(editor, MEDIA / 'combo.gif').make():
            pass
    Studio('fighter_game').record(story)


@scene
def partner():
    """Someone to hit: too far away, and then close enough"""
    def story(studio, editor):
        shot, stage = studio.camera.picture, editor.ids.stage
        editor.go(.31)
        editor.has_partner = True
        editor.set_far(250)
        yield from wait(.5)
        shot('partner_far')

        def steps():
            yield from studio.play(1.6)
            editor.stop()
            mouse = studio.mouse
            x, y = stage.to_window(*stage.beside(250, 190))
            yield from mouse.go(x, y, .6)
            mouse.down = True
            stage.dragged = 'partner'
            for _ in mouse.go(x - 45 * stage.zoom, y, 1):
                editor.set_far(250 + (mouse.x - x) / stage.zoom)
                yield
            mouse.down = False
            stage.dragged = None
            stage.fit()
            mouse.draw()
            editor.show()
            yield from wait(.6)
            mouse.hide()
            yield from studio.play(3.4)
            editor.stop()
        studio.camera.begin('partner')
        yield from studio.film(steps())
        studio.camera.end()
        editor.go(.31)
        yield from wait(.4)
        shot('partner')
    Studio('fighter_game').record(story)


@scene
def swap():
    """The kick with the back leg gets one with the front leg"""
    def story(studio, editor):
        from kivy.uix.scrollview import ScrollView
        shot = studio.camera.picture

        def steps():
            yield from studio.play(2.6)
            editor.stop()
            yield from studio.seek(.31)
            yield from wait(.6)
            press = [one for one in editor.ids.settings.walk()
                     if getattr(one, 'icon', '') == 'swap'][-1]
            scroll = press
            while not isinstance(scroll, ScrollView):
                scroll = scroll.parent
            scroll.scroll_to(press, padding=60, animate=False)
            yield from wait(.6)
            yield from studio.click(press, editor.swap_move)
            yield from wait(1)
            studio.mouse.hide()
            yield from studio.play(3.4)
            editor.stop()
        editor.ids.speed.value = 'Half'
        editor.go(.31)
        yield from wait(.4)
        studio.camera.begin('swap')
        yield from studio.film(steps())
        studio.camera.end()
        editor.go(.31)
        yield from wait(.4)
        shot('swap')
    Studio('fighter_game').record(story)


@scene
def zoom():
    """Closer to the fists, and one of them is turned"""
    def story(studio, editor):
        stage, shot = editor.ids.stage, studio.camera.picture
        editor.open('stand')

        def steps():
            yield from wait(.6)
            _, x, y = studio.dot('Front hand')
            yield from studio.mouse.go(x, y, .7)
            for _ in range(round(1.3 * FPS)):
                stage.go_closer(4 ** (1 / (1.3 * FPS)), *stage.to_widget(x, y))
                yield
            yield from wait(.5)
            yield from studio.drag('Front fist', -14, 16, 1)
            yield from wait(.6)
            shot('zoom')
            yield from studio.click(button(editor, '400 %'), stage.show_all)
            yield from wait(1)
        yield from wait(.3)
        studio.camera.begin('zoom')
        yield from studio.film(steps())
        studio.camera.end()
    Studio('fighter_game').record(story)


@scene
def areas():
    """The touch area of the head gets smaller, and that of the chest moves"""
    def story(studio, editor):
        import editing
        shot, stage = studio.camera.picture, editor.ids.stage

        def place(end):
            area = editor.document.area(editor.area)
            spot = editor.body.places(editor.pose)[area['bone']]
            along = area[end] if end != 'all' else (
                area['start'] + area['end']) / 2
            return stage.to_window(*stage.to_screen(*editing.Body.point(
                spot, along, area.get('y', 0))))

        def drag(end, x, y):
            """x, y: along the bone, and to its side"""
            mouse, area = studio.mouse, editor.document.area(editor.area)
            spot = editor.body.places(editor.pose)[area['bone']]
            yield from mouse.go(*place(end), .6)
            mouse.down = True
            editor.begin_area()
            first = editing.Body.local(
                spot, *stage.to_body(*stage.to_widget(mouse.x, mouse.y)))
            a, b = stage.to_window(*stage.to_screen(*editing.Body.point(
                spot, first[0] + x, first[1] + y)))
            for _ in mouse.go(a, b, .9):
                here = editing.Body.local(
                    spot, *stage.to_body(*stage.to_widget(mouse.x, mouse.y)))
                editor.document.drag_area(
                    editor.area, end, *(here if end != 'all' else
                                        (here[0] - first[0],
                                         here[1] - first[1])))
                first = here
                editor.show()
                yield
            mouse.down = False

        def steps():
            yield from wait(.4)
            yield from studio.click(editor.ids.area_title.children[-1],
                                    lambda: setattr(editor, 'shows_areas',
                                                    True))
            yield from wait(.8)
            yield from drag('end', 16, 0)
            yield from wait(.2)
            yield from drag('end', -20, 0)
            yield from wait(.5)
            yield from studio.mouse.go(*place('all'), .2)
            editor.select_area('Chest')
            yield from drag('all', 0, -4)
            yield from wait(.3)
            editor.select_area('Head')
            studio.mouse.hide()
            yield from wait(.4)
            shot('areas')
            yield from wait(.4)
            yield from studio.play(2.2)
            editor.stop()
        editor.go(.31)
        editor.ids.speed.value = 'Half'
        yield from wait(.3)
        studio.camera.begin('areas')
        yield from studio.film(steps())
        studio.camera.end()
    Studio('fighter_game').record(story)


@scene
def several():
    """Four poses are chosen, and the hips go lower in all of them"""
    def story(studio, editor):
        line, shot = editor.ids.timeline, studio.camera.picture
        times = [pose['time'] for pose in editor.document.poses]

        def steps():
            yield from studio.seek(times[2])
            yield from studio.mouse.go(
                *line.to_window(line.x_of(times[5]), line.row(0)), .7)
            studio.mouse.down = True
            editor.choose_pose(5, True)
            yield from wait(.3)
            studio.mouse.down = False
            yield from wait(1)
            yield from studio.drag('Hips', -6, -26, 1.4)
            yield from wait(.8)
            shot('several')
            studio.mouse.hide()
            yield from studio.play(2.6)
            editor.stop()
        yield from wait(.3)
        studio.camera.begin('several')
        yield from studio.film(steps())
        studio.camera.end()
    Studio('fighter_game').record(story)


@scene
def rigby():
    """A character from Rigby2D"""
    def story(studio, editor):
        shot = studio.camera.picture
        editor.go(.32)
        yield from wait(.3)
        shot('rigby')
        editor.document.set_hit('foot_back', 1, .3)
        editor.area = 'head'
        editor.show()
        yield from wait(.3)
        shot('rigby_areas')
        editor.skin = 'trousers'
        editor.shows_areas = False
        yield from wait(.3)
        shot('rigby_clothes')
        editor.skin = 'default'
        editor.shows_areas = True
        editor.ask_send()
        yield from wait(.6)
        shot('ask_send')
        editor.popup.dismiss()
        yield from wait(.4)
        editor.ask_send_all()
        yield from wait(.6)
        shot('ask_send_all')
        editor.popup.dismiss()
        yield from wait(.4)
        import send
        family = send.Family(editor.document, send.game(), 'ninja')
        editor.send_family(family)
        yield from wait(.8)
        shot('code_lines')
    Studio('rigby2d_fighter').record(story)


def film_of_a_kick(file):
    """A small film with a kick, as if somebody had filmed it"""
    from PIL import Image, ImageDraw, ImageFilter
    from editing import Body, Document
    game = ROOT / 'examples/fighter_game'
    body = Body(game / 'assets/fighter.json')
    page = Image.open(game / 'assets/fighter.png').convert('RGBA')
    places = json.loads((game / 'assets/fighter.atlas').read_text())[
        'fighter.png']
    move = Document(body, game / 'moves')
    move.open('kick')
    wide, high, k = 960, 720, 1.9
    back = Image.new('RGB', (wide, high))
    pen = ImageDraw.Draw(back)
    for y in range(high):
        part = y / high
        pen.line((0, y, wide, y), fill=(
            round(150 + 95 * part), round(196 - 10 * part),
            round(214 - 70 * part)))
    for x, y, r in (90, 610, 170), (420, 640, 210), (800, 620, 190):
        pen.ellipse((x - r, y - r, x + r, y + r), fill=(120, 158, 140))
    pen.rectangle((0, 636, wide, high), fill=(196, 168, 128))
    back = back.filter(ImageFilter.GaussianBlur(5))
    film = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt',
         'rgb24', '-s', f'{wide}x{high}', '-r', '30', '-i', '-', '-c:v',
         'libx264', '-pix_fmt', 'yuv420p', str(file)], stdin=subprocess.PIPE)
    for i in range(36):
        image = back.convert('RGBA')
        spots = body.places(move.pose_at(min(max(i - 6, 0) / 30,
                                             move.length)))
        for part in body.parts:
            if part.get('hidden') and part.get('name') != 'trousers':
                continue
            x, y, w, h = places[part['image']]
            piece = page.crop((x, page.height - y - h, x + w,
                               page.height - y))
            # Another color, so you can see who is who
            piece = Image.merge('RGBA', [
                band.point(lambda n, add=add: min(n + add, 255))
                for band, add in zip(piece.split()[:3], (52, 40, 96))
            ] + [piece.getchannel('A')])
            spot = spots[part['bone']]
            a, b = body.point(spot, part['x'], part['y'])
            a, b = 420 + a * k, 640 - b * k
            f = w / part['width'] / k
            c = math.cos(math.radians(spot[2])) * f
            s = math.sin(math.radians(spot[2])) * f
            image.alpha_composite(piece.transform(
                image.size, Image.AFFINE,
                (c, -s, w / 2 - c * a + s * b, s, c, h / 2 - s * a - c * b),
                Image.BICUBIC))
        film.stdin.write(image.convert('RGB').tobytes())
    film.stdin.close()
    film.wait()


@scene
def video():
    """Copy a move from a video"""
    def story(studio, editor):
        shot = studio.camera.picture
        file = studio.home / 'my_video.mp4'
        film_of_a_kick(file)
        editor.document.new('video_kick')
        editor.show()
        editor.load_picture(file)
        while editor.loading:
            yield
        place = editor.place
        place.update(x=32, y=-42, size=378, start=.2)
        editor.go_to_step(1)
        editor.show()
        yield from wait(.4)
        shot('video_fit')
        editor.go_to_step(2)
        editor.show()
        yield from wait(.4)
        shot('video_copy')
        # The real poses, as if you had dragged all the dots
        kick = json.loads((studio.home / 'fighter_game/moves/kick.json'
                           ).read_text())
        editor.document.data['poses'] = [
            {'time': pose['time']} | editor.body.full(pose)
            for pose in kick['poses']]
        editor.go_to_step(3)
        editor.go(.31)
        yield from wait(.4)
        shot('video_go_on')
        editor.go_to_step(4)
        editor.go(0)
        camera = studio.camera
        yield from wait(.2)
        camera.begin('video_copied', 1000)
        yield from studio.film(studio.play(2.8))
        camera.end()
    Studio('fighter_game', name='jab').record(story)


# Videos

@scene
def splash():
    """The start of Movent"""
    from kivy.app import App
    from kivy.clock import Clock
    import widgets
    from splash import KickSplash
    widgets.Splash.volume, KickSplash.sounds = 0, {}
    widgets.theme.choose('dark')
    camera = Camera()

    class Show(App):
        def build(self):
            self.splash = KickSplash()
            self.splash.clock.cancel()
            return self.splash

        def on_start(self):
            Clock.schedule_once(self.film, .8)

        def film(self, _):
            fps = 30
            camera.begin('splash', 1120, fps)
            for i in range(round(1.62 * fps)):
                self.splash.time = i / fps
                Clock.tick_draw()
                camera.shoot()
                if i == round(.87 * fps):
                    camera.picture('splash')
            camera.end(gif=640)
            self.stop()
    Show().run()


@scene
def kick():
    """She plays some moves in the editor"""
    def story(studio, editor):
        camera = studio.camera
        yield from wait(.3)
        camera.begin('editor')
        for name, seconds in (('kick', 1.35), ('cross', 1.05),
                              ('slash', 1.2), ('hammer', 1.35)):
            editor.open(name)
            yield from studio.film(studio.play(seconds))
            editor.stop()
        camera.end(gif=860)
    Studio('fighter_game').record(story)


@scene
def jump_kick():
    """Tutorial 1: a jump kick from nothing"""
    def story(studio, editor):
        camera, mouse, ids = studio.camera, studio.mouse, editor.ids
        mouse.x, mouse.y = editor.to_window(editor.width * .5,
                                            editor.height * .5)
        shot = camera.picture

        def steps():
            yield from studio.click(ids.new_button, editor.ask_new)
            yield from wait(.4)
            editor.popup.dismiss()
            editor.document.new('jump_kick')
            editor.time = 0
            editor.say('jump_kick is new. Click on a time in the timeline, '
                       'and drag the dots. That makes a new pose.')
            editor.show()
            yield from wait(.6)
            yield from studio.seek(.3)
            shot('jump_1')
            from widgets import SwitchRow
            feet = next(one for one in ids.settings.walk()
                        if isinstance(one, SwitchRow)
                        and one.text.startswith('Feet'))

            def off():
                editor.feet = feet.active = False
            yield from studio.click(feet, off)
            yield from studio.drag('Hips', 24, 62)
            shot('jump_2')
            yield from studio.drag('Front foot', -14, 26)
            yield from studio.drag('Back foot', 192, 158)
            yield from studio.drag('Back toes', -16, 34, .4)
            yield from studio.drag('Neck', -30, -8, .5)
            shot('jump_3')
            editor.document.set_hit('foot_back', 1, .3)
            yield from mouse.to(ids.limb)
            editor.show()
            yield from wait(.5)
            shot('jump_4')
            yield from studio.click(button(editor, icon='play'))
            mouse.hide()
            yield from studio.play(3.2)
            editor.stop()
        yield from wait(.3)
        camera.begin('jump_kick')
        yield from studio.film(steps())
        camera.end(gif=860)
        yield from wait(.3)
    Studio('fighter_game').record(story)


@scene
def game():
    """The example game in KivEnt"""
    import runpy
    from kivy.clock import Clock
    camera = Camera()

    def film(_):
        from kivy.app import App
        from kivy.core.window import Window
        app = App.get_running_app()
        root = app.root
        keys = {name: ord(key) for key, name in root.moves.items()}
        world, camera.name = root.world, 'game'
        Clock.unschedule(world.update)
        plan = [('kick', 1.0), ('cross', .65), ('slash', .85), ('bow', 1.4)]
        camera.begin('game', 960, 30)
        for name, seconds in plan:
            root.press(Window, keys[name])
            for i in range(round(seconds * 30)):
                for _ in range(2):
                    world.update(1 / 60)
                camera.shoot()
                if name == 'kick' and i == 9:
                    camera.picture('game')
        for key in 276, 275:        # To the left, and back
            root.press(Window, key)
            for i in range(40):
                for _ in range(2):
                    world.update(1 / 60)
                camera.shoot()
            root.release(Window, key)
        camera.end(gif=640)
        app.stop()
    Clock.schedule_once(film, 2.5)
    runpy.run_path(str(ROOT / 'examples/fighter_game/main.py'),
                   run_name='__main__')


def main(names):
    unknown = set(names) - set(SCENES)
    if unknown:
        sys.exit(f'There is no {unknown}. There are: {", ".join(SCENES)}')
    if len(names) == 1:
        os.environ.setdefault('KIVY_NO_ARGS', '1')
        os.environ.setdefault('KIVY_NO_CONSOLELOG', '1')
        sys.path.insert(0, str(ROOT))
        MEDIA.mkdir(exist_ok=True)
        SCENES[names[0]]()
        return
    # Every one in a Movent of its own
    for name in names or SCENES:
        subprocess.run([sys.executable, '-B', __file__, name], check=True)


if __name__ == '__main__':
    main(sys.argv[1:])
