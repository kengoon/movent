"""Bars, groups that fold, lists and cards."""
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import (
    BooleanProperty, ListProperty, ObjectProperty, OptionProperty,
    StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.recycleview import RecycleView

from .base import Drawn, Hover, box, text_width, write
from .icons import draw_icon
from .theme import theme

Builder.load_string('''
#:import theme widgets.base.theme
<Words>:
    size_hint_y: None
    height: self.texture_size[1]
    text_size: self.width, None
    font_size: '12sp'
    line_height: 1.15
<Caption>:
    text_size: self.size
    valign: 'middle'
    shorten: True
    shorten_from: 'right'
    font_size: '12sp'
<ItemList>:
    viewclass: 'ItemRow'
    bar_width: dp(4)
    bar_color: theme.FAINT
    scroll_type: ['bars']
    RecycleBoxLayout:
        orientation: 'vertical'
        default_size: None, dp(root.ROW)
        default_size_hint: 1, None
        size_hint_y: None
        height: self.minimum_height
        padding: 0, dp(2)
'''.replace('widgets.', f'{__package__}.'))


class Toned(Label):
    """A text with a **tone**: the name of a color in the theme"""
    tone = StringProperty('MUTED')

    def __init__(self, **kwargs):
        kwargs.setdefault('font_name', theme.FONT)
        super().__init__(**kwargs)
        self.fbind('tone', self.redraw)
        theme.watch(self)
        self.redraw()

    def redraw(self, *_):
        self.color = getattr(theme, self.tone)


class Words(Toned):
    """A text with several lines. It is as high as it needs."""


class Caption(Toned):
    """One line of text, in the middle of the height that it gets"""


class Bar(BoxLayout):
    """A panel with a thin **line** on one side. **tone** is the name of its
    color in the theme. With opacity 0 it doesn't take clicks."""
    tone = StringProperty('PANEL')
    line = OptionProperty('', options=['', 'top', 'bottom', 'left', 'right'])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        for name in 'pos', 'size', 'tone', 'line':
            self.fbind(name, self.redraw)
        theme.watch(self)
        self.redraw()

    def on_touch_down(self, touch):
        return bool(self.opacity) and super().on_touch_down(touch)

    def redraw(self, *_):
        self.canvas.before.clear()
        x, y, w, h = *self.pos, *self.size
        with self.canvas.before:
            Color(*getattr(theme, self.tone))
            Rectangle(pos=self.pos, size=self.size)
            if self.line:
                Color(*theme.LINE)
                thin = dp(1)
                x, y, w, h = {
                    'top': (x, y + h - thin, w, thin),
                    'bottom': (x, y, w, thin), 'left': (x, y, thin, h),
                    'right': (x + w - thin, y, thin, h)}[self.line]
                Rectangle(pos=(x, y), size=(w, h))


class Header(ButtonBehavior, Hover, Drawn):
    text = StringProperty()
    opened = BooleanProperty(True)
    redraw_on = 'text', 'opened', 'hovered'

    def draw(self):
        box(*self.pos, *self.size, theme.HOVER if self.hovered
            else theme.RAISED, 5)
        draw_icon('down' if self.opened else 'right', self.x + dp(14),
                  self.center_y, dp(12), theme.MUTED)
        write(self.text, self.x + dp(27), self.center_y, 12, bold=True,
              width=self.width - dp(32))


class Section(BoxLayout):
    """
    A group with a **title**. Click the title to fold it. With **shown** =
    False, it is gone completely. Add your widgets to it as to a BoxLayout.
    """
    title = StringProperty()
    opened = BooleanProperty(True)
    shown = BooleanProperty(True)

    def __init__(self, **kwargs):
        self.body = None
        super().__init__(orientation='vertical', size_hint_y=None, **kwargs)
        self.header = Header(text=self.title, opened=self.opened,
                             size_hint_y=None, height=dp(26))
        self.header.bind(on_release=self.fold)
        self.body = BoxLayout(
            orientation='vertical', size_hint_y=None, spacing=dp(6),
            padding=(dp(8), dp(8), dp(8), dp(12)))
        self.body.bind(minimum_height=self.body.setter('height'))
        self.bind(minimum_height=self.setter('height'))
        for name in 'opened', 'shown', 'title':
            self.fbind(name, self.build)
        self.height = 0
        self.build()

    def fold(self, *_):
        self.opened = not self.opened

    def build(self, *_):
        self.header.text, self.header.opened = self.title, self.opened
        self.clear_widgets()
        if not self.shown:
            self.height = 0
        else:
            super().add_widget(self.header)
            if self.opened:
                super().add_widget(self.body)

    def add_widget(self, widget, *args, **kwargs):
        if self.body is None or widget in (self.body, self.header):
            super().add_widget(widget, *args, **kwargs)
        else:
            self.body.add_widget(widget, *args, **kwargs)


class ItemRow(ButtonBehavior, Hover, Drawn):
    text = StringProperty()
    icon = StringProperty()
    note = StringProperty()
    active = BooleanProperty(False)
    owner = ObjectProperty()
    redraw_on = 'text', 'icon', 'note', 'active', 'hovered'

    def on_release(self):
        self.owner.choose(self.text)

    def draw(self):
        if self.active or self.hovered:
            box(self.x + dp(4), self.y + dp(1), self.width - dp(8),
                self.height - dp(2),
                theme.SELECTED if self.active else theme.RAISED, 5)
        ink = theme.TEXT if self.active or self.hovered else theme.MUTED
        x = self.x + dp(12)
        if self.icon:
            draw_icon(self.icon, x + dp(8), self.center_y, dp(15), ink)
            x += dp(23)
        note = write(self.note, self.right - dp(12), self.center_y, 11,
                     theme.FAINT, 'right')
        write(self.text, x, self.center_y, color=ink,
              width=self.right - x - note - dp(18))


class ItemList(RecycleView):
    """
    A list that scrolls. **items** are texts, or dicts with 'text', 'icon' and
    'note'. The chosen text is the **value**.
    """
    items = ListProperty()
    value = StringProperty()
    icon = StringProperty()
    __events__ = 'on_change',
    ROW = 27

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.show_value = Clock.create_trigger(self._show_value, 0)
        for name in 'items', 'value', 'icon':
            self.fbind(name, self.fill)
        self.fbind('value', self.show_value)
        self.fbind('height', self.show_value)
        self.fill()

    def on_change(self, value):
        pass

    def choose(self, text):
        if text != self.value:
            self.value = text
            self.dispatch('on_change', text)

    def _show_value(self, *_):
        """Scrolls to the chosen row, if it can't be seen"""
        texts = [row['text'] for row in self.data]
        row, room = dp(self.ROW), len(texts) * dp(self.ROW) + dp(4)
        room -= self.height
        if self.value not in texts or room <= 0:
            return
        top, seen = texts.index(self.value) * row, (1 - self.scroll_y) * room
        if top < seen or top + row > seen + self.height:
            top = min(max(top - self.height / 2 + row / 2, 0), room)
            self.scroll_y = 1 - top / room

    def fill(self, *_):
        data = []
        for item in self.items:
            item = {'text': item} if isinstance(item, str) else item
            data.append({'icon': self.icon, 'note': '', **item,
                         'active': item['text'] == self.value,
                         'owner': self.__self__})
        if data != self.data:
            self.data = data


class Card(ButtonBehavior, Hover, Drawn):
    """A big button with an **icon**, a **title**, a **badge**, and up to two
    lines of text: **text** and **note**"""
    icon = StringProperty()
    title = StringProperty()
    badge = StringProperty()
    text = StringProperty()
    note = StringProperty()
    tint = StringProperty('ACCENT')      # A color of the theme
    redraw_on = 'icon', 'title', 'badge', 'text', 'note', 'tint', 'hovered'

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        super().__init__(height=kwargs.pop('height', dp(92)), **kwargs)

    def draw(self):
        tint = getattr(theme, self.tint)
        box(*self.pos, *self.size, theme.WIDGET if self.hovered
            else theme.RAISED, 10,
            tint if self.hovered else theme.LINE)
        side = dp(52)
        x, y = self.x + dp(20), self.center_y
        box(x, y - side / 2, side, side, theme.faded(tint, .18), 10)
        draw_icon(self.icon, x + side / 2, y, dp(28), tint)
        x += side + dp(18)
        wide = self.right - x - dp(44)
        used = write(self.title, x, self.top - dp(25), theme.LARGE, bold=True,
                     width=wide * .6)
        if self.badge:
            high, long = dp(18), text_width(self.badge, 11) + dp(14)
            box(x + used + dp(10), self.top - dp(25) - high / 2, long, high,
                theme.faded(tint, .22), 9)
            write(self.badge, x + used + dp(10) + long / 2,
                  self.top - dp(25), 11, tint, 'center')
        write(self.text, x, self.top - dp(48), color=theme.MUTED, width=wide)
        write(self.note, x, self.top - dp(69), 11, theme.FAINT, width=wide)
        draw_icon('right', self.right - dp(24), y, dp(18),
                  theme.TEXT if self.hovered else theme.FAINT)
