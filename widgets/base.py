"""What the widgets have in common: drawing, text, and the mouse above them."""
from functools import lru_cache
from weakref import WeakSet

from kivy.clock import Clock
from kivy.core.text import Label as Text
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from .theme import theme


@lru_cache(400)
def text_texture(text, size, bold, width):
    label = Text(text=text, font_name=theme.FONT, font_size=size, bold=bold,
                 shorten=bool(width), shorten_from='right',
                 text_size=(width, None))
    label.refresh()
    return label.texture


def write(text, x, y, size=theme.NORMAL, color=None, align='left',
          bold=False, width=None):
    """Draws one line of text. y is its middle. If it is longer than width, it
    ends with dots. Returns how wide it is."""
    if not text:
        return 0
    texture = text_texture(text, sp(size), bold, None)
    if width is not None and texture.width > width:
        texture = text_texture(text, sp(size), bold, max(int(width), 1))
    w, h = texture.size
    x -= {'left': 0, 'center': w / 2, 'right': w}[align]
    Color(*(color or theme.TEXT))
    Rectangle(texture=texture, size=(w, h), pos=(round(x), round(y - h / 2)))
    return w


def text_width(text, size=theme.NORMAL, bold=False):
    return text_texture(text, sp(size), bold, None).width if text else 0


def box(x, y, w, h, color, radius=theme.ROUND, border=None):
    """Draws a box with round corners"""
    r = min(dp(radius), w / 2, h / 2)
    if w <= 0 or h <= 0:
        return
    Color(*color)
    RoundedRectangle(pos=(x, y), size=(w, h), radius=[r])
    if border:
        Color(*border)
        Line(rounded_rectangle=(x, y, w, h, max(r, 1)), width=dp(.6))


class Drawn(Widget):
    """
    A widget that draws itself in **draw**. It is drawn again when a property
    in **redraw_on** changes.
    """
    redraw_on = ()

    def __init__(self, **kwargs):
        self.redraw = Clock.create_trigger(self._draw, -1)
        super().__init__(**kwargs)
        for name in ('pos', 'size', 'disabled', *self.redraw_on):
            self.fbind(name, self.redraw)
        theme.watch(self)
        self.redraw()

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            self.draw()

    def draw(self):
        pass


class Hover(Widget):
    """
    Knows if the mouse is above it: **hovered**. If it has a **tip**, this text
    appears after a moment.
    """
    hovered = BooleanProperty(False)
    tip = StringProperty()
    _all = WeakSet()
    _bound = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Hover._all.add(self)
        if not Hover._bound:
            Hover._bound = True
            Window.bind(mouse_pos=Hover._moved,
                        on_cursor_leave=lambda *_: Hover._moved(
                            None, (-1, -1)))

    @staticmethod
    def _moved(_, pos):
        # A dialog covers everything below it
        top = next((child for child in Window.children
                    if isinstance(child, ModalView)), None)
        below = [(widget, widget._is_below(pos, top))
                 for widget in list(Hover._all)]
        # First leave the old one, because that hides its tip
        for widget, hovered in sorted(below, key=lambda one: one[1]):
            widget.hovered = hovered

    def _is_below(self, pos, top):
        widget, found = self, top is None
        if not self.get_root_window():
            return False
        while isinstance(widget, Widget):
            parent = widget.parent
            if parent is None:
                return False
            if not widget.opacity:
                return False
            if widget is self or isinstance(widget, ScrollView):
                if not widget.collide_point(*parent.to_widget(*pos)):
                    return False
            found = found or widget is top
            widget = parent if parent is not widget else None
        return found

    def on_hovered(self, *_):
        Tip.hide()
        if self.hovered and self.tip:
            Tip.soon(self)

    def on_touch_down(self, touch):
        Tip.hide()
        return super().on_touch_down(touch)

    def collide_point(self, x, y):
        # What nobody can see doesn't take clicks
        return bool(self.opacity) and super().collide_point(x, y)


class Tip(Drawn):
    """The small text next to the mouse. There is only one at a time."""
    text = StringProperty()
    redraw_on = 'text',
    now = event = None

    @classmethod
    def soon(cls, widget):
        cls.event = Clock.schedule_once(lambda _: cls.show(widget), .45)

    @classmethod
    def show(cls, widget):
        if not widget.hovered or not widget.get_root_window():
            return
        cls.now = tip = cls(text=widget.tip, size_hint=(None, None))
        tip.size = text_width(tip.text, 12) + dp(18), dp(26)
        x, y = widget.to_window(widget.center_x, widget.y)
        if y < tip.height + dp(10):
            y = widget.to_window(0, widget.top)[1] + tip.height + dp(12)
        tip.pos = (min(max(x - tip.width / 2, dp(6)),
                       Window.width - tip.width - dp(6)),
                   y - tip.height - dp(6))
        Window.add_widget(tip)

    @classmethod
    def hide(cls):
        if cls.event:
            cls.event.cancel()
            cls.event = None
        if cls.now:
            Window.remove_widget(cls.now)
            cls.now = None

    def on_touch_down(self, touch):
        return False

    def draw(self):
        box(*self.pos, *self.size, theme.BACK, 5, theme.HOVER)
        write(self.text, self.center_x, self.center_y, 12, align='center')
