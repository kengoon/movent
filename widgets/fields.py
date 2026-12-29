"""Numbers, text, and lists that open."""
from kivy.graphics import (
    Canvas, Color, InstructionGroup, Rectangle, StencilPop, StencilPush)
from kivy.graphics import StencilUnUse, StencilUse, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import (
    ListProperty, NumericProperty, ObjectProperty, StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.dropdown import DropDown
from kivy.uix.textinput import TextInput

from .base import Drawn, Hover, box, write
from .icons import draw_icon
from .buttons import FlatButton
from .theme import theme


class ValueBar(Hover, Drawn):
    """
    A number that you change by dragging, as in Blender. **text** is on the
    left, the **value** on the right.

    **begin** is called before a change, for example to remember the old value
    for undo. If it returns False, nothing changes. **on_change** is called
    while you drag, but not when the program changes the value.
    """
    text = StringProperty()
    unit = StringProperty()
    value = NumericProperty(0)
    min = NumericProperty(0)
    max = NumericProperty(100)
    step = NumericProperty(1)
    digits = NumericProperty(0)
    begin = ObjectProperty(None, allownone=True)
    redraw_on = ('text', 'unit', 'value', 'min', 'max', 'digits', 'hovered')
    __events__ = 'on_change',

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        super().__init__(height=kwargs.pop('height', dp(theme.HEIGHT)),
                         **kwargs)

    def on_change(self, value):
        pass

    def take(self, x):
        part = min(max((x - self.x) / max(self.width, 1), 0), 1)
        value = self.min + part * (self.max - self.min)
        if self.step:
            value = round(value / self.step) * self.step
        value = min(max(value, self.min), self.max)
        if value != self.value:
            self.value = value
            self.dispatch('on_change', value)

    def on_touch_down(self, touch):
        if self.disabled or touch.is_mouse_scrolling or (
                not self.collide_point(*touch.pos)):
            return super().on_touch_down(touch)
        if self.begin is None or self.begin() is not False:
            touch.grab(self)
            self.take(touch.x)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        self.take(touch.x)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        return True

    def draw(self):
        x, y, w, h = *self.pos, *self.size
        box(x, y, w, h, theme.HOVER if self.hovered and not self.disabled
            else theme.WIDGET)
        wide = max(self.max - self.min, 1e-6)
        # It is filled from 0, also if that is in the middle
        zero = min(max(self.min, 0), self.max)
        a, b = sorted(((zero - self.min) / wide,
                       (self.value - self.min) / wide))
        if not self.disabled:
            StencilPush()
            RoundedRectangle(pos=self.pos, size=self.size,
                             radius=[dp(theme.ROUND)])
            StencilUse()
            Color(*theme.SELECTED)
            Rectangle(pos=(x + a * w, y), size=((b - a) * w, h))
            Color(*theme.ACCENT)
            edge = min(max(x + (self.value - self.min) / wide * w, x + dp(1)),
                       x + w - dp(1))
            Rectangle(pos=(edge - dp(1), y), size=(dp(2), h))
            StencilUnUse()
            RoundedRectangle(pos=self.pos, size=self.size,
                             radius=[dp(theme.ROUND)])
            StencilPop()
        ink = theme.FAINT if self.disabled else theme.TEXT
        number = write(f'{self.value:.{int(self.digits)}f}{self.unit}',
                       x + w - dp(10), y + h / 2, 12, ink, 'right')
        write(self.text, x + dp(10), y + h / 2, 12, ink,
              width=w - number - dp(30))


Builder.load_string('''
#:import theme widgets.base.theme
<TextField>:
    background_normal: ''
    background_active: ''
    background_disabled_normal: ''
    background_color: 0, 0, 0, 0
    foreground_color: theme.TEXT
    disabled_foreground_color: theme.FAINT
    hint_text_color: theme.FAINT
    cursor_color: theme.ACCENT
    selection_color: theme.faded(theme.ACCENT, .4)
    font_name: theme.FONT
    font_size: '13sp'
    multiline: False
    write_tab: False
    size_hint_y: None
    height: dp(theme.HEIGHT)
    padding: dp(9), max((self.height - self.line_height) / 2, 0)
    canvas.before:
        Color:
            rgba: theme.BACK if self.focus else theme.WIDGET
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(theme.ROUND)]
        Color:
            rgba: theme.ACCENT if self.focus else (0, 0, 0, 0)
        Line:
            rounded_rectangle: (*self.pos, *self.size, dp(theme.ROUND))
            width: dp(.8)
        Color:
            rgba: theme.TEXT
'''.replace('widgets.', f'{__package__}.'))


class TextField(TextInput):
    """
    One line of text. **on_change** is called when somebody has written
    something and presses Enter or clicks somewhere else. Escape brings the old
    text back.
    """
    value = StringProperty()
    __events__ = 'on_change',

    def on_change(self, value):
        pass

    def on_value(self, *_):
        if not self.focus:
            self.text = self.value

    def on_focus(self, *_):
        if not self.focus and self.text != self.value:
            self.dispatch('on_change', self.text)
            self.text = self.value      # Or what on_change has made of it

    def keyboard_on_key_down(self, window, keycode, text, modifiers):
        if keycode[0] == 27:
            self.text = self.value
        return super().keyboard_on_key_down(window, keycode, text, modifiers)


class MenuRow(ButtonBehavior, Hover, Drawn):
    text = StringProperty()
    chosen = ObjectProperty(False)
    redraw_on = 'text', 'hovered', 'chosen'

    def draw(self):
        if self.hovered:
            box(self.x + dp(4), self.y + dp(1), self.width - dp(8),
                self.height - dp(2), theme.SELECTED, 4)
        if self.chosen:
            draw_icon('check', self.x + dp(17), self.center_y, dp(14),
                      theme.ACCENT)
        write(self.text, self.x + dp(30), self.center_y,
              width=self.width - dp(38))


class Menu(DropDown):
    def __init__(self, **kwargs):
        super().__init__(bar_width=dp(4), scroll_type=['bars'], **kwargs)
        # The list scrolls, and Kivy has its own instructions for that in the
        # same canvas. So the background is a group in front of them.
        self.ground = InstructionGroup()
        self.canvas.before.insert(0, self.ground)
        self.bind(pos=self.redraw, size=self.redraw)
        theme.watch(self)
        self.container.padding = 0, dp(4)

    def redraw(self, *_):
        self.ground.clear()
        # "with" only works with a canvas
        canvas = Canvas()
        with canvas:
            box(*self.pos, *self.size, theme.RAISED, border=theme.HOVER)
        self.ground.add(canvas)


class Select(ButtonBehavior, Hover, Drawn):
    """Opens a list of **options**. One of them is the **value**."""
    options = ListProperty()
    value = StringProperty()
    redraw_on = 'value', 'hovered'
    __events__ = 'on_change',

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        self.menu = None
        super().__init__(height=kwargs.pop('height', dp(theme.HEIGHT)),
                         **kwargs)

    def on_change(self, value):
        pass

    def on_release(self):
        self.menu = Menu(max_height=dp(300))
        for text in self.options:
            row = MenuRow(text=text, chosen=text == self.value,
                          size_hint_y=None, height=dp(28))
            row.bind(on_release=lambda row: self.menu.select(row.text))
            self.menu.add_widget(row)
        self.menu.bind(on_select=lambda _, text: self.choose(text))
        self.menu.open(self)

    def choose(self, text):
        if text != self.value:
            self.value = text
            self.dispatch('on_change', text)

    def draw(self):
        ink = theme.FAINT if self.disabled else theme.TEXT
        box(*self.pos, *self.size, theme.HOVER if self.hovered
            and not self.disabled else theme.WIDGET)
        write(self.value, self.x + dp(10), self.center_y, color=ink,
              width=self.width - dp(36))
        draw_icon('down', self.right - dp(14), self.center_y, dp(13), ink)


class ColorsButton(FlatButton):
    """A small list to choose light or dark colors, or those of the computer.
    It changes the theme by itself. on_change is for saving the choice."""
    CHOICES = {'system': 'Like my computer', 'light': 'Light', 'dark': 'Dark'}
    __events__ = 'on_change',

    def __init__(self, **kwargs):
        self.menu = None
        super().__init__(**{'kind': 'quiet', 'tip': 'Light or dark',
                            **kwargs})

    def on_change(self, choice):
        pass

    def on_release(self):
        self.menu = Menu(auto_width=False, width=dp(170))
        for choice, text in self.CHOICES.items():
            row = MenuRow(text=text, chosen=choice == theme.choice,
                          size_hint_y=None, height=dp(28))
            row.bind(on_release=lambda _, choice=choice: self.menu.select(
                choice))
            self.menu.add_widget(row)
        self.menu.bind(on_select=lambda _, choice: self.choose(choice))
        self.menu.open(self)

    def choose(self, choice):
        theme.choose(choice)
        self.dispatch('on_change', choice)

    def draw(self):
        self.icon = 'moon' if theme.mode == 'dark' else 'sun'
        super().draw()
