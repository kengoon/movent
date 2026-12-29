"""The one who is hit: Movent has to say the same as the game"""
import json
import shutil

import pytest
from kivy.tests.common import UnitTestTouch
from kivy.uix.boxlayout import BoxLayout

import character
import editing
import editor
import settings
from partner import Partner, between
from world import FRAME, GAME, RIGBY, World

HITTING = [file.stem for file in sorted((GAME / 'moves').glob('*.json'))
           if 'hit' in json.loads(file.read_text())]


@pytest.fixture(scope='module')
def world():
    return World()


@pytest.fixture
def folder(tmp_path):
    return shutil.copytree(GAME / 'moves', tmp_path / 'moves')


def document(folder, name):
    body = editing.Body(json.loads((GAME / 'assets/fighter.json').read_text()))
    document = editing.Document(body, folder)
    document.open(name)
    return document


def in_the_game(world, move, hit, far, does):
    """When and where it hits, or None"""
    one, two = world.add(), world.add()
    system = world.system
    one.position.pos = 500, 0
    two.position.pos = 500 + far, 0
    two.skeleton.facing = -1
    world.play(one, move, blend=0)
    world.play(two, does, blend=0)
    areas = [area['name'] for area in json.loads(
        (GAME / 'assets/fighter.json').read_text())['areas']
        if area['name'] != 'sword']
    found, time = None, 0
    while time < hit['to'] - 1e-6 and not found:
        system.update(FRAME)
        time += FRAME
        if hit['from'] <= time <= hit['to'] + 1e-6:
            touch = system.touch(one.entity_id, [hit['with']],
                                 two.entity_id, areas)
            if touch:
                found = time, *touch[1:]
    for entity in one, two:
        world.game.remove_entity(entity.entity_id)
    return found


@pytest.mark.parametrize('move', HITTING)
def test_it_is_as_in_the_game(world, folder, move):
    one = document(folder, move)
    partner = Partner(one)
    partner.where = 'Everywhere'
    hits = misses = 0
    for does in 'stand', 'walk', 'block':
        for far in range(40, 330, 13):
            partner.far, partner.does = far, does
            game = in_the_game(world, move, one.hit, far, does)
            result = partner.check()
            if abs(result.gap) < .3:
                continue        # So close that rounding decides
            if game is None:
                assert result.time is None, (does, far)
                misses += 1
                continue
            time, area, x, y = game
            assert result.time == pytest.approx(time, abs=.002), (does, far)
            assert result.area == area, (does, far)
            assert (result.x + 500, result.y) == pytest.approx(
                (x, y), abs=1), (does, far)
            hits += 1
    assert hits > 5 and misses > 5


def test_lines():
    assert between((0, 0, 10, 0), (0, 5, 10, 5)) == 5
    assert between((0, 0, 10, 10), (0, 10, 10, 0)) == 0
    assert between((0, 0, 0, 0), (3, 4, 3, 4)) == 5
    assert between((0, 0, 10, 0), (13, 4, 20, 4)) == 5


def test_words(folder):
    one = document(folder, 'kick')
    partner = Partner(one)
    assert partner.does == 'stand' and partner.hurt.startswith('hit')
    partner.far = 150
    partner.check()
    assert partner.text().startswith('Hits the ')
    partner.far = 400
    partner.check()
    assert partner.text().startswith('Misses the ')
    one.set_hit(None, 1)
    assert partner.check() is None
    assert partner.text() == 'Choose with what it hits'


def test_where_it_counts(folder):
    partner = Partner(document(folder, 'kick'))
    assert partner.where == 'Head and body'
    assert [area['name'] for area in partner.areas()] == [
        'head', 'chest', 'belly']
    assert 'Sword' not in partner.places()
    partner.where = 'Front hand'
    assert [area['name'] for area in partner.areas()] == ['hand_front']
    partner.where = 'Tail'
    partner.look()
    assert partner.where == 'Head and body'


def test_a_change_counts_at_once(folder):
    one = document(folder, 'kick')
    partner = Partner(one)
    partner.far = 150
    before = partner.check()
    for pose in one.poses:
        pose['x'] -= 150
    assert before.time is not None and partner.check().time is None
    # His own move was saved again
    data = json.loads((folder / 'stand.json').read_text())
    for pose in data['poses']:
        pose['x'] += 150
    key = partner.key
    (folder / 'stand.json').write_text(json.dumps(data))
    partner.check()
    assert partner.key != key


def test_moves_that_are_gone(folder):
    one = document(folder, 'kick')
    partner = Partner(one)
    (folder / f'{partner.hurt}.json').unlink()
    (folder / 'stand.json').write_text('{"poses": [')
    partner.start()     # It can't be read, so he stands still
    (folder / 'stand.json').unlink()
    partner.start()
    assert partner.does in one.names() and partner.hurt in one.names()
    partner.at(.2)


def test_he_plays_the_hit(folder):
    one = document(folder, 'kick')
    partner = Partner(one)
    partner.far = 150
    partner.start()
    at = partner.result.time
    names, time = [], 0
    while time < one.length:
        time += FRAME
        partner.tick(time, FRAME)
        names.append(partner.player.move.name)
    assert names.index(partner.hurt) == pytest.approx(at / FRAME, abs=2)
    partner.tick(0, FRAME)      # From the start again
    assert partner.player.move.name == 'stand' and partner.hit_at is None


@pytest.fixture(params=[GAME, RIGBY])
def app(request, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        request.param, tmp_path.resolve() / 'game')) is None
    yield app
    app.editor.close()


def test_in_the_window(app):
    one = app.editor
    stage = one.ids.stage
    stage.size = 1000, 700
    one.has_partner = True
    stage.draw()
    area = one.document.areas[-1]['name']
    one.document.set_hit(area, 1, one.document.length / 2)
    one.show()
    assert one.partner_text.startswith(('Hits', 'Misses'))
    one.shows_areas = True
    stage.draw()
    before = one.document.changed
    one.set_far(9999)
    assert one.partner.far == round(400 * one.size_of_body)
    assert one.document.changed == before     # The move is the same
    # He is in the window, also when he is far away
    stage.fit()
    assert stage.beside(one.partner.far, 0)[0] < stage.right
    one.set_far(60 * one.size_of_body)
    one.play()
    for _ in range(90):
        one.tick(FRAME)
        stage.draw()
    one.stop()
    one.set_partner(does=one.document.names()[-1])
    assert one.ids.does.value == one.document.names()[-1]
    one.has_partner = False
    assert one.partner_text == '' and stage.way == 0


def test_drag_the_other_one(app):
    one, stage = app.editor, app.editor.ids.stage
    stage.size = 1000, 700
    one.has_partner = True
    size = one.size_of_body
    one.set_far(300 * size)
    stage.fit()
    x, y = stage.beside(300 * size, 30 * size)
    touch = UnitTestTouch(x, y)
    touch.x = touch.ox = x
    touch.y = touch.oy = y
    touch.pos = x, y
    # What the window does: first down, and then to who has grabbed it
    assert stage.on_touch_down(touch) and stage.dragged == 'partner'
    touch.grab_current = stage.__self__
    touch.x = x - 100 * size * stage.zoom
    stage.on_touch_move(touch)
    assert one.partner.far == pytest.approx(200 * size, abs=2)
    stage.on_touch_up(touch)
    assert stage.dragged is None


def test_a_walk_brings_him_closer(app):
    one = app.editor
    if not one.can_edit:
        return
    one.open('walk')
    one.document.set_hit('hand_front', 1, .3)
    one.has_partner = True
    one.go(one.document.length)
    way = one.document.poses[0]['travel'] * one.document.length
    assert one.ids.stage.way == pytest.approx(way, rel=.1)
