"""Going closer to the fighter"""
import shutil

import pytest
from kivy.tests.common import UnitTestTouch
from kivy.uix.boxlayout import BoxLayout

import character
import editor
import settings
from stage import CLOSEST
from world import GAME, RIGBY


@pytest.fixture(params=[GAME, RIGBY])
def window(request, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        request.param, tmp_path.resolve() / 'game')) is None
    stage = app.editor.ids.stage
    stage.pos, stage.size = (200, 100), (1000, 700)
    stage.fit()
    yield app.editor
    app.editor.close()


def touch_at(x, y, button='left'):
    touch = UnitTestTouch(x, y)
    touch.x = touch.ox = x
    touch.y = touch.oy = y
    touch.pos = x, y
    touch.button = button
    touch.profile = ['pos', 'button']
    return touch


def drag(stage, x, y, dx, dy, button='left'):
    touch = touch_at(x, y, button)
    stage.on_touch_down(touch)
    kind = stage.dragged
    if not touch.grab_list:
        return kind
    touch.grab_current = stage.__self__
    touch.dx, touch.dy = dx, dy
    touch.x, touch.y = x + dx, y + dy
    stage.on_touch_move(touch)
    stage.on_touch_up(touch)
    return kind


def sees_only_the_picture(stage):
    """The edges of the whole picture are never inside"""
    near, shift = stage.closer, stage.shift
    a, b = stage.zero
    x, y = a - shift[0], b - shift[1]
    assert a - (x - stage.x) * near <= stage.x + .01
    assert a + (stage.right - x) * near >= stage.right - .01
    assert b - (y - stage.y) * near <= stage.y + .01
    assert b + (stage.top - y) * near >= stage.top - .01


def test_the_place_under_the_mouse_stays(window):
    stage = window.ids.stage
    for x, y in (700, 400), (640, 520), (800, 300):
        stage.show_all()
        before = stage.to_body(x, y)
        for _ in range(12):
            stage.on_touch_down(touch_at(x, y, 'scrolldown'))
        assert stage.closer == pytest.approx(1.06 ** 12)
        assert stage.to_body(x, y) == pytest.approx(before, abs=.01)
        sees_only_the_picture(stage)
        stage.draw()


def test_out_again_shows_everything(window):
    stage = window.ids.stage
    before = stage.zoom, list(stage.origin)
    stage.go_closer(3, 1150, 750)
    stage.go_closer(1 / 2, 250, 120)
    sees_only_the_picture(stage)
    stage.go_closer(1 / 9, 300, 300)
    assert stage.closer == 1
    assert stage.zoom == pytest.approx(before[0])
    assert stage.origin == pytest.approx(before[1])
    stage.go_closer(99)
    assert stage.closer == CLOSEST
    stage.show_all()
    assert stage.zoom == pytest.approx(before[0])
    assert stage.origin == pytest.approx(before[1])


def test_drag_an_empty_place(window):
    stage = window.ids.stage
    assert drag(stage, 230, 770, 50, -20) is None       # You see everything
    stage.go_closer(3, 700, 450)
    before = stage.zero
    data = window.document._copy()
    assert drag(stage, 230, 770, 50, -20, 'middle') == 'view'
    assert stage.zero == pytest.approx((before[0] + 50, before[1] - 20))
    drag(stage, 230, 770, 99999, -99999, 'middle')
    sees_only_the_picture(stage)
    assert window.document._copy() == data      # The move is the same


def test_drag_a_dot_when_it_is_big(window):
    if not window.can_edit:
        return
    stage = window.ids.stage
    dots = dict((handle[0], pos) for handle, pos in stage.dots())
    stage.go_closer(4, *dots['Front hand'])
    x, y = dict((h[0], pos) for h, pos in stage.dots())['Front hand']
    assert (x, y) == pytest.approx(dots['Front hand'], abs=.5)
    zoom = stage.zoom, stage.zero
    kind = drag(stage, x, y, -20, 12)
    assert kind[0] == 'Front hand'
    assert dict((h[0], pos) for h, pos in stage.dots())['Front hand'] == (
        pytest.approx((x - 20, y + 12), abs=1))
    assert (stage.zoom, stage.zero) == zoom     # The view didn't jump


def test_the_keys(window, monkeypatch):
    stage = window.ids.stage

    def press(key, text='', modifiers=()):
        window.key(None, key, 0, text, list(modifiers))
    press(61, '+', ['shift'])
    press(270, '+')
    assert stage.closer == pytest.approx(1.25 ** 2)
    press(45, '-')
    assert stage.closer == pytest.approx(1.25)
    press(61, '', ['meta'])
    press(48, '0')
    assert stage.closer == 1


def test_it_stays_when_you_do_something_else(window):
    stage = window.ids.stage
    stage.go_closer(2.5, 700, 400)
    window.has_partner = True
    window.play()
    for _ in range(5):
        window.tick(1 / 60)
        stage.draw()
    window.stop()
    window.open(window.document.names()[-1])
    assert stage.closer == 2.5
    stage.size = 600, 500
    sees_only_the_picture(stage)
