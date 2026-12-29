"""
The menu bar at the top of the screen, on a Mac. Windows and Linux don't have
one, and nothing happens there.

    menu_bar('My program', {
        'File': [Item('Open...', self.ask),
                 LINE,
                 Item('Save', self.save, key='s')],
        HELP: [Item('How does it work?', self.help)]})
"""
import ctypes

from kivy.clock import Clock

from . import mac
from .mac import Id, Text, Whole, Yes, kind, tell

LINE = None         # Between two groups of items
HELP = 'Help'       # This menu is the last one. macOS adds a search field.
SHIFT, COMMAND = 1 << 17, 1 << 20
KEY_DOWN = 10


class Item:
    """
    One line of a menu.

    text: what you read, or a function that returns it
    do: what happens when you choose it
    key: the shortcut with Cmd, as you read it in the menu. The keys themselves
        still go to your program (Window.on_key_down), and do isn't called.
    shift: if the shortcut also needs Shift
    when: a function. If it returns False, the item is grey.
    ticked: a function. If it returns True, there is a tick next to it.
    """
    def __init__(self, text, do, key='', shift=False, when=None, ticked=None):
        self.text, self.do, self.key, self.shift = text, do, key, shift
        self.when, self.ticked = when, ticked

    def label(self):
        return self.text() if callable(self.text) else self.text


items = []          # The number of an item is its place here
added = []          # Our menus, to take them away again
helper = None       # The thing that macOS talks to
name_now = None


def text(words):
    return tell(kind('NSString'), 'stringWithUTF8String:',
                (Text, words.encode()), gives=Id)


def words(thing):
    return (tell(thing, 'UTF8String', gives=Text) or b'').decode()


def program():
    return tell(kind('NSApplication'), 'sharedApplication', gives=Id)


# macOS calls these two. An error must not get out of them.

@ctypes.CFUNCTYPE(None, Id, Id, Id)
def chosen(_, __, line):
    """You have chosen an item"""
    try:
        event = tell(program(), 'currentEvent', gives=Id)
        if event and tell(event, 'type', gives=Whole) == KEY_DOWN and (
                tell(event, 'modifierFlags', gives=Whole) & COMMAND):
            return      # A shortcut. Kivy gets it too, and once is enough.
        item = items[tell(line, 'tag', gives=Whole)]
    except (mac.No, IndexError):
        return
    Clock.schedule_once(lambda _: item.do())


@ctypes.CFUNCTYPE(Yes, Id, Id, Id)
def usable(_, __, line):
    """macOS asks this before it shows an item"""
    try:
        item = items[tell(line, 'tag', gives=Whole)]
        tell(line, 'setTitle:', (Id, text(item.label())))
        if item.ticked:
            tell(line, 'setState:', (Whole, int(bool(item.ticked()))))
        return bool(item.when is None or item.when())
    except Exception:
        return False


def make_helper():
    global helper
    if helper is None:
        new = mac.new_class('KivyMenuHelper', {
            'chosen:': (chosen, 'v@:@'), 'validateMenuItem:': (usable, 'B@:@')})
        helper = tell(tell(new, 'alloc', gives=Id), 'init', gives=Id)
    return helper


def make_menu(title, lines):
    menu = tell(tell(kind('NSMenu'), 'alloc', gives=Id), 'initWithTitle:',
                (Id, text(title)), gives=Id)
    for item in lines:
        if item is LINE:
            line = tell(kind('NSMenuItem'), 'separatorItem', gives=Id)
        else:
            line = tell(
                tell(kind('NSMenuItem'), 'alloc', gives=Id),
                'initWithTitle:action:keyEquivalent:',
                (Id, text(item.label())),
                (Id, mac.objc.sel_registerName(b'chosen:')),
                (Id, text(item.key)), gives=Id)
            tell(line, 'setKeyEquivalentModifierMask:', (
                Whole, COMMAND | (SHIFT if item.shift else 0)))
            tell(line, 'setTarget:', (Id, make_helper()))
            tell(line, 'setTag:', (Whole, len(items)))
            items.append(item)
        tell(menu, 'addItem:', (Id, line))
    return menu


def lines_of(menu):
    return [tell(menu, 'itemAtIndex:', (Whole, i), gives=Id)
            for i in range(tell(menu, 'numberOfItems', gives=Whole))]


def rename(bar, name):
    """The first menu has the name of the program. That is "python", if you
    start it with Python."""
    global name_now
    first = lines_of(bar)[0]
    menu = tell(first, 'submenu', gives=Id)
    old = name_now or words(tell(tell(
        kind('NSProcessInfo'), 'processInfo', gives=Id), 'processName',
        gives=Id))
    for line in lines_of(menu):
        title = words(tell(line, 'title', gives=Id))
        if title.endswith(f' {old}'):       # About, Hide and Quit
            tell(line, 'setTitle:', (
                Id, text(title.removesuffix(old) + name)))
    for thing in first, menu:
        tell(thing, 'setTitle:', (Id, text(name)))
    name_now = name


def set_settings(bar, lines):
    """Settings is in the menu of the program, and it is empty at first"""
    menu = tell(lines_of(bar)[0], 'submenu', gives=Id)
    for line in lines_of(menu):
        if words(tell(line, 'keyEquivalent', gives=Id)) == ',' or (
                words(tell(line, 'title', gives=Id)) == 'Settings'):
            tell(line, 'setTitle:', (Id, text('Settings')))
            tell(line, 'setKeyEquivalent:', (Id, text('')))
            tell(line, 'setSubmenu:', (Id, make_menu('Settings', lines)))
            return


@mac.careful
def menu_bar(name, menus, settings=None):
    """
    Makes the menu bar. Call it when your program has started. You can call it
    again, and the new menus replace the old ones.

    name: the name of your program
    menus: the title of every menu, and its items
    settings: items for Settings, in the menu with the name of the program
    """
    bar = tell(program(), 'mainMenu', gives=Id)
    while added:
        tell(bar, 'removeItem:', (Id, added.pop()))
    items.clear()
    rename(bar, name)
    if settings:
        set_settings(bar, settings)
    place = 1       # After the menu of the program, and before Window
    for title, lines in menus.items():
        line = tell(tell(kind('NSMenuItem'), 'alloc', gives=Id), 'init',
                    gives=Id)
        menu = make_menu(title, lines)
        tell(line, 'setTitle:', (Id, text(title)))
        tell(line, 'setSubmenu:', (Id, menu))
        if title == HELP:
            tell(bar, 'addItem:', (Id, line))
            tell(program(), 'setHelpMenu:', (Id, menu))
        else:
            tell(bar, 'insertItem:atIndex:', (Id, line), (Whole, place))
            place += 1
        added.append(line)
    return True
