"""Buttons, switches, and a choice between a few things."""
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty, OptionProperty,
    StringProperty)
from kivy.uix.behaviors import ButtonBehavior

from .base import Drawn, Hover, box, text_width, write
from .icons import draw_icon
from .theme import theme

KINDS = {       # Its color, and that below the mouse
    'normal': ('WIDGET', 'HOVER'),
    'primary': ('ACCENT', 'ACCENT_HOVER'),
    'good': ('GOOD', 'GOOD_HOVER'),
    'quiet': (None, 'HOVER')}


class FlatButton(ButtonBehavior, Hover, Drawn):
    """
    A button with a **text**, an **icon**, or both. **kind** is 'normal',
    'primary' (blue), 'good' (green) or 'quiet' (no box until the mouse is
    there). It is as wide as it needs, or give it a size_hint_x.
    """
    text = StringProperty()
    icon = StringProperty()
    kind = OptionProperty('normal', options=list(KINDS))
    active = BooleanProperty(False)
    fit = NumericProperty(0)
    redraw_on = 'text', 'icon', 'kind', 'active', 'hovered', 'state'

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint', (None, None))
        super().__init__(height=kwargs.pop('height', dp(theme.HEIGHT)),
                         **kwargs)
        self.fbind('text', self.measure)
        self.fbind('icon', self.measure)
        self.fbind('size_hint_x', self.measure)
        self.measure()

    def measure(self, *_):
        self.fit = dp(theme.HEIGHT) if not self.text else (
            text_width(self.text) + dp(24 + (20 if self.icon else 0)))
        if self.size_hint_x is None:
            self.width = self.fit

    def draw(self):
        normal, hover = (getattr(theme, name) if name else (0, 0, 0, 0)
                         for name in KINDS[self.kind])
        color = theme.SELECTED if self.active else (
            hover if self.hovered or self.state == 'down' else normal)
        ink = theme.MUTED if self.kind == 'quiet' and not (
            self.hovered or self.active) else (
            theme.ON_ACCENT if self.kind in ('primary', 'good')
            and not self.active else theme.TEXT)
        if self.disabled:
            color, ink = theme.faded(normal, normal[3] * .4), theme.FAINT
        box(*self.pos, *self.size, color)
        wide = text_width(self.text)
        x = self.center_x - (wide + dp(20)) / 2 if self.text else (
            self.center_x - dp(8))
        if self.icon:
            draw_icon(self.icon, x + dp(8), self.center_y, dp(17), ink)
            x += dp(20)
        else:
            x = self.center_x - wide / 2
        if self.text:
            write(self.text, max(x, self.x + dp(6)), self.center_y, color=ink,
                  width=self.width - dp(12))


class IconToggle(FlatButton):
    """A button that stays down: **active**. **on_change** is only called when
    somebody clicks it, and not when the program changes it."""
    __events__ = 'on_change',

    def on_release(self):
        self.active = not self.active
        self.dispatch('on_change', self.active)

    def on_change(self, active):
        pass


class SwitchRow(ButtonBehavior, Hover, Drawn):
    """A text with a switch on the right: **active**. The whole row can be
    clicked."""
    text = StringProperty()
    active = BooleanProperty(False)
    redraw_on = 'text', 'active', 'hovered'
    __events__ = 'on_change',

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        super().__init__(height=kwargs.pop('height', dp(theme.HEIGHT)),
                         **kwargs)

    def on_release(self):
        self.active = not self.active
        self.dispatch('on_change', self.active)

    def on_change(self, active):
        pass

    def draw(self):
        ink = theme.FAINT if self.disabled else (
            theme.TEXT if self.hovered or self.active else theme.MUTED)
        write(self.text, self.x, self.center_y, color=ink,
              width=self.width - dp(44))
        w, h = dp(32), dp(18)
        x, y = self.right - w, self.center_y - h / 2
        box(x, y, w, h, theme.ACCENT if self.active else (
            theme.HOVER if self.hovered else theme.WIDGET), 9)
        r = h - dp(5)
        box(x + w - r - dp(2.5) if self.active else x + dp(2.5), y + dp(2.5),
            r, r, theme.ON_ACCENT if self.active else theme.MUTED, 9)


class Choice(Hover, Drawn):
    """A few **options** next to each other. One of them is the **value**."""
    options = ListProperty()
    value = StringProperty()
    redraw_on = 'options', 'value', 'hovered'
    __events__ = 'on_change',

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        super().__init__(height=kwargs.pop('height', dp(theme.HEIGHT)),
                         **kwargs)

    def on_change(self, value):
        pass

    def on_touch_down(self, touch):
        if self.disabled or not self.options or touch.is_mouse_scrolling or (
                not self.collide_point(*touch.pos)):
            return super().on_touch_down(touch)
        i = int((touch.x - self.x) / self.width * len(self.options))
        value = self.options[min(i, len(self.options) - 1)]
        if value != self.value:
            self.value = value
            self.dispatch('on_change', value)
        return True

    def draw(self):
        box(*self.pos, *self.size, theme.WIDGET)
        if not self.options:
            return
        wide = self.width / len(self.options)
        for i, text in enumerate(self.options):
            chosen = text == self.value and not self.disabled
            if chosen:
                box(self.x + i * wide + dp(2), self.y + dp(2), wide - dp(4),
                    self.height - dp(4), theme.SELECTED, 5)
            write(text, self.x + (i + .5) * wide, self.center_y, 12,
                  theme.TEXT if chosen else
                  theme.FAINT if self.disabled else theme.MUTED,
                  'center', width=wide - dp(6))
