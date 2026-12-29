"""Changing several poses at once"""
import copy
import shutil

import pytest
from kivy.core.window import Window
from kivy.tests.common import UnitTestTouch
from kivy.uix.boxlayout import BoxLayout

import character
import editor
import settings
from stage import HANDLES
from world import GAME, RIGBY

HANDLE = {handle[0].split(':')[0]: handle for handle in HANDLES}


def make(folder, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        folder, tmp_path.resolve() / 'game')) is None
    return app.editor


@pytest.fixture
def window(tmp_path, monkeypatch):
    window = make(GAME, tmp_path, monkeypatch)
    window.open('kick')
    yield window
    window.close()


def spots(window):
    return [window.body.places(pose) for pose in window.document.poses]


def drag(window, name, dx, dy, steps=1):
    """Drags a dot of the pose that you see"""
    _, bone, along, _ = handle = HANDLE[name]
    x, y = window.body.point(window.body.places(window.pose)[bone], along)
    assert window.begin_change()
    for i in range(steps):
        window.drag(handle, x + dx * (i + 1) / steps, y + dy * (i + 1) / steps)


def test_the_hips_of_all_poses(window):
    before = spots(window)
    window.go(window.document.poses[3]['time'])
    window.choose_all()
    assert window.has_all and window.chosen == list(range(len(before)))
    drag(window, 'Hips', 4, -10, steps=7)
    for old, new in zip(before, spots(window)):
        assert new['hip'][:2] == pytest.approx(
            (old['hip'][0] + 4, old['hip'][1] - 10), abs=.01)
        # The feet stay on their place, if the leg is long enough
        assert new['foot_front'][:2] == pytest.approx(
            old['foot_front'][:2], abs=1.5)
    window.undo()       # One step for all of them
    assert spots(window) == before


def test_only_the_chosen_ones(window):
    before = copy.deepcopy(window.document.poses)
    window.go(before[2]['time'])
    window.choose_pose(4, True)
    assert window.chosen == [2, 3, 4] and not window.has_all
    window.choose_pose(3, False)
    window.choose_pose(6, False)
    assert window.chosen == [2, 4, 6]
    drag(window, 'Head', 15, 0)
    changed = [i for i, pose in enumerate(window.document.poses)
               if pose != before[i]]
    assert changed == [2, 4, 6]
    turned = [window.document.poses[i]['angles']['head']
              - before[i]['angles']['head'] for i in changed]
    assert turned == pytest.approx([turned[0]] * 3) and turned[0]


def test_a_hand_goes_the_same_way(window):
    window.open('stand')
    before = spots(window)
    window.choose_all()
    drag(window, 'Front hand', -8, 6)
    for old, new in zip(before, spots(window)):
        assert new['hand_front'][:2] == pytest.approx(
            (old['hand_front'][0] - 8, old['hand_front'][1] + 6), abs=.6)


def test_there_and_back_changes_nothing(window):
    """Also if an arm was stretched out on the way"""
    before = spots(window)
    window.go(window.document.poses[3]['time'])
    window.choose_all()
    name, bone, along, _ = handle = HANDLE['Front hand']
    x, y = window.body.places(window.pose)[bone][:2]
    window.begin_change()
    for far in 20, 90, 300, 90, 20, 0:
        window.drag(handle, x + far, y)
    for i, (old, new) in enumerate(zip(before, spots(window))):
        assert new[bone][:2] == pytest.approx(old[bone][:2], abs=1), i


@pytest.mark.parametrize('what', ['shoulders', 'hips', 'travel'])
def test_the_bars(window, what):
    def values():
        return [pose['travel'] if what == 'travel'
                else window.body.twist(pose, what)
                for pose in window.document.poses]
    before = values()
    window.go(window.document.poses[1]['time'])
    window.choose_all()
    window.begin_change()
    window.turn(what, before[1] + 5)
    window.turn(what, before[1] + 12)
    assert values() == pytest.approx([value + 12 for value in before])


def test_swap_delete_and_the_way(window):
    count = len(window.document.poses)
    window.go(window.document.poses[2]['time'])
    window.choose_pose(3, True)
    window.set_way('Explode')
    assert [i for i in range(count) if window.document.way(i)] == [2, 3]
    window.swap_pose()
    window.swap_pose()
    window.delete_pose()
    assert len(window.document.poses) == count - 2 and window.chosen == []
    window.undo()
    window.choose_all()
    window.delete_pose()
    assert window.message_is_bad and len(window.document.poses) == count
    window.set_way('Slow end')      # Not the last one
    assert window.document.way(count - 1) is None


def test_when_only_one_is_chosen_again(window):
    times = [pose['time'] for pose in window.document.poses]
    window.go(times[1])
    window.choose_pose(3, True)
    window.go(times[2])                 # One of them
    window.go((times[2] + times[3]) / 2)
    assert window.chosen == [1, 2, 3]
    window.key(None, 27, 0, '', [])
    assert window.chosen == []
    window.go(times[1])
    window.choose_pose(3, True)
    window.go(times[5])
    assert window.chosen == []
    window.key(None, 97, 0, 'a', ['meta'])
    assert window.has_all
    window.open('stand')
    assert window.chosen == []


def test_a_new_pose_belongs_to_them(window):
    times = [pose['time'] for pose in window.document.poses]
    window.go(times[2])
    window.choose_pose(4, True)
    window.go((times[2] + times[3]) / 2)
    before = spots(window)
    drag(window, 'Hips', 0, -5)
    assert window.chosen == [2, 3, 4, 5]
    after = spots(window)
    old = {0: 0, 1: 1, 2: 2, 4: 3, 5: 4, 6: 5}
    for new, i in old.items():
        assert after[new]['hip'][1] - before[i]['hip'][1] == pytest.approx(
            -5 if new in (2, 4, 5) else 0, abs=.01)


def test_move_several_in_time(window):
    document = window.document
    times = [pose['time'] for pose in document.poses]
    window.go(times[2])
    window.choose_pose(4, True)
    window.move_key(3, times[3] + .02)
    now = [pose['time'] for pose in document.poses]
    assert now == pytest.approx(times[:2] + [
        time + .02 for time in times[2:5]] + times[5:])
    window.move_key(3, 9)       # Not past the next one
    now = [pose['time'] for pose in document.poses]
    assert now == sorted(now) and now[4] == pytest.approx(times[5] - .01)
    window.move_key(3, 0)
    now = [pose['time'] for pose in document.poses]
    assert now == sorted(now) and now[2] == pytest.approx(times[1] + .01)
    assert now[3] - now[2] == pytest.approx(times[3] - times[2])


def test_click_with_shift(window, monkeypatch):
    line = window.ids.timeline
    line.pos, line.size = (0, 0), (1000, 86)
    times = [pose['time'] for pose in window.document.poses]
    window.go(times[1])

    def click(i, *held):
        monkeypatch.setattr(type(Window), 'modifiers', list(held))
        touch = UnitTestTouch(0, 0)
        touch.x = touch.ox = line.x_of(times[i])
        touch.y = touch.oy = line.row(0)
        touch.pos = touch.x, touch.y
        assert line.on_touch_down(touch)
        for w in touch.grab_list[:]:
            touch.grab_current = w()
            line.on_touch_up(touch)
    click(3, 'shift')
    assert window.chosen == [1, 2, 3] and line.chosen == [1, 2, 3]
    line.draw()
    click(5, 'meta')
    assert window.chosen == [1, 2, 3, 5]
    click(2)
    assert window.chosen == [1, 2, 3, 5] and window.time == times[2]
    click(4)
    assert window.chosen == [] and window.time == times[4]


def test_not_for_rigby(tmp_path, monkeypatch):
    window = make(RIGBY, tmp_path, monkeypatch)
    window.key(None, 97, 0, 'a', ['meta'])
    assert window.chosen == []
    window.close()
