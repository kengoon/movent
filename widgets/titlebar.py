"""A top bar that is also the title bar of the window, on a Mac."""
import time

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.event import EventDispatcher
from kivy.metrics import dp
from kivy.properties import BooleanProperty

from . import mac
from .panels import Bar
from .theme import theme


class Frame(EventDispatcher):
    """
    The frame of the window.

    modern: if our top bar is the title bar
    buttons: if the red, yellow and green button are above our bar now
    """
    modern = BooleanProperty(False)
    buttons = BooleanProperty(False)

    def __init__(self):
        super().__init__()
        self.check = Clock.create_trigger(self._check, .3)

    def begin(self):
        """Call it when the window has its usual title bar. If macOS says no,
        and on Windows and Linux, it stays like that."""
        if not mac.modern_title_bar():
            mac.usual_title_bar()
            self.modern = self.buttons = False
            return
        if not self.modern:
            self.modern = True
            # Full screen changes the frame, and so does a new size
            for name in 'on_resize', 'on_restore', 'on_maximize':
                Window.fbind(name, self.check)
            theme.fbind('mode', self.color)
        self.color()
        self.buttons = not mac.is_full_screen()

    def color(self, *_):
        mac.dark(theme.mode == 'dark')

    def _check(self, _):
        self.begin()


frame = Frame()


class TitleBar(Bar):
    """
    The bar at the top of your program. After **frame.begin()** on a Mac:

    - it leaves room for the three buttons of the window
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
        frame.bind(buttons=self.fit)
        self.fit()

    def fit(self, *_):
        buttons = frame.buttons
        self.height = dp(self.HIGH if buttons else self.USUAL)
        around = (self.height - dp(theme.HEIGHT)) / 2
        self.padding = (dp(self.ROOM if buttons else 8), around,
                        dp(12 if buttons else 8), around)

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
            mac.zoom()
        else:
            self.last_click = now
            if frame.buttons:       # Not in full screen
                touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        # A click moves nothing. macOS does the rest of the way by itself.
        if abs(touch.x - touch.ox) + abs(touch.y - touch.oy) > dp(2):
            touch.ungrab(self)
            self.last_click = 0
            mac.drag()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            return True
        return super().on_touch_up(touch)
