"""The widgets that can be copied into other projects"""
import ast
import pathlib
import shutil
import sys
import time

import pytest
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.tests.common import UnitTestTouch
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

import widgets
from widgets import (
    Choice, Dialog, Drawn, FileDialog, ItemList, Section, TextField, Timeline,
    ValueBar, Words, theme)

FOLDER = pathlib.Path(widgets.__file__).parent


def frames(count=3):
    for _ in range(count):
        Clock.tick()


def listen(widget, *events):
    heard = []
    for event in events or ('on_change',):
        widget.bind(**{event: lambda _, *args, event=event: heard.append(
            args if events else args[0])})
    return heard


def test_the_folder_needs_nothing_else():
    for file in FOLDER.glob('*.py'):
        for node in ast.walk(ast.parse(file.read_text('utf-8'))):
            if isinstance(node, ast.ImportFrom) and not node.level:
                names = [node.module]
            elif isinstance(node, ast.Import):
                names = [one.name for one in node.names]
            else:
                continue
            for name in names:
                name = name.split('.')[0]
                assert name in ('kivy', 'widgets') or (
                    name in sys.stdlib_module_names), (file.name, name)


def test_every_icon_can_be_drawn():
    from kivy.graphics import Canvas
    for name in widgets.ICONS:
        canvas = Canvas()
        with canvas:
            widgets.draw_icon(name, 50, 50, 24, (1, 1, 1, 1))
        assert canvas.children, name


def test_only_a_person_calls_on_change():
    bar = ValueBar(min=-10, max=10, x=0, width=100)
    heard = listen(bar)
    bar.value = 3
    assert heard == []
    bar.take(100)
    bar.take(500)
    bar.take(25)
    assert heard == [10, -5] and bar.value == -5


class Click:
    is_mouse_scrolling = False
    grab_current = None

    def __init__(self, x, y):
        self.x = self.ox = x
        self.y = self.oy = y
        self.pos, self.ud = (x, y), {}

    def grab(self, widget):
        self.grab_current = widget

    def ungrab(self, widget):
        self.grab_current = None

    def move(self, x):
        self.x = x


def test_begin_can_refuse_a_change():
    bar = ValueBar(max=100, size=(100, 20), begin=lambda: False)
    bar.on_touch_down(Click(70, 5))
    assert bar.value == 0
    bar.begin = lambda: None
    bar.on_touch_down(Click(70, 5))
    assert bar.value == 70


def test_choice():
    choice = Choice(options=['a', 'b', 'c'], value='a', width=90)
    heard = listen(choice)
    for x in 5, 45, 89:
        choice.on_touch_down(Click(x, 5))
    assert heard == ['b', 'c'] and choice.value == 'c'


def test_text_field_takes_the_text_when_you_leave_it():
    field = TextField(value='1')
    heard = listen(field)
    field.focus = True
    field.text = '2'
    field.focus = False
    assert heard == ['2'] and field.text == '1'     # Nobody has taken it
    field.bind(on_change=lambda _, text: setattr(field, 'value', text))
    field.focus = True
    field.text = '3'
    field.focus = False
    assert field.text == field.value == '3'


def test_the_menu_keeps_the_instructions_for_scrolling():
    from kivy.graphics import StencilPush
    from widgets.fields import Menu
    menu = Menu()
    menu.size = 200, 100
    menu.pos = 20, 20
    kinds = [type(one) for one in menu.canvas.before.children]
    assert StencilPush in kinds
    assert kinds.index(StencilPush) > 0     # The background comes first


def test_the_new_tip_is_not_hidden_by_the_old_widget():
    from kivy.uix.floatlayout import FloatLayout
    from widgets import FlatButton, Tip
    room = FloatLayout(size=(500, 100))
    buttons = [FlatButton(text=str(i), tip=f'tip {i}', pos=(i * 100, 0),
                          size=(90, 40), size_hint=(None, None))
               for i in range(5)]
    for button in buttons:
        room.add_widget(button)
    Window.add_widget(room)
    try:
        for i in 0, 3, 1, 4, 2, 0:
            # Buttons are smaller on a screen that is less sharp
            Window.mouse_pos = tuple(buttons[i].center)
            assert [one.hovered for one in buttons].index(True) == i
            assert Tip.event
        Window.mouse_pos = 40, 99
        assert not Tip.event and not any(one.hovered for one in buttons)
    finally:
        Window.remove_widget(room)


def test_section():
    section = Section(title='Numbers', width=200)
    section.add_widget(ValueBar())
    section.add_widget(Words(text='Hello'))
    frames()
    full = section.height
    assert full > section.header.height > 0
    section.opened = False
    frames()
    assert section.height == section.header.height
    section.shown = False
    frames()
    assert section.height == 0
    section.shown = section.opened = True
    frames()
    assert section.height == full
    hidden = Section(shown=False)
    hidden.add_widget(ValueBar())
    frames()
    assert hidden.height == 0


def test_item_list_shows_the_chosen_one():
    items = ItemList(items=[f'item {i}' for i in range(60)], size=(100, 200),
                     size_hint=(None, None))
    Window.add_widget(items)
    try:
        heard = listen(items)
        items.value = 'item 50'
        frames()
        texts = {getattr(row, 'text', '') for row in items.walk()}
        assert 'item 50' in texts and 'item 0' not in texts and heard == []
        items.choose('item 49')
        assert heard == ['item 49']
    finally:
        Window.remove_widget(items)


def test_dialog_stays_open_if_there_is_a_problem():
    got = []

    def done(answer, text):
        got.append((answer, text))
        return 'Too short' if len(text) < 3 else None
    dialog = Dialog(['OK', 'Go back'], done, field='ab', with_field=True)
    closed = []
    dialog.dismiss = lambda: closed.append(True)
    dialog.answer('OK')
    assert dialog.text == 'Too short' and not closed
    field = dialog.ids.field
    field.focus = True
    field.text = 'abc'
    field.focus = False     # A click on OK does this first
    dialog.answer('OK')
    assert got[-1] == ('OK', 'abc') and closed


def test_file_dialog(tmp_path):
    for name in 'b.PNG', 'a.txt', '.hidden.png':
        (tmp_path / name).touch()
    (tmp_path / 'inside').mkdir()
    got = []
    dialog = FileDialog(got.append, ['.png'], tmp_path)
    files = dialog.ids.files
    assert [one['text'] for one in files.items] == ['inside', 'b.PNG']
    files.choose('b.PNG')
    dialog.take()
    assert got == [str(tmp_path / 'b.PNG')]
    files.choose('inside')
    assert dialog.path == str(tmp_path / 'inside')
    dialog.go(tmp_path / 'nothing')
    assert dialog.problem and dialog.path == str(tmp_path / 'inside')
    folders = FileDialog(got.append, path=tmp_path)
    folders.take()
    assert got[-1] == str(tmp_path)


def test_timeline():
    line = Timeline(length=1, keys=[0, .5, 1], span=[.2, .3],
                    size=(800, 200))
    heard = listen(line, 'on_seek', 'on_grab', 'on_key', 'on_span', 'on_drop')

    def drag(time, row, to=None):
        heard.clear()
        touch = Click(line.x_of(time), line.row(row))
        line.on_touch_down(touch)
        if to is not None:
            touch.move(line.x_of(to))
            line.on_touch_move(touch)
        line.on_touch_up(touch)
        return heard
    assert drag(.7, 0) == [(pytest.approx(.7),)]
    assert drag(.5, 0) == [(.5,)]       # A click on a key moves nothing
    assert drag(.5, 0, .6) == [(.5,), (), (1, pytest.approx(.6)), ()]
    assert drag(.3, 1, .4) == [(), (1, pytest.approx(.4)), ()]
    assert drag(1.07, 0) == [(1,)]


@pytest.fixture
def dark_again():
    yield
    widgets.theme.use('dark')


def test_light_and_dark(dark_again):
    from widgets import Bar, FlatButton, Viewport, theme
    drawn = [FlatButton(text='Save', kind='primary'), Bar(), Viewport()]
    dark = [list(theme.PANEL), list(theme.TEXT)]
    title = Builder.load_string("Words:\n    text: 'a'\n    tone: 'TEXT'")
    theme.use('light')
    frames()
    assert theme.mode == 'light'
    assert [list(theme.PANEL), list(theme.TEXT)] != dark
    assert title.color == theme.TEXT
    assert Words(text='a').color == theme.MUTED
    for widget, color in zip(drawn, (
            theme.ACCENT, theme.PANEL, theme.VIEW)):
        canvas = widget.canvas if isinstance(
            widget, Viewport) else widget.canvas.before
        first = next(one for one in canvas.children
                     if isinstance(one, Color))
        assert first.rgba == color
    theme.use('dark')
    assert title.color == theme.TEXT == dark[1]


def test_what_is_hidden_takes_no_clicks():
    from widgets import Bar, FlatButton
    for disabled in False, True:
        bar = Bar(size=(200, 0), opacity=0, disabled=disabled)
        button = FlatButton(text='Next step')
        bar.add_widget(button)
        assert not bar.on_touch_down(Click(*button.center))
        alone = FlatButton(text='Next', opacity=0, disabled=disabled)
        assert not alone.on_touch_down(Click(*alone.center))


@pytest.fixture
def computer(monkeypatch):
    """A computer that we can switch"""
    now = ['dark']
    monkeypatch.setattr(widgets.system, 'wanted', lambda: now[0])
    monkeypatch.setattr(widgets.theme, 'LOOK_EVERY', .02)
    monkeypatch.setattr(widgets.theme, 'watcher', None)
    yield now
    widgets.theme.choose('dark')


def wait_for(mode):
    for _ in range(100):
        frames(1)
        if widgets.theme.mode == mode:
            return True
        time.sleep(.01)
    return False


def test_the_colors_follow_the_computer(computer):
    theme = widgets.theme
    computer[0] = 'light'
    theme.choose('system')
    assert theme.mode == 'light'
    computer[0] = 'dark'
    assert wait_for('dark')
    computer[0] = None              # No answer: nothing changes
    assert not wait_for('light')
    computer[0] = 'light'
    assert wait_for('light')
    theme.choose('dark')            # Now the person has chosen
    assert not wait_for('light')
    computer[0] = None
    theme.choose('system')
    assert theme.mode == 'dark'
    with pytest.raises(ValueError):
        theme.choose('pink')


def test_the_button_for_the_colors(computer):
    from widgets import ColorsButton
    button = ColorsButton()
    heard = listen(button)
    button.choose('light')
    frames()
    assert widgets.theme.mode == 'light' and button.icon == 'sun'
    button.choose('system')
    frames()
    assert widgets.theme.mode == 'dark' and button.icon == 'moon'
    assert heard == ['light', 'system']


def contrast(a, b):
    def bright(rgba):
        r, g, b = (n / 12.92 if n <= .04045 else ((n + .055) / 1.055) ** 2.4
                   for n in rgba[:3])
        return .2126 * r + .7152 * g + .0722 * b
    a, b = sorted((bright(a), bright(b)))
    return (b + .05) / (a + .05)


@pytest.mark.parametrize('mode', ['dark', 'light'])
def test_every_text_can_be_read(mode, dark_again):
    theme = widgets.theme
    theme.use(mode)
    for text, back in (
            ('TEXT', 'BACK'), ('TEXT', 'PANEL'), ('TEXT', 'WIDGET'),
            ('TEXT', 'HOVER'), ('TEXT', 'SELECTED'), ('MUTED', 'PANEL'),
            ('MUTED', 'BACK'), ('MUTED', 'WIDGET'), ('WARNING', 'PANEL')):
        assert contrast(getattr(theme, text), getattr(theme, back)) > 4, (
            text, back)
    for back in 'ACCENT', 'GOOD':
        assert contrast(theme.ON_ACCENT, getattr(theme, back)) > 3


def test_splash_ends_once():
    from widgets import Splash
    splash = Splash(title='A', seconds=.1)
    done = listen(splash, 'on_done')
    splash.tick(1)
    assert splash.time == .04 and not done      # A slow start skips nothing
    for _ in range(9):
        splash.tick(.02)
    splash.finish()
    assert len(done) == 1
    early = Splash(title='A')
    done = listen(early, 'on_done')
    early.on_touch_down(Click(1, 1))
    assert not done     # This click was for another window
    early.time = .5
    early.on_touch_down(Click(1, 1))
    early.on_touch_down(Click(1, 1))
    assert len(done) == 1


def test_splash_comes_to_the_front_only_at_the_start(monkeypatch):
    from widgets import Splash, splash
    calls = []
    monkeypatch.setattr(splash.mac, 'round_corners', lambda radius: True)
    monkeypatch.setattr(splash.mac, 'come_to_front', lambda: calls.append(1))
    monkeypatch.setattr(splash, 'Window', type('Small', (), {
        'borderless': True, 'bind': lambda **_: None,
        'unbind': lambda **_: None}))
    one = Splash(title='A')
    assert len(calls) == 1
    for _ in range(3):
        one.tick(.04)
    assert len(calls) == 4      # macOS can say no at first
    one.time = .3
    one.tick(.04)
    assert len(calls) == 4      # Now you may be in another program
    one.finish()


def test_splash_sounds(monkeypatch):
    from widgets import Splash, splash
    log = []

    class Sound:
        def __init__(self, name):
            self.name = name

        def play(self):
            log.append(f'play {self.name}')

        def stop(self):
            log.append(f'stop {self.name}')

    class Loader:
        @staticmethod
        def load(name):
            if name == 'broken':
                raise OSError
            return None if name == 'gone' else Sound(name)
    monkeypatch.setattr(splash, 'SoundLoader', Loader)

    class Loud(Splash):
        sounds = {.6: 'hit', .1: 'rise', .2: 'gone', .3: 'broken'}
    whole = Loud(seconds=1)
    while whole.clock:
        whole.tick(.02)
        if whole.time < .07:
            assert log == []
        elif .1 < whole.time < .57:
            assert log == ['play rise']
    assert log == ['play rise', 'play hit']     # hit may go on
    whole.skip()
    assert len(log) == 2
    log.clear()
    early = Loud(seconds=1)
    while early.time < .45:
        early.tick(.02)
    early.skip()
    assert log == ['play rise', 'stop rise'] and not early.clock


@pytest.fixture(params=['fighter_game', 'rigby2d_fighter'])
def app(request, tmp_path, monkeypatch):
    """Movent, as big as its window is at first"""
    from kivy.uix.boxlayout import BoxLayout

    import character
    import editor
    import settings
    from world import HERE
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout(size=(dp(1280), dp(800)))
    monkeypatch.setattr(editor.App, '_running_app', app)
    app.start()
    app.first = [*app.place.walk()]
    assert app.choose(shutil.copytree(
        HERE.parent / 'examples' / request.param,
        tmp_path.resolve() / request.param)) is None
    app.editor.size = app.place.size
    yield app
    app.editor.close()


def test_every_text_has_the_font(app):
    """Nothing is left in the usual font of Kivy"""
    app.editor.help()
    texts = [one for one in (*app.first, *app.place.walk(),
                             *app.editor.popup.walk())
             if isinstance(one, (Label, TextInput))]
    assert len(texts) > 9
    assert {one.font_name for one in texts} == {theme.FONT}
    app.editor.popup.dismiss(animation=False)


@pytest.mark.parametrize('areas', [False, True])
def test_no_text_is_cut_off(app, monkeypatch, areas):
    from widgets import base
    cut, texture = set(), base.text_texture

    def look(text, size, bold, width):
        if width is not None:
            cut.add(text)
        return texture(text, size, bold, width)
    monkeypatch.setattr(base, 'text_texture', look)
    window = app.editor
    window.has_partner, window.shows_areas = True, areas
    frames(8)
    cut.clear()         # Only the finished window counts
    for one in window.walk():
        if not one.opacity or not one.width:
            continue        # It is hidden
        if isinstance(one, Drawn):
            one.canvas.clear()
            with one.canvas:
                one.draw()
        elif isinstance(one, Label) and one.opacity and one.shorten and (
                one._label.is_shortened):
            cut.add(one.text)
    assert cut == set()


def test_a_long_option_gets_more_room():
    choice = Choice(options=['a', 'b'], value='a', width=dp(200))
    assert choice.edges() == pytest.approx([0, dp(100), dp(200)])
    choice.options = ['a', 'something long to read']
    choice.width = dp(180)
    first, second, end = choice.edges()
    assert first == 0 and end == pytest.approx(dp(180)) and second < dp(60)
    touch = UnitTestTouch(0, 0)
    touch.pos = touch.x, touch.y = second + 2, 5
    choice.on_touch_down(touch)
    assert choice.value == 'something long to read'
