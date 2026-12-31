"""A top bar that is also the title bar of the window, on a Mac and Linux."""
import time

from kivy.app import App
from kivy.base import stopTouchApp
from kivy.clock import Clock
from kivy.config import Config
from kivy.core.window import Window
from kivy.event import EventDispatcher
from kivy.graphics import Color, Line
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.boxlayout import BoxLayout

from . import linux, mac
from .buttons import FlatButton
from .panels import Bar
from .theme import theme


class Edges:
    """Kivy asks this where the window can be dragged. The edges are Kivy's
    work, and the bar is ours, because Kivy would take its double-clicks."""

    def collide_point(self, x, y):
        return False


class Frame(EventDispatcher):
    """
    The frame of the window.

    modern: if our top bar is the title bar
    buttons: if the red, yellow and green button are above our bar now
    own: if our bar has to draw the buttons, on Linux
    big: if the window fills the screen, on Linux
    """
    modern = BooleanProperty(False)
    buttons = BooleanProperty(False)
    own = BooleanProperty(False)
    big = BooleanProperty(False)
    EDGE = 5        # So many pixels at the edges change the size
    arrow = 'arrow'

    def __init__(self):
        super().__init__()
        self.check = Clock.create_trigger(self._check, .3)
        self.edges = Edges()

    def begin(self):
        """Call it when the window has its usual title bar. If the computer
        says no, and on Windows, it stays like that."""
        if mac.modern_title_bar():
            self.follow()
            self.color()
            self.buttons = not mac.is_full_screen()
        elif self.own:
            self.big = linux.is_big()
            # What fills the screen has no edges to pull
            Config.set('graphics', 'resizable', int(not self.big))
            self.outline()
        elif linux.can_move() and self.take_title_bar():
            self.own = True
            self.follow()
            Window.bind(mouse_pos=self.point, on_show=self.check)
            theme.fbind('mode', self.outline)
            self.outline()
        else:
            mac.usual_title_bar()
            self.modern = self.buttons = False

    def follow(self):
        if not self.modern:
            self.modern = True
            # Full screen changes the frame, and so does a new size
            for name in 'on_resize', 'on_restore', 'on_maximize':
                Window.fbind(name, self.check)
            theme.fbind('mode', self.color)

    def take_title_bar(self):
        Window.custom_titlebar = True
        if Window.set_custom_titlebar(self.edges):
            return True
        Window.custom_titlebar = False
        return False

    def outline(self, *_):
        """Without a shadow, a thin line shows where the window ends"""
        canvas = Window.canvas.after
        canvas.remove_group('outline')
        if not self.big:
            w, h = Window.size
            canvas.add(Color(*theme.HOVER, group='outline'))
            canvas.add(Line(rectangle=(.5, .5, w - 1, h - 1), width=1,
                            group='outline'))

    def point(self, _, pos):
        """The mouse becomes an arrow with two ends at the edges"""
        (x, y), (w, h) = pos, Window.size
        left, right = x < self.EDGE, x > w - self.EDGE
        down, up = y < self.EDGE, y > h - self.EDGE
        arrow = 'arrow' if self.big else (
            'size_nwse' if left and up or right and down else
            'size_nesw' if right and up or left and down else
            'size_we' if left or right else
            'size_ns' if up or down else 'arrow')
        if arrow != self.arrow:     # Others may change it in the middle
            self.arrow = arrow
            Window.set_system_cursor(arrow)

    def zoom(self):
        """Fills the screen, or goes back"""
        if mac.zoom() or not self.own:
            return
        if linux.is_big():
            Window.restore()
        else:
            Window.maximize()
        self.check()

    def close(self):
        """Like the button of a usual title bar: the program may say no"""
        if not Window.dispatch('on_request_close'):
            app = App.get_running_app()
            app.stop() if app else stopTouchApp()

    def color(self, *_):
        mac.dark(theme.mode == 'dark')

    def _check(self, _):
        self.begin()


frame = Frame()


class OwnButtons(BoxLayout):
    """Minimize, zoom and close, for a window that has no buttons"""

    def __init__(self, **kwargs):
        super().__init__(size_hint=(None, None), spacing=dp(2),
                         height=dp(theme.HEIGHT), **kwargs)
        self.bind(minimum_width=self.setter('width'))
        for icon, tip, action in (
                ('minus', 'Minimize', Window.minimize),
                ('bigger', 'Fill the screen', frame.zoom),
                ('close', 'Close', frame.close)):
            button = FlatButton(icon=icon, tip=tip, kind='quiet')
            button.bind(on_release=lambda _, action=action: action())
            self.add_widget(button)
        self.zoom = self.children[1]
        frame.bind(big=self.show)
        self.show()

    def show(self, *_):
        self.zoom.icon = 'smaller' if frame.big else 'bigger'
        self.zoom.tip = 'Make it smaller' if frame.big else 'Fill the screen'


class TitleBar(Bar):
    """
    The bar at the top of your program. After **frame.begin()** on a Mac or on
    Linux:

    - it has the three buttons of the window. On Linux it draws them itself.
    - drag its empty parts to move the window
    - double-click them to zoom

    On other computers it is a usual Bar.
    """
    last_click = 0
    USUAL, HIGH = 44, 52    # HIGH fits to the three buttons
    ROOM = 86               # For them, on the left

    def __init__(self, **kwargs):
        super().__init__(**{'size_hint_y': None, 'spacing': dp(6),
                            'line': 'bottom', **kwargs})
        self.own = OwnButtons()
        frame.bind(buttons=self.fit, own=self.fit)
        self.fit()

    def add_widget(self, widget, index=0, **kwargs):
        # The buttons of the window stay on the right
        if self.own.parent is self and index == 0:
            index = 1
        super().add_widget(widget, index, **kwargs)

    def fit(self, *_):
        buttons = frame.buttons
        self.height = dp(self.HIGH if buttons else self.USUAL)
        around = (self.height - dp(theme.HEIGHT)) / 2
        self.padding = (dp(self.ROOM if buttons else 8), around,
                        dp(12 if buttons else 8), around)
        if frame.own and not self.own.parent:
            self.add_widget(self.own)
        elif not frame.own and self.own.parent:
            self.remove_widget(self.own)

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if not frame.modern or touch.is_mouse_scrolling or not (
                self.opacity and self.collide_point(*touch.pos)) or (
                getattr(touch, 'button', 'left') != 'left'):
            return False
        now = time.monotonic()
        if now - self.last_click < (mac.double_click_time() or .5):
            self.last_click = 0
            frame.zoom()
        else:
            self.last_click = now
            if frame.buttons or frame.own:      # Not in full screen
                touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        # A click moves nothing. The computer does the rest of the way.
        if abs(touch.x - touch.ox) + abs(touch.y - touch.oy) > dp(2):
            touch.ungrab(self)
            self.last_click = 0
            mac.drag() or linux.drag(
                touch.ox, Window.height - touch.oy)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            return True
        return super().on_touch_up(touch)
