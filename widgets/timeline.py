"""A timeline with keys, as in Blender."""
from kivy.core.window import Window
from kivy.graphics import Color, Line, Quad, Rectangle
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty, StringProperty)

from .base import Drawn, box, text_width, write
from .theme import theme

STEPS = .01, .02, .05, .1, .2, .5, 1, 2, 5, 10, 30, 60


class Timeline(Drawn):
    """
    Shows the time from 0 to **length** in seconds.

    keys: times that are drawn as diamonds. They can be dragged.
    links: a text for each key. If it isn't empty, the way from this key to the
    next one is colored, and the text is written on it.
    chosen: the numbers of the keys that belong together now
    span: two times, drawn as a colored bar with the text **span_text**. Both
    ends can be dragged.
    end_moves: if the end of the time can be dragged, too

    It only tells what somebody wants, and changes nothing itself:

    on_seek(time): somebody clicked on a time, or on a key
    on_choose(i, many): a key was clicked with Cmd or Ctrl, or with Shift. Then
    many is True, and it means all keys until this one.
    on_grab(): something is dragged now. Remember the old state for undo.
    on_key(i, time), on_end(time), on_span(which, time): it is dragged there.
    which is 0 or 1.
    on_drop(): the mouse is up again
    """
    time = NumericProperty(0)
    length = NumericProperty(1)
    keys = ListProperty()
    links = ListProperty()
    chosen = ListProperty()
    span = ListProperty()
    span_text = StringProperty()
    end_moves = BooleanProperty(False)
    rows = ListProperty(['Keys', 'Range'])
    redraw_on = ('time', 'length', 'keys', 'links', 'chosen', 'span',
                 'span_text', 'end_moves', 'rows', 'seen')
    seen = NumericProperty(1)       # So many seconds fit in
    dragged = None
    __events__ = ('on_seek', 'on_choose', 'on_grab', 'on_key', 'on_end',
                  'on_span', 'on_drop')

    LABELS, RULER, ROW = 76, 24, 30

    def on_length(self, *_):
        # The scale stays while you drag, or it would run away
        if not self.dragged:
            self.seen = max(self.length * 1.08, .05)

    def on_seek(self, time):
        pass

    def on_choose(self, i, many):
        pass

    def on_grab(self):
        pass

    def on_key(self, i, time):
        pass

    def on_end(self, time):
        pass

    def on_span(self, which, time):
        pass

    def on_drop(self):
        pass

    @property
    def near(self):
        """So many seconds are too close to hit with the mouse"""
        return self.seen * .006

    def x_of(self, time):
        return self.x + dp(self.LABELS + 14) + time / self.seen * (
            self.width - dp(self.LABELS + 28))

    def time_at(self, x):
        return max(0, (x - self.x - dp(self.LABELS + 14)) / max(
            self.width - dp(self.LABELS + 28), 1) * self.seen)

    def row(self, i):
        """The middle of a row"""
        return self.top - dp(self.RULER + self.ROW * (i + .5))

    def find(self, x, y):
        """What is below the mouse: ('key', 2), ('span', 0), ('end', 0)"""
        found = []
        if y > self.top - dp(self.RULER):
            return None
        if y > self.top - dp(self.RULER + self.ROW):
            found = [(abs(self.x_of(key) - x), ('key', i))
                     for i, key in enumerate(self.keys)]
            if self.end_moves:
                found.append((abs(self.x_of(self.length) - x), ('end', 0)))
        elif self.span:
            found = [(abs(self.x_of(time) - x), ('span', i))
                     for i, time in enumerate(self.span)]
        far, what = min(found, default=(0, None))
        return what if far < dp(9) else None

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos) or touch.is_mouse_scrolling:
            return False
        if self.disabled:
            return True
        what = self.find(*touch.pos)
        held = set(Window.modifiers)
        if what and what[0] == 'key' and held & {'shift', 'ctrl', 'meta'}:
            self.dispatch('on_choose', what[1], 'shift' in held)
            return True
        touch.grab(self)
        touch.ud['what'] = what
        touch.ud['moved'] = False
        if what is None:
            self.dispatch('on_seek', min(self.time_at(touch.x), self.length))
        elif what[0] == 'key':
            self.dispatch('on_seek', self.keys[what[1]])
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        what, time = touch.ud['what'], self.time_at(touch.x)
        if what is None:
            self.dispatch('on_seek', min(time, self.length))
            return True
        if not touch.ud['moved']:
            if abs(touch.x - touch.ox) < dp(3):
                return True         # Only a click
            touch.ud['moved'] = True
            self.dragged = what
            self.dispatch('on_grab')
        kind, i = what
        if kind == 'end':
            self.dispatch('on_end', time)
        else:
            self.dispatch(f'on_{kind}', i, time)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if self.dragged:
            self.dragged = None
            self.on_length()
            self.dispatch('on_drop')
        return True

    def draw(self):
        x, y, w, h = *self.pos, *self.size
        Color(*theme.BACK)
        Rectangle(pos=self.pos, size=self.size)
        # After the end, nothing happens any more
        start, end = self.x_of(0), self.x_of(self.length)
        ruler = self.top - dp(self.RULER)
        Color(*theme.PANEL)
        Rectangle(pos=(start, y), size=(end - start, ruler - y))
        Color(*theme.RAISED)
        Rectangle(pos=(x, ruler), size=(w, dp(self.RULER)))
        step = next((s for s in STEPS if self.seen / s * dp(42) <= w), 60)
        for i in range(int(self.seen / step) + 1):
            line = self.x_of(i * step)
            Color(*theme.LINE)
            Line(points=(line, y, line, ruler), width=1)
            write(f'{i * step:g}', line, ruler + dp(self.RULER / 2), 11,
                  theme.MUTED if i * step <= self.length else theme.FAINT,
                  'center')
        Color(*theme.PANEL)
        Rectangle(pos=self.pos, size=(dp(self.LABELS), ruler - y))
        for i, text in enumerate(self.rows):
            write(text, x + dp(12), self.row(i), 12, theme.MUTED)
            Color(*theme.LINE)
            bottom = self.row(i) - dp(self.ROW / 2)
            Line(points=(x, bottom, x + w, bottom), width=1)
        middle = self.row(0)
        Color(*theme.faded(theme.MUTED, .35))
        Line(points=(start, middle, end, middle), width=dp(1))
        for i, text in enumerate(self.links[:len(self.keys)]):
            if not text:
                continue
            a, b = (self.x_of(time) for time in (
                [*self.keys, self.length][i:i + 2]))
            Color(*theme.ACCENT)
            Line(points=(a, middle, b, middle), width=dp(1.6), cap='none')
            wide = text_width(text, 11) + dp(12)
            if wide < b - a - dp(20):
                box((a + b - wide) / 2, middle - dp(9), wide, dp(18),
                    theme.ACCENT, 9)
                write(text, (a + b) / 2, middle, 11, theme.ON_ACCENT, 'center')
        if self.end_moves:
            box(end - dp(2.5), middle - dp(10), dp(5), dp(20), theme.GOOD, 2)
        now = [i for i, key in enumerate(self.keys)
               if abs(key - self.time) < .004]
        yellow = {*now, *self.chosen}
        for i, key in enumerate(self.keys):
            r = dp(7 if i in now else 5.5)
            line = self.x_of(key)
            for size, color in ((r + dp(1.5), theme.BACK),
                                (r, theme.WARNING if i in yellow
                                 else theme.TEXT)):
                Color(*color)
                Quad(points=(line - size, middle, line, middle - size,
                             line + size, middle, line, middle + size))
        if self.span:
            a, b = (self.x_of(time) for time in self.span)
            middle, high = self.row(1), dp(18)
            box(a, middle - high / 2, b - a, high,
                theme.faded(theme.DANGER, .45), 3)
            for line in a, b:
                box(line - dp(2), middle - high / 2, dp(4), high,
                    theme.DANGER, 2)
            if text_width(self.span_text, 11) < b - a - dp(10):
                write(self.span_text, (a + b) / 2, middle, 11, align='center')
            else:
                write(self.span_text, b + dp(8), middle, 11, theme.MUTED)
        line = self.x_of(self.time)
        Color(*theme.ACCENT)
        Line(points=(line, y, line, ruler), width=dp(.9))
        text = f'{self.time:.2f}'
        wide = text_width(text, 11, True) + dp(12)
        box(line - wide / 2, ruler + dp(3), wide, dp(18), theme.ACCENT, 5)
        write(text, line, ruler + dp(12), 11, theme.ON_ACCENT, 'center', True)
