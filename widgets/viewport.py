"""The place in the middle, where the drawing is."""
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty
from kivy.uix.stencilview import StencilView

from .theme import theme


class Viewport(StencilView):
    """
    A field with a grid and the ground. Nothing is drawn outside of it. Make
    your own class, and draw in **draw_world**. **to_screen** tells you where a
    point of your world is, and **to_world** is the other way round.

    zoom: so many pixels is one step in your world
    origin: where 0, 0 is: a part of the width, and dp from the bottom
    ground: if there is a ground below 0
    color, ground_color: None for those of the theme
    """
    zoom = NumericProperty(1)
    origin = ListProperty([.5, 64])
    grid = NumericProperty(50)
    ground = BooleanProperty(True)
    color = ListProperty(None, allownone=True)
    ground_color = ListProperty(None, allownone=True)

    def __init__(self, **kwargs):
        self.redraw = Clock.create_trigger(self.draw, -1)
        super().__init__(**kwargs)
        for name in ('pos', 'size', 'zoom', 'origin', 'grid', 'ground',
                     'color', 'ground_color'):
            self.fbind(name, self.redraw)
        theme.watch(self)
        self.redraw()

    @property
    def zero(self):
        return self.x + self.width * self.origin[0], self.y + dp(
            self.origin[1])

    def to_screen(self, x, y):
        a, b = self.zero
        return a + x * self.zoom, b + y * self.zoom

    def to_world(self, x, y):
        a, b = self.zero
        return (x - a) / self.zoom, (y - b) / self.zoom

    def draw_back(self):
        """What is behind the grid, for example a photo"""

    def draw_world(self):
        """Draw your things here"""

    def draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(*(self.color or theme.VIEW))
            Rectangle(pos=self.pos, size=self.size)
            self.draw_back()
            self.draw_grid()
            self.draw_world()

    def draw_grid(self):
        left, bottom = self.zero
        if self.ground:
            Color(*(self.ground_color or theme.VIEW_GROUND))
            Rectangle(pos=self.pos, size=(self.width, bottom - self.y))
        step = self.grid * self.zoom
        if step < 4:
            return
        for start, first, last, upright in (
                (left, self.x, self.right, True),
                (bottom, self.y, self.top, False)):
            i = int((first - start) // step) + 1
            while start + i * step < last:
                at = start + i * step
                Color(*theme.GRID[:3], .12 if i % 4 == 0 else .055)
                Line(points=(at, self.y, at, self.top) if upright
                     else (self.x, at, self.right, at), width=1)
                i += 1
        Color(*theme.GRID[:3], .4 if self.ground else .2)
        Line(points=(self.x, bottom, self.right, bottom), width=dp(.7))
