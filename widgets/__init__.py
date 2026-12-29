"""
Widgets for tools that look like Rigby2D or Blender. They only need Kivy, so
you can copy this folder into any project. See README.md, and

    python -m widgets
"""
from .theme import theme
from .base import Drawn, Hover, Tip, box, text_width, write
from .buttons import Choice, FlatButton, IconToggle, SwitchRow
from .dialogs import Dialog, FileDialog
from .fields import ColorsButton, Select, TextField, ValueBar
from .icons import ICONS, draw_icon
from .menubar import HELP, LINE, Item, menu_bar
from .panels import (
    Bar, Caption, Card, Header, ItemList, Section, Words)
from .splash import Splash, open_window
from .timeline import Timeline
from .titlebar import TitleBar, frame
from .viewport import Viewport
