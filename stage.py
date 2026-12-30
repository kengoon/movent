"""The fighter in the middle of the window, and what you can drag there"""
import math

from kivy.core.image import Image as Picture
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Quad, Rectangle
from kivy.metrics import dp
from kivy.properties import NumericProperty, ObjectProperty

import editing
import partner as partnering
from widgets import Viewport, box, text_width, theme, write

ORANGE, BLUE, WHITE = (1, .6, .16), (.22, .58, 1), (1, 1, 1)
# What you can drag: name, bone, place along the bone, and what it does
HANDLES = [
    ('Hips: move the body', 'hip', 0, 'body'),
    ('Waist: lean the hips', 'chest', 0, 'waist'),
    ('Neck: bend the back', 'head', 0, 'back'),
    ('Head', 'head', 34, 'aim')]
for side in ('back', 'front'):
    HANDLES += [
        (f'{side.title()} elbow', f'lower_arm_{side}', 0, 'upper_arm'),
        (f'{side.title()} hand', f'hand_{side}', 0, 'arm'),
        (f'{side.title()} fist: turn it', f'hand_{side}', 18, 'aim'),
        (f'{side.title()} knee', f'shin_{side}', 0, 'thigh'),
        (f'{side.title()} foot', f'foot_{side}', 0, 'leg'),
        (f'{side.title()} toes: turn the foot', f'foot_{side}', 28, 'aim')]
CLOSEST = 8         # So many times bigger
SWORD = ('Sword: turn it', 'sword', 70, 'aim')


class Stage(Viewport):
    """Shows the fighter, and the dots that you can drag"""
    editor = ObjectProperty()
    closer = NumericProperty(1)     # 2: everything is twice as big

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.hover = self.dragged = None
        self.textures = {}  # Of the last pictures
        self.way = 0        # How far he has gone
        self.shift = 0, 0   # How far the view is moved, in pixels
        self.whole = 1      # The zoom that shows everything
        self.bind(size=self.fit)
        Window.bind(mouse_pos=self.look)

    def fit(self, *_):
        """There is room above him for a jump. While the window opens, it has
        no size yet."""
        if self.editor is None:
            return
        size, left, wide = self.editor.size_of_body, 260, 520
        if self.editor.has_partner:
            # Room for both. It only changes if the other one is far away.
            left = 170
            wide = max(left + 375, left + 90 + self.editor.partner.far / size)
        zoom = max(min(self.height / 400, self.width / wide), .01)
        self.whole = zoom / size
        x = self.width / 2 - (wide / 2 - left) * zoom
        y = dp(64)
        # You can't go further away than the edge of the whole picture
        a, b = (min(max(there + more, there + (size - there)
                        - (size - there) * self.closer),
                    there * self.closer)
                for there, more, size in ((x, self.shift[0], self.width),
                                          (y, self.shift[1], self.height)))
        self.shift = a - x, b - y
        self.zoom = self.whole * self.closer
        self.origin = [a / max(self.width, 1), b / dp(1)]

    def go_closer(self, factor, x=None, y=None):
        """Makes everything bigger or smaller. What is at x, y stays there. It
        is the middle, if you don't say it."""
        x, y = self.center if x is None else (x, y)
        a, b = self.zero
        before, self.closer = self.closer, min(max(
            self.closer * factor, 1), CLOSEST)
        grown = self.closer / before - 1
        self.shift = (self.shift[0] - (x - a) * grown,
                      self.shift[1] - (y - b) * grown)
        self.fit()

    def show_all(self):
        self.closer, self.shift = 1, (0, 0)
        self.fit()

    def to_screen(self, x, y):
        return super().to_screen(x + self.way, y)

    def to_body(self, x, y):
        x, y = self.to_world(x, y)
        return x - self.way, y

    def dots(self):
        spots = self.editor.body.places(self.editor.pose)
        for handle in HANDLES + (
                [SWORD] if self.editor.has_sword else []):
            _, bone, along, _ = handle
            yield handle, self.to_screen(*editing.Body.point(
                spots[bone], along))

    def find(self, x, y):
        """The dot under the mouse. The front side is first."""
        if not self.collide_point(x, y) or not self.editor.document.data:
            return None
        near = [((x - a) ** 2 + (y - b) ** 2, -i, handle)
                for i, (handle, (a, b)) in enumerate(self.dots())]
        far, _, handle = min(near, key=lambda one: (one[0] // dp(4) ** 2,
                                                    one[1]))
        return handle if far < dp(16) ** 2 else None

    def look(self, _, pos):
        if (self.dragged or self.editor is None or self.editor.playing
                or not self.editor.has_dots):
            return
        hover = self.find(*self.to_widget(*pos))
        if hover != self.hover:
            self.hover = hover
            self.redraw()

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        moves_picture = self.editor.moves_picture
        if touch.is_mouse_scrolling:
            up = touch.button == 'scrolldown'
            if touch.button not in ('scrolldown', 'scrollup'):
                return True
            if moves_picture:
                self.editor.zoom_picture(1.03 if up else 1 / 1.03,
                                         *self.to_body(*touch.pos))
            else:
                self.go_closer(1.06 if up else 1 / 1.06, *touch.pos)
            return True
        if touch.button == 'middle':
            self.touch_view(touch)
            return True
        if self.editor.playing:
            self.editor.play()
            return True
        if moves_picture:
            self.editor.begin_picture()
            touch.grab(self)
            return True
        if not self.editor.has_dots:
            self.touch_area(touch)
            if not self.dragged:
                self.touch_partner(touch)
            if not self.dragged:
                self.touch_view(touch)
            return True
        handle = self.find(*touch.pos)
        if not handle:
            self.touch_partner(touch)
            if not self.dragged:
                self.touch_view(touch)
        if handle and self.editor.begin_change():
            touch.grab(self)
            self.dragged = self.hover = handle
            # He doesn't jump, if you didn't hit the middle of the dot
            dot = dict((h[0], pos) for h, pos in self.dots())[handle[0]]
            touch.ud['off'] = dot[0] - touch.x, dot[1] - touch.y
            self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if 'area' in touch.ud:
            self.move_area(touch)
            return True
        if self.dragged == 'view':
            self.shift = self.shift[0] + touch.dx, self.shift[1] + touch.dy
            self.fit()
            return True
        if self.dragged == 'partner':
            self.editor.set_far(touch.ud['far'] + (
                touch.x - touch.ox) / self.zoom)
            return True
        if not self.dragged:
            self.editor.move_picture(touch.dx / self.zoom,
                                     touch.dy / self.zoom)
            return True
        x, y = touch.ud['off']
        self.editor.drag(self.dragged, *self.to_body(touch.x + x, touch.y + y))
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        self.dragged = None
        self.fit()
        self.editor.show()
        return True

    def touch_view(self, touch):
        """An empty place: you look at another part"""
        if self.closer > 1:
            touch.grab(self)
            self.dragged = 'view'

    # The one who is hit

    def beside(self, x, y):
        """Where a point is that doesn't move with the fighter"""
        return super().to_screen(x, y)

    def touch_partner(self, touch):
        """You can drag him closer, or away"""
        editor = self.editor
        if not editor.has_partner:
            return
        x, y = self.to_world(*touch.pos)
        far, size = editor.partner.far, editor.size_of_body
        way = editor.partner.at(editor.time)[1]
        if abs(x - far + way) < 45 * size and -20 * size < y < 280 * size:
            touch.grab(self)
            self.dragged = 'partner'
            touch.ud['far'] = far

    def draw_partner(self):
        editor, partner = self.editor, self.editor.partner
        result = partner.check()
        player = partner.player
        spots, way = (player.spots, player.way) if editor.playing else (
            partner.at(editor.time))

        def place(x, y):
            return self.beside(*partner.place(x, y, way))
        self.draw_body(spots, (1, 1, 1, .55), place, partner.shown())
        if editor.shows_areas:
            for area, line in zip(partner.areas(), partnering.lines(
                    spots, partner.areas(), place)):
                Color(.1, .6, .75, .4)
                self.draw_area(line, area['radius'] * self.zoom)
        if result is None:
            return
        # Where it hits him, or where it was the closest
        hits = result.time is not None
        if not editor.playing or hits and (
                0 <= editor.time - result.time < .15):
            x, y = self.beside(result.x, result.y)
            Color(*(theme.WARNING if not hits else (1, .3, .25)))
            Line(circle=(x, y, dp(11)), width=dp(1.6))
            Ellipse(pos=(x - dp(3), y - dp(3)), size=(dp(6), dp(6)))
        text = partner.text()
        wide = text_width(text, 13) + dp(24)
        x, y = self.center_x - wide / 2, self.top - dp(30)
        box(x, y - dp(14), wide, dp(28), theme.faded(theme.BACK, .9), 6)
        write(text, x + dp(12), y, 13)

    # Touch areas

    def touch_area(self, touch):
        editor = self.editor
        if not editor.shows_areas:
            return
        document = editor.document
        spots = editor.body.places(editor.pose)
        x, y = self.to_body(*touch.pos)
        what, area = None, document.area(editor.area)
        if area:
            near = []
            for end in 'start', 'end':
                a, b = editing.Body.point(
                    spots[area['bone']], area[end], area.get('y', 0))
                near.append((math.dist((a, b), (x, y)), end))
            if min(near)[0] * self.zoom < dp(10):
                what = min(near)[1]
        if not what:
            name = document.find_area(spots, x, y, editor.seen_areas())
            if name is None:
                return
            what = 'all'
            editor.area = name
            area = document.area(name)
            editor.show()
        editor.begin_area()
        touch.grab(self)
        self.dragged = what
        touch.ud['area'] = what
        touch.ud['spot'] = spots[area['bone']]
        touch.ud['last'] = editing.Body.local(spots[area['bone']], x, y)

    def move_area(self, touch):
        editor, last = self.editor, touch.ud['last']
        x, y = editing.Body.local(touch.ud['spot'], *self.to_body(*touch.pos))
        touch.ud['last'] = x, y
        if touch.ud['area'] == 'all':
            x, y = x - last[0], y - last[1]
        editor.document.drag_area(editor.area, touch.ud['area'], x, y)
        editor.show()

    @staticmethod
    def draw_area(line, r):
        """A line with round ends. If it is one point, there is no line."""
        x, y, *end = line
        if math.dist((x, y), end) < 1:
            Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r))
        else:
            Line(points=line, width=r, cap='round', cap_precision=24)

    def draw_areas(self, spots):
        editor, document = self.editor, self.editor.document
        hit = document.hit
        hits = hit['with'] if hit and (
            hit['from'] <= editor.time <= hit['to']) else None
        for area in editor.seen_areas():
            spot, y = spots[area['bone']], area.get('y', 0)
            a, b = (self.to_screen(*editing.Body.point(spot, area[end], y))
                    for end in ('start', 'end'))
            active = area['name'] == editor.area
            Color(*((1, .15, .1, .75) if area['name'] == hits else
                    (1, .85, .2, .6) if active else (.1, .6, .75, .4)))
            self.draw_area((*a, *b), area['radius'] * self.zoom)
            if active and not editor.playing:
                for x, y in (a, b):
                    Color(.08, .08, .1)
                    Ellipse(pos=(x - dp(6), y - dp(6)), size=(dp(12), dp(12)))
                    Color(1, .9, .2)
                    Ellipse(pos=(x - dp(4.5), y - dp(4.5)),
                            size=(dp(9), dp(9)))

    # Drawing

    def texture(self, number):
        """The pictures stay in the memory for a while, so it plays smoothly
        """
        picture = self.editor.picture
        key = picture.name, number
        if key not in self.textures:
            if len(self.textures) >= 150:
                del self.textures[next(iter(self.textures))]
            self.textures[key] = Picture(
                str(picture.file(number)), nocache=True).texture
        return self.textures[key]

    def draw_picture(self):
        editor, place = self.editor, self.editor.place
        texture = self.texture(editor.picture.number(place, editor.time))
        x, y, w, h = editor.picture.box(place)
        # It stays where it is when he walks away
        x, y = self.to_screen(x - self.way, y)
        w, h = w * self.zoom, h * self.zoom
        if place['flip']:
            x, w = x + w, -w
        Color(1, 1, 1)
        Rectangle(pos=(x, y), size=(w, h), texture=texture)

    def draw_body(self, spots, color, place=None, shown=None):
        """place: where a point is in the window, if it isn't the fighter"""
        Color(*color)
        shown = shown if place else self.editor.shown()
        has_sword = self.editor.has_sword and not place
        place = place or self.to_screen
        for part, corners in self.seen_parts(spots, shown, has_sword):
            Quad(points=[n for x, y in corners for n in place(x, y)],
                 texture=self.editor.images[part['image']])

    def seen_parts(self, spots, shown, has_sword):
        """The pictures that are seen now, and where their corners are"""
        for part in self.editor.body.parts:
            if shown is not None:
                if part['name'] not in shown:
                    continue
            elif part.get('hidden') and not (
                    has_sword and part['bone'] == 'sword'):
                continue
            w, h = part['width'] / 2, part['height'] / 2
            yield part, [editing.Body.point(
                spots[part['bone']], part['x'] + x, part['y'] + y)
                for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]

    def draw_back(self):
        editor = self.editor
        if editor and editor.has_picture:
            self.draw_picture()
        self.ground_color = theme.faded(
            theme.VIEW_GROUND, .35 if editor and editor.has_picture else 1)

    def draw_world(self):
        editor = self.editor
        if editor is None or not editor.document or not editor.document.data:
            return
        body, document = editor.body, editor.document
        strong = .82
        if editor.has_picture:
            strong = document.data['behind']['fighter']
        if editor.has_partner:
            self.draw_partner()
        if editor.playing:
            self.draw_body(editor.spots, (
                1, 1, 1, strong if editor.has_picture else 1))
            if editor.shows_areas:
                self.draw_areas(editor.spots)
            return
        if editor.has_dots and editor.ghosts and not editor.has_picture:
            for i, alpha in editor.neighbours():
                self.draw_body(body.places(document.poses[i]),
                               (1, 1, 1, alpha))
        spots = body.places(editor.pose)
        self.draw_body(spots, (1, 1, 1, strong))
        if editor.shows_areas:
            self.draw_areas(spots)
        if editor.has_dots and not editor.moves_picture:
            self.draw_dots(spots)

    def draw_dots(self, spots):
        for bones, color in (
                (('upper_arm_back', 'lower_arm_back', 'hand_back'), ORANGE),
                (('thigh_back', 'shin_back', 'foot_back'), ORANGE),
                (('hip', 'chest', 'head'), WHITE),
                (('thigh_front', 'shin_front', 'foot_front'), BLUE),
                (('upper_arm_front', 'lower_arm_front', 'hand_front'), BLUE)):
            points = [n for bone in bones
                      for n in self.to_screen(*spots[bone][:2])]
            end = {'head': 34, 'hand': 18, 'foot': 28}[bones[-1].split('_')[0]]
            points += self.to_screen(*editing.Body.point(
                spots[bones[-1]], end))
            Color(*color, .8)
            Line(points=points, width=dp(1.3))
        # Which side is which
        x, y = self.x + dp(16), self.y + dp(16)
        if self.editor.has_picture:
            # So that you can read it on a photo
            box(x - dp(8), y - dp(12), dp(174), dp(24),
                theme.faded(theme.BACK, .8), 5)
        for text, color in ('Front side', BLUE), ('Back side', ORANGE):
            Color(*color)
            Ellipse(pos=(x, y - dp(4)), size=(dp(8), dp(8)))
            x += dp(14)
            x += write(text, x, y, 12) + dp(16)
        for handle, (x, y) in self.dots():
            name, bone, along, what = handle
            color = (ORANGE if bone.endswith('back') else
                     BLUE if bone.endswith('front') or bone == 'sword'
                     else WHITE)
            active = handle == (self.dragged or self.hover)
            r = dp(6 if what in ('arm', 'leg', 'body') else 4.5)
            r *= 1.5 if active else 1
            Color(.08, .08, .1)
            Ellipse(pos=(x - r - dp(1.5), y - r - dp(1.5)),
                    size=(2 * r + dp(3), 2 * r + dp(3)))
            Color(*((1, .9, .2) if active else color))
            Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r))
            if active:
                self.name_dot(name, x, y)

    def name_dot(self, name, x, y):
        """Its name next to the dot"""
        wide = text_width(name, 12) + dp(16)
        x = min(x + dp(16), self.right - wide - dp(8))
        box(x, y - dp(12), wide, dp(24), theme.faded(theme.BACK, .9), 5)
        write(name, x + dp(8), y, 12)
