"""
All colors and sizes. Change them here, and every widget changes.

    theme.choose('system')      # Like the computer. Or 'light', or 'dark'

Widgets that are already on the screen change at once.
"""
import pathlib
import threading
import time
from weakref import WeakSet

from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.event import EventDispatcher
from kivy.properties import ListProperty, StringProperty
from kivy.utils import get_color_from_hex, get_hex_from_color

from . import system

# The font of all widgets. Only they use it, so your own labels stay the same.
FONT = 'Inter'
FONTS = pathlib.Path(__file__).parent / 'fonts'
LabelBase.register(FONT, str(FONTS / 'Inter-Regular.ttf'),
                   fn_bold=str(FONTS / 'Inter-SemiBold.ttf'))

COLORS = {              # dark, light
    'BACK': ('#141516', '#eaecf0'),             # Behind everything
    'PANEL': ('#1b1c1e', '#f6f7f9'),
    'RAISED': ('#232427', '#ffffff'),           # Headers and cards
    'WIDGET': ('#2f3135', '#dde1e8'),
    'HOVER': ('#3b3e44', '#cdd3dc'),
    'LINE': ('#303237', '#d5d9e0'),
    'TEXT': ('#e6e7e9', '#1f2329'),
    'MUTED': ('#a0a4ab', '#59616d'),
    'FAINT': ('#6d7178', '#8b929d'),
    'ACCENT': ('#5a8fd6', '#2f72cc'),
    'ACCENT_HOVER': ('#6d9de0', '#4283dc'),
    'ON_ACCENT': ('#ffffff', '#ffffff'),        # Text on a blue or green box
    'SELECTED': ('#2d4f7c', '#c9ddf8'),
    'GOOD': ('#3d8f62', '#2b8354'),
    'GOOD_HOVER': ('#48a572', '#349663'),
    'WARNING': ('#e0a83f', '#a86400'),
    'DANGER': ('#d9655c', '#cc4339'),
    'VIEW': ('#7b818b', '#ccd1d9'),             # Behind a drawing
    'VIEW_GROUND': ('#565b64', '#b0b6c0'),
    'GRID': ('#ffffff', '#3a4250')}


# One Kivy property for each color, so that kv notices when it changes
Colors = type('Colors', (EventDispatcher,), {
    name: ListProperty([0, 0, 0, 1]) for name in COLORS})


class Theme(Colors):
    """
    mode: the colors that you see now, 'dark' or 'light'
    choice: what the person wants: 'system', 'light' or 'dark'
    """
    mode = StringProperty()
    choice = StringProperty()
    LOOK_EVERY = 2      # Seconds between two questions to the computer

    FONT = FONT
    HEIGHT = 28     # Of buttons and fields, in dp
    ROUND = 6
    SMALL, NORMAL, LARGE, HUGE = 11, 13, 16, 24     # Text, in sp

    def __init__(self, mode='dark'):
        super().__init__()
        self.drawn = WeakSet()
        self.watcher = None
        self.use(mode)

    def choose(self, choice):
        """'system' follows the computer, also when it changes later. If the
        computer doesn't say what it wants, it is dark."""
        if choice not in ('system', 'light', 'dark'):
            raise ValueError(f'There is no {choice}')
        self.choice = choice
        if choice != 'system':
            self.use(choice)
            return
        self.use(system.wanted() or 'dark')
        if not self.watcher:
            # It asks next to the program, so that nothing has to wait
            self.watcher = threading.Thread(target=self.look, daemon=True)
            self.watcher.start()

    def look(self):
        while True:
            time.sleep(self.LOOK_EVERY)
            if self.choice == 'system':
                mode = system.wanted()
                if mode and mode != self.mode:
                    # Kivy can only draw from its own thread
                    Clock.schedule_once(lambda _, mode=mode: self.follow(mode))

    def follow(self, mode):
        if self.choice == 'system' and mode != self.mode:
            self.use(mode)

    def use(self, mode):
        """Changes all colors: 'dark' or 'light'"""
        i = ('dark', 'light').index(mode)
        for name, both in COLORS.items():
            setattr(self, name, get_color_from_hex(both[i]))
        self.mode = mode
        for widget in list(self.drawn):
            widget.redraw()

    def watch(self, widget):
        """Calls the redraw of this widget when the colors change"""
        self.drawn.add(widget)

    def hex(self, name):
        """For texts with markup: [color=...]"""
        return get_hex_from_color(getattr(self, name))

    @staticmethod
    def faded(rgba, alpha):
        return [*rgba[:3], alpha]


theme = Theme()
