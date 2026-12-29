"""The title bar. What macOS says is played here, so it runs everywhere."""
import subprocess
import sys

import pytest

from widgets import FlatButton, TitleBar, frame, mac


class Click:
    is_mouse_scrolling = False
    grab_current = None
    button = 'left'

    def __init__(self, x, y, button='left'):
        self.x, self.y, self.pos, self.button = x, y, (x, y), button
        self.ox, self.oy = x, y
        self.ud = {}

    def grab(self, widget):
        self.grab_current = widget

    def ungrab(self, widget):
        self.grab_current = None

    def move(self, bar, x, y):
        self.x, self.y = self.pos = x, y
        bar.on_touch_move(self)


@pytest.fixture
def said(monkeypatch):
    """What we ask macOS for. said.no is what it refuses."""
    class Said(list):
        no, full = (), False
    said = Said()

    def answer(name, value=True):
        def ask(*_):
            said.append(name)
            return False if name in said.no else value
        monkeypatch.setattr(mac, name, ask)
    for name in 'modern_title_bar', 'usual_title_bar', 'drag', 'zoom', 'dark':
        answer(name)
    answer('double_click_time', .5)
    monkeypatch.setattr(mac, 'is_full_screen', lambda: said.full)
    yield said
    said.no = 'modern_title_bar',
    frame.begin()       # Back to the usual one


@pytest.fixture
def bar():
    bar = TitleBar(width=800)
    button = FlatButton(text='Save')
    bar.add_widget(button)
    bar.button = button
    return bar


def test_room_for_the_three_buttons(said, bar):
    usual = bar.height, list(bar.padding)
    assert usual[1][0] == usual[1][2]       # No gap on the left
    frame.begin()
    assert frame.modern and frame.buttons
    assert bar.height > usual[0] and bar.padding[0] > 5 * usual[1][0]
    said.full = True
    frame.begin()
    assert (bar.height, list(bar.padding)) == usual
    said.full = False
    frame.begin()
    assert bar.padding[0] > 5 * usual[1][0]


def test_macos_says_no(said, bar):
    usual = bar.height, list(bar.padding)
    said.no = 'modern_title_bar',
    frame.begin()
    assert not frame.modern and not frame.buttons
    assert said == ['modern_title_bar', 'usual_title_bar']
    assert (bar.height, list(bar.padding)) == usual
    assert not bar.on_touch_down(Click(500, 20))
    assert 'drag' not in said


def test_drag_and_zoom(said, bar):
    frame.begin()
    said.clear()
    assert not bar.on_touch_down(Click(500, 500))       # Below the bar
    assert not bar.on_touch_down(Click(500, 20, 'right'))
    assert said == []
    click = Click(500, 20)
    assert bar.on_touch_down(click)
    click.move(bar, 501, 20)
    bar.on_touch_up(click)
    assert 'drag' not in said and 'zoom' not in said    # Only a click
    assert bar.on_touch_down(Click(500, 20))
    assert said[-1] == 'zoom' and 'drag' not in said
    said.clear()
    click = Click(500, 20)      # The third click is a new one
    bar.on_touch_down(click)
    for x in 520, 540, 560:
        click.move(bar, x, 20)
    assert said.count('drag') == 1 and 'zoom' not in said
    said.clear()
    bar.on_touch_down(Click(500, 20))       # Not a double-click with the drag
    assert 'zoom' not in said


def test_a_button_does_not_drag_the_window(said, bar):
    frame.begin()
    said.clear()
    bar.do_layout()
    click = Click(*bar.button.center)
    assert bar.on_touch_down(click)
    click.move(bar, click.x + 50, click.y)
    assert said == []


def test_nothing_to_drag_in_full_screen(said, bar):
    said.full = True
    frame.begin()
    said.clear()
    click = Click(500, 20)
    bar.on_touch_down(click)
    click.move(bar, 560, 20)
    assert 'drag' not in said


def test_other_computers_get_a_plain_no():
    """Loads mac.py like on Windows, in a Python of its own"""
    code = (
        "import sys; sys.platform = 'win32'; import importlib.util as u; "
        f"s = u.spec_from_file_location('mac', {mac.__file__!r}); "
        "m = u.module_from_spec(s); s.loader.exec_module(m); "
        "print([m.modern_title_bar(), m.round_corners(9), m.drag(), m.zoom(),"
        " m.dark(True), m.is_full_screen(), m.usual_title_bar()])")
    done = subprocess.run([sys.executable, '-c', code], capture_output=True,
                          text=True)
    assert done.stdout.strip() == str([False] * 7), done.stderr


@pytest.mark.skipif(sys.platform != 'darwin', reason='Only on a Mac')
def test_a_message_that_macos_does_not_know():
    # Without the question before it, this would end the whole program
    with pytest.raises(mac.No):
        mac.tell(mac.kind('NSString'), 'thereIsNoSuchMessage')
    with pytest.raises(mac.No):
        mac.tell(None, 'count')

    @mac.careful
    def ask():
        return mac.tell(mac.kind('NSString'), 'thereIsNoSuchMessage')
    assert ask() is False


@pytest.mark.skipif(sys.platform != 'darwin', reason='Only on a Mac')
def test_the_icon_stays_without_an_app():
    """Started with Python, there is no icon of an app to go back to"""
    assert mac.own_icon() is False
