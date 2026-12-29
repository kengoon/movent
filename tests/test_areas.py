"""The touch areas of the fighter of a game"""
import copy
import json
import shutil

import pytest
from kivy.base import EventLoop
from kivy.tests.common import UnitTestTouch
from kivy.uix.boxlayout import BoxLayout

import character
import drafts
import editing
import editor
import settings
from partner import Partner
from world import FRAME, GAME, World


def choose(folder, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(folder) is None
    return app.editor


@pytest.fixture
def folder(tmp_path):
    return shutil.copytree(GAME, tmp_path.resolve() / 'game')


@pytest.fixture
def window(folder, tmp_path, monkeypatch):
    window = choose(folder, tmp_path, monkeypatch)
    window.open('kick')
    window.ids.stage.size = 1000, 700
    window.ids.stage.fit()
    yield window
    window.close()


def bones(folder):
    return json.loads((folder / 'assets/fighter.json').read_text('utf-8'))


def moves(folder):
    return {file.name: file.read_bytes()
            for file in (folder / 'moves').glob('*.json')}


def spot(window, along):
    """Where a point of the chosen area is in the window"""
    area = window.document.area(window.area)
    return window.ids.stage.to_screen(*editing.Body.point(
        window.body.places(window.pose)[area['bone']], along,
        area.get('y', 0)))


def drag(window, start, x, y):
    stage = window.ids.stage.__self__
    touch = UnitTestTouch(0, 0)
    touch.x, touch.y = touch.ox, touch.oy = touch.pos = start
    stage.on_touch_down(touch)
    assert touch.grab_list, 'Nothing is there'
    touch.grab_current = stage
    touch.x, touch.y = touch.pos = start[0] + x, start[1] + y
    stage.on_touch_move(touch)
    stage.on_touch_up(touch)


def answer(window, text):
    popup = window.popup
    popup.answer(text)
    for _ in range(30):
        EventLoop.idle()


def test_the_dots_or_the_areas(window):
    stage = window.ids.stage
    head = next(pos for handle, pos in stage.dots() if handle[0] == 'Head')
    pose = copy.deepcopy(window.pose)
    areas = copy.deepcopy(window.document.areas)
    drag(window, head, 0, -30)
    assert window.pose != pose and window.document.areas == areas
    window.undo()

    window.shows_areas = True
    assert not window.has_dots
    before = copy.deepcopy(window.document.data)
    window.select_area('Head')
    drag(window, spot(window, 23), 12, 0)
    assert window.document.data == before       # The move is the same
    assert window.document.areas != areas
    assert window.document.areas_changed and not window.document.move_changed
    window.undo()
    assert window.document.areas == areas and not window.document.changed
    window.redo()
    assert window.document.areas != areas
    window.shows_areas = False
    assert window.has_dots


def test_only_the_areas_are_saved(window, folder):
    before, files = bones(folder), moves(folder)
    original = (folder / 'assets/fighter.json').read_bytes()
    window.shows_areas = True
    window.select_area('Head')
    end = window.document.area('head')['end']
    drag(window, spot(window, end), *(
        b - a for a, b in zip(spot(window, end), spot(window, end + 20))))
    window.begin_area()
    window.turn('radius', 21)
    assert window.save() and not window.document.changed
    assert 'touch areas are saved' in window.message
    after = bones(folder)
    head = next(area for area in after['areas'] if area['name'] == 'head')
    assert head['end'] == pytest.approx(end + 20, abs=.1)
    assert head['radius'] == 21
    assert moves(folder) == files
    # Everything else is the same, and the original is kept
    before['areas'] = after['areas']
    assert after == before
    kept = folder / 'assets/backup/fighter.json'
    assert kept.read_bytes() == original
    window.turn('radius', 25)
    window.save()
    assert kept.read_bytes() == original
    # The game can load it, and Movent finds the same character
    assert character.find(folder)[1].name == 'fighter.json'
    assert editing.Body(folder / 'assets/fighter.json').skeleton


def test_the_move_too(window, folder):
    file = folder / 'assets/fighter.json'
    before = file.read_bytes()
    window.begin_change()
    window.turn('shoulders', -5)
    assert window.changed_things() == 'kick'
    window.save()
    assert file.read_bytes() == before and 'kick is saved' in window.message
    window.turn('shoulders', -9)
    window.document.area('head')['radius'] = 30
    assert window.changed_things() == 'kick and the touch areas'
    window.save()
    assert file.read_bytes() != before
    assert 'kick and the touch areas are saved' in window.message


def test_what_changed_in_the_file_stays(window, folder):
    file = folder / 'assets/fighter.json'
    data = bones(folder)
    data['bones'][0]['x'] = 3
    file.write_text(json.dumps(data))
    window.document.area('head')['radius'] = 30
    window.save()
    assert bones(folder)['bones'][0]['x'] == 3
    file.write_text('{')
    window.document.area('head')['radius'] = 31
    assert not window.save() and window.document.changed
    assert file.read_text() == '{'


def test_another_move(window, folder):
    """The areas are the same there. What you don't want is gone."""
    areas = copy.deepcopy(window.document.areas)
    window.document.area('head')['radius'] = 30
    window.show()
    window.choose('walk')
    answer(window, "Don't save")
    assert window.document.name == 'walk' and window.document.areas == areas
    assert not window.document.changed
    window.document.area('head')['radius'] = 30
    window.show()
    window.choose('kick')
    answer(window, 'Go back')
    assert window.document.name == 'walk' and window.document.areas_changed
    window.choose('kick')
    answer(window, 'Save')
    assert window.document.name == 'kick'
    assert window.document.area('head')['radius'] == 30
    assert not window.document.changed


def test_delete_a_move_keeps_the_areas(window, folder):
    window.document.area('head')['radius'] = 30
    window.show()
    window.ask_delete()
    answer(window, 'Delete')
    assert window.document.name != 'kick'
    assert window.document.area('head')['radius'] == 30
    assert window.document.areas_changed and window.document.changed


def test_new_and_deleted_areas(window, folder):
    window.shows_areas = True
    document = window.document
    window.ask_area()
    window.popup.children      # It asks for a name
    window.popup.dismiss()
    assert window.change(document.add_area, 'knee', 'shin_back')
    # A move can hit with it
    names = window.limb_names()
    assert names['Knee'] == 'knee' and names['Head'] == 'head'
    assert list(names)[:2] == ['Nothing', 'Front hand']
    document.set_hit('knee', 1, .3)
    window.show()
    assert window.ids.limb.value == 'Knee'
    window.save()
    # Also another move knows that it is needed
    window.open('walk')
    window.select_area('Knee')
    window.key(None, 127, 0, '', [])
    assert window.document.area('knee') and 'kick hits' in window.message
    window.select_area('Belly')
    poses = len(window.document.poses)
    window.key(None, 127, 0, '', [])
    assert window.document.area('belly') is None
    assert 'name belly' in window.message
    assert len(window.document.poses) == poses
    window.undo()
    assert window.document.area('belly')


def test_the_first_ones(folder, tmp_path, monkeypatch):
    data = bones(folder)
    del data['areas']
    (folder / 'assets/fighter.json').write_text(json.dumps(data))
    window = choose(folder, tmp_path, monkeypatch)
    assert not window.document.changed and window.document.areas == []
    window.shows_areas = True
    assert window.area == ''
    window.first_areas()
    assert window.area == 'head' and len(window.document.areas) == 14
    window.save()
    assert len(bones(folder)['areas']) == 14
    window.close()


def test_the_sword_is_shown(window):
    window.shows_areas = True
    window.has_sword = False
    window.select_area('Sword')
    assert window.has_sword


def test_work_that_was_not_saved(window, folder, tmp_path, monkeypatch):
    window.document.area('head')['radius'] = 33
    window.show()
    window.keep_draft()
    work = drafts.find(window.opened.file)[0]
    assert work[0] == 'kick'
    other = choose(folder, tmp_path, monkeypatch)
    assert other.document.area('head')['radius'] != 33
    other.document.restore(*work[:2])
    assert other.document.area('head')['radius'] == 33
    assert other.document.areas_changed and not other.document.move_changed
    # Older ones have only the move
    other.document.restore('kick', json.dumps(other.document.data))
    assert not other.document.areas_changed
    other.close()


def test_the_lists_have_their_place(window):
    """The list of moves takes the room, if the areas are not shown"""
    window.parent.size = 1280, 800
    bar, ids = window.ids.moves.parent, window.ids
    heights = []
    for shows in False, True, False, True:
        window.shows_areas = shows
        for _ in range(5):
            EventLoop.idle()
        assert sum(child.height for child in bar.children) == (
            pytest.approx(bar.height, abs=1))
        assert max(child.top for child in bar.children) <= bar.top + 1
        assert (ids.areas.height > 100) == shows
        heights.append(ids.moves.height)
    assert heights[0] == heights[2] > heights[1] == heights[3]


def test_the_game_uses_them(window, folder):
    """The head is a big ball now, far to the side of the bone. The game says
    the same as Movent, and it isn't what it was before."""
    document = window.document
    partner = Partner(document)
    partner.where, partner.far = 'Head', 215
    before = partner.check()
    document.area('head').update(start=20, end=22, y=-22, radius=26)
    window.save()
    result = partner.check()
    assert before.time is None and result.time is not None

    world = World(folder / 'assets/fighter.json')
    one, two = world.add(), world.add()
    one.position.pos, two.position.pos = (500, 0), (715, 0)
    two.skeleton.facing = -1
    world.play(one, 'kick', blend=0)
    world.play(two, 'stand', blend=0)
    time, hit, touch = 0, document.hit, None
    while time < hit['to'] and not touch:
        world.system.update(FRAME)
        time += FRAME
        if time >= hit['from']:
            touch = world.system.touch(one.entity_id, [hit['with']],
                                       two.entity_id, ['head'])
    assert touch and time == pytest.approx(result.time, abs=.002)
    assert touch[2:] == pytest.approx((result.x + 500, result.y), abs=1)
