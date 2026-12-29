"""The menu bar of a Mac"""
import subprocess
import sys

import pytest
from kivy.clock import Clock
from kivy.core.window import Window

import widgets
from widgets import HELP, LINE, Item, mac, menu_bar, menubar
from widgets.mac import Id, Whole, Yes, tell

only_mac = pytest.mark.skipif(
    sys.platform != 'darwin' or Window is None, reason='Only on a Mac')


def bar():
    return tell(menubar.program(), 'mainMenu', gives=Id)


def title(line):
    return menubar.words(tell(line, 'title', gives=Id))


def menu(name):
    return next(tell(line, 'submenu', gives=Id)
                for line in menubar.lines_of(bar()) if title(line) == name)


def look(menu):
    """The title of every item: is it usable, and is there a tick?"""
    tell(menu, 'update')
    return {title(line): (tell(line, 'isEnabled', gives=Yes),
                          bool(tell(line, 'state', gives=Whole)))
            for line in menubar.lines_of(menu) if title(line)}


def pick(menu, i):
    tell(menu, 'performActionForItemAtIndex:', (Whole, i))
    Clock.tick()


@pytest.fixture
def now():
    """What the program does now, and what was chosen"""
    now = {'can': False, 'dark': True, 'name': 'Play', 'done': []}

    def make():
        assert menu_bar('My program', {
            'File': [
                Item(lambda: now['name'], lambda: now['done'].append('play')),
                LINE,
                Item('Save', lambda: now['done'].append('save'), 's',
                     when=lambda: now['can']),
                Item('Broken', print, when=lambda: 1 / 0)],
            HELP: [Item('How?', lambda: now['done'].append('help'))]
        }, settings=[Item('Dark', print, ticked=lambda: now['dark'])])
    now['make'] = make
    if sys.platform == 'darwin':
        make()
    return now


@only_mac
def test_menus_and_names(now):
    assert [title(line) for line in menubar.lines_of(bar())] == [
        'My program', 'File', 'Window', 'Help']
    names = look(menu('My program'))
    assert {'About My program', 'Hide My program', 'Quit My program',
            'Settings'} <= set(names)


@only_mac
def test_again_replaces_the_old_ones(now):
    now['make']()
    assert [title(line) for line in menubar.lines_of(bar())] == [
        'My program', 'File', 'Window', 'Help']
    assert len(menubar.items) == 5


@only_mac
def test_grey_names_and_ticks(now):
    # An error in a question makes the item grey, and doesn't end the program
    assert look(menu('File')) == {
        'Play': (True, False), 'Save': (False, False),
        'Broken': (False, False)}
    now.update(can=True, name='Stop')
    assert look(menu('File'))['Save'] == look(menu('File'))['Stop'] == (
        True, False)
    settings = next(tell(line, 'submenu', gives=Id) for line in
                    menubar.lines_of(menu('My program'))
                    if title(line) == 'Settings')
    assert look(settings) == {'Dark': (True, True)}
    now['dark'] = False
    assert look(settings) == {'Dark': (True, False)}


@only_mac
def test_choose(now):
    now['can'] = True
    pick(menu('File'), 0)
    pick(menu('File'), 2)
    pick(menu(HELP), 0)
    assert now['done'] == ['play', 'save', 'help']


@only_mac
def test_shortcuts_are_not_done_twice(now, monkeypatch):
    """Kivy gets the key too"""
    now['can'] = True
    event = {'type': menubar.KEY_DOWN, 'modifierFlags': menubar.COMMAND}

    def play(thing, message, *values, gives=None):
        if message == 'currentEvent':
            return 1
        return event[message] if message in event else tell(
            thing, message, *values, gives=gives)
    monkeypatch.setattr(menubar, 'tell', play)
    pick(menu('File'), 2)
    assert now['done'] == []
    event['modifierFlags'] = 0      # The Enter key, in the open menu
    pick(menu('File'), 2)
    assert now['done'] == ['save']


def test_other_computers(monkeypatch):
    monkeypatch.setattr(mac, 'objc', None)
    assert menu_bar('My program', {'File': [Item('Save', print)]}) is False


def test_it_imports_on_windows():
    # Kivy itself has to know the real computer, so it is loaded first
    code = "import sys, kivy.core.window, kivy.uix.modalview, " \
           "kivy.uix.textinput, kivy.uix.dropdown, kivy.uix.scrollview; " \
           "sys.platform = 'win32'; from widgets import mac, menubar; " \
           "print(mac.objc, menubar.menu_bar('A', {'File': []}))"
    done = subprocess.run(
        [sys.executable, '-c', code], capture_output=True, text=True,
        cwd=widgets.__path__[0] + '/..')
    assert done.stdout.strip().endswith('None False'), done.stderr
