"""Pictures that change during a move: an open hand instead of a fist"""
import json
import os
import shutil

import pytest
from PIL import Image
from kivy.uix.boxlayout import BoxLayout

import character
import editor
import film
import pictures
import send
import settings
from kivent_skeleton.skeleton import Skeleton
from world import GAME, RIGBY, World

draws = pytest.mark.skipif(os.environ.get('KIVY_GL_BACKEND') == 'mock',
                           reason='it only pretends to draw')
OPEN = {'hand_front': False, 'open_hand_front': True}


def start(path, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        path, tmp_path.resolve() / 'game')) is None
    app.editor.ids.stage.size = 1000, 700
    return app.editor


@pytest.fixture
def window(tmp_path, monkeypatch):
    window = start(GAME, tmp_path, monkeypatch)
    window.open('jab')
    yield window
    window.close()


@pytest.fixture
def foot(tmp_path):
    """A new picture, with empty space around it"""
    image = Image.new('RGBA', (400, 300))
    image.paste((200, 30, 30, 255), (100, 100, 250, 160))
    image.save(tmp_path / 'boot.png')
    return tmp_path / 'boot.png'


# In the game

def seen(world, entity):
    """The images whose corners are not all in one point"""
    system, found = world.system, set()
    skeleton = entity.skeleton.skeleton
    model = entity.renderer.model
    for i, name in enumerate(skeleton.part_names):
        corners = {tuple(model.vertices[4 * i + k].pos) for k in range(4)}
        if len(corners) > 1:
            found.add(name)
    return found


def test_the_game_shows_them():
    world = World()
    her = world.add()
    usual = seen(world, her)
    assert 'hand_front' in usual and 'open_hand_front' not in usual
    world.play(her, 'block', then='stand')
    looks = []
    for _ in range(50):
        world.game.update(1 / 60)
        now = seen(world, her)
        looks.append('open_hand_front' in now)
        assert looks[-1] != ('hand_front' in now)
        assert now - {'open_hand_front', 'open_hand_back', 'hand_front',
                      'hand_back'} == usual - {'hand_front', 'hand_back'}
    # Closed, open, and closed again
    assert not looks[0] and looks[15] and not looks[-1]
    assert sum(a != b for a, b in zip(looks, looks[1:])) == 2


def test_what_the_game_shows_itself_stays():
    world = World()
    her = world.add()
    world.system.show(her.entity_id, 'hat')
    world.play(her, 'block')
    for _ in range(12):
        world.game.update(1 / 60)
    assert {'hat', 'open_hand_front'} <= seen(world, her)
    world.play(her, 'jab')
    assert 'hat' in seen(world, her)
    world.game.update(1 / 60)
    assert 'open_hand_front' not in seen(world, her)


def test_a_name_that_does_not_exist():
    world = World()
    with pytest.raises(ValueError, match="no part 'tail'"):
        world.system.skeletons['fighter'].add_move('wag', {
            'poses': [{'time': 0, 'show': {'tail': True}}]})


def test_loops_and_backwards():
    world = World()
    skeleton = world.system.skeletons['fighter']
    skeleton.add_move('wave', {'loop': True, 'length': 1, 'poses': [
        {'time': 0}, {'time': .5, 'show': OPEN}]})
    move = skeleton.moves['wave']
    assert [move.show_at(t) for t in (0, .4, .5, .9, 1.1, 1.6, -.2)] == [
        {}, {}, OPEN, OPEN, {}, OPEN, OPEN]


# In the window

def test_choose_one(window):
    document = window.document
    assert set(window.rows) >= {'hand_front', 'hand_back', 'sword', 'hat'}
    window.go(document.poses[2]['time'])
    window.rows['hand_front'].choose('Open')
    assert document.poses[2]['show'] == OPEN
    assert window.shown() == OPEN and window.look == 'open_hand_front'
    window.go((document.poses[2]['time'] + document.poses[3]['time']) / 2)
    assert window.shown() == OPEN
    window.go(document.poses[3]['time'])
    assert window.shown() == {} and window.look == ''
    assert window.rows['hand_front'].value == 'Usual'
    window.undo()
    assert 'show' not in document.poses[2]


def test_save_and_the_game_is_the_same(window):
    window.go(0)
    window.choose_all()
    window.rows['hand_front'].choose('Open')
    window.rows['hat'].choose('Is there')
    window.document.set_way(1, 'explode')
    assert window.save()
    data = json.loads((window.document.folder / 'jab.json').read_text())
    assert len(data['poses']) > 5       # Those in between too
    assert all(pose['show'] == OPEN | {'hat': True} for pose in data['poses'])
    window.open('jab')
    assert not window.document.changed
    assert window.rows['hat'].value == 'Is there'


def test_poses_keep_their_pictures(window):
    document = window.document
    document.set_picture(1, 'hand_front', 'open')
    time = (document.poses[1]['time'] + document.poses[2]['time']) / 2
    new = document.add_pose(time)
    assert document.poses[new]['show'] == OPEN
    document.fewer()
    assert [t for t in (0, .1, .3) if document.show_at(t)] == [.1]
    document.swap()
    assert document.show_at(.1) == {'hand_back': False, 'open_hand_back': True}


def test_copy_a_pose(window):
    window.document.set_picture(1, 'hand_front', 'open')
    window.go(window.document.poses[1]['time'])
    window.copy_pose()
    window.go(window.document.poses[3]['time'])
    window.paste_pose()
    assert window.document.poses[3]['show'] == OPEN


def test_a_name_that_is_gone(window):
    """The move opens, and only this name is left out"""
    file = window.document.folder / 'jab.json'
    data = json.loads(file.read_text())
    data['poses'][0]['show'] = {'tail': True, 'hat': True}
    file.write_text(json.dumps(data))
    window.open('jab')
    assert window.document.poses[0]['show'] == {'hat': True}


def test_a_new_picture(window, foot, tmp_path):
    window.go(.16)
    window.add_picture('foot', 'boot', str(foot))
    game = tmp_path.resolve() / 'game'
    assert window.document.show_at(.16) == {
        'foot_front': False, 'boot_foot_front': True}
    parts = {part.get('name', part['bone']): part for part in json.loads(
        (game / 'assets/fighter.json').read_text())['parts']}
    new, usual = parts['boot_foot_front'], parts['foot_front']
    assert new['hidden'] and new['instead'] == 'foot_front'
    # Its empty space is gone, and it begins where the usual one begins
    assert (new['width'], new['height']) == (50, 20)
    assert new['x'] - 25 == usual['x'] - usual['width'] / 2
    # All others are where they were
    character.check_atlas(game / 'assets/fighter.json',
                          game / 'assets/fighter.atlas')
    before, now = (json.loads((folder / 'assets/fighter.atlas').read_text())[
        'fighter.png'] for folder in (GAME, game))
    boxes = [now.pop('foot_boot')]
    assert now == before
    x, y, w, h = boxes[0]
    for a, b, c, d in before.values():
        assert x + w <= a or a + c <= x or y + h <= b or b + d <= y
    old, page = (Image.open(folder / 'assets/fighter.png').convert('RGBA')
                 for folder in (GAME, game))
    assert page.crop((x, page.height - y - h, x + w, page.height - y)
                     ).getpixel((5, 5)) == (200, 30, 30, 255)
    a, b, c, d = before['head']
    assert (old.crop((a, old.height - b - d, a + c, old.height - b)).tobytes()
            == page.crop((a, page.height - b - d, a + c, page.height - b)
                         ).tobytes())
    assert (game / 'assets/backup/fighter.png').exists()
    # The pose isn't saved yet, but the picture is
    assert window.document.changed
    assert window.save()
    Skeleton('her', json.loads(window.opened.file.read_text())).load_move(
        game / 'moves/jab.json')


def test_how_big_it_is(window):
    window.document.set_picture(0, 'hand_front', 'open')
    window.go(0)
    before = window.document.looks['open_hand_front']
    window.begin_look()
    window.turn_look(wide=60)
    x, y, w, h = window.document.looks['open_hand_front']
    assert w == 60 and h == pytest.approx(before[3] * 60 / before[2], abs=.01)
    assert x - w / 2 == before[0] - before[2] / 2       # The wrist stays
    assert window.document.looks['open_hand_back'] == [x, y, w, h]
    window.undo()
    assert window.document.looks['open_hand_front'] == before
    window.redo()
    assert window.save() and not window.document.changed
    data = json.loads(window.opened.file.read_text())
    assert [part['width'] for part in data['parts']
            if part['image'] == 'hand_open'] == [60, 60]


def test_work_that_was_not_saved(window):
    window.document.set_picture(0, 'hand_front', 'open')
    window.document.set_look('open_hand_front', wide=70)
    text = window.document._copy()
    window.open('jab')
    assert window.document.looks['open_hand_front'][2] != 70
    window.document.restore('jab', text)
    assert window.document.looks['open_hand_front'][2] == 70
    assert window.document.show_at(0) == OPEN


def test_delete_a_picture(window, foot):
    window.go(.16)
    window.add_picture('hand', 'claw', str(foot))
    assert window.save()
    window.ask_delete_picture()
    assert 'jab' in window.popup.text
    window.popup.answer('Delete')
    assert window.document.show_at(.16) == {}
    assert not window.document.changed
    data = json.loads((window.document.folder / 'jab.json').read_text())
    assert not any('show' in pose for pose in data['poses'])
    assert 'claw' not in window.opened.file.read_text()
    window.undo()
    assert window.shown().get('hand_front') is not False
    window.redo()       # An old step still has the name in it
    window.play()
    window.tick(.1)
    # The other one is still there
    assert 'open_hand_front' in window.document.looks


@pytest.mark.parametrize('name, usual, problem', [
    ('open', 'hand', 'already'), ('Big', 'hand', 'small letters'),
    ('show', 'hand', 'something else')])
def test_wrong_names(window, foot, name, usual, problem):
    before = window.opened.file.read_bytes()
    with pytest.raises(ValueError, match=problem):
        pictures.add(window.opened, usual, name, foot)
    assert window.opened.file.read_bytes() == before


def test_wrong_pictures(tmp_path):
    Image.new('RGBA', (50, 50)).save(tmp_path / 'a.png')
    Image.new('RGB', (50, 50), 'red').save(tmp_path / 'b.png')
    (tmp_path / 'c.png').write_text('no')
    for name, problem in zip('abc', ('empty', 'background', 'opened')):
        with pytest.raises(ValueError, match=problem):
            pictures.load(tmp_path / f'{name}.png', 50)


def test_the_page_grows(window, tmp_path):
    image = Image.new('RGBA', (910, 140))
    image.paste('red', (5, 5, 905, 135))
    image.save(tmp_path / 'big.png')
    for number in range(3):
        pictures.add(window.opened, 'thigh', f'big{"abc"[number]}',
                     tmp_path / 'big.png')
    page = window.opened.file.with_suffix('.png')
    with Image.open(page) as image:
        assert image.size == (1024, 1024)
    window.images = window.opened.images()
    character.check_atlas(window.opened.file, window.opened.atlas_file)


@draws
def test_you_see_it(window):
    def look():
        actor = film.Actor(window)
        moments = film.watch(window.document, None, 25)
        stage = film.FilmStage(editor=actor)
        actor.go(moments[4])
        return {part['image'] for part, _ in stage.seen_parts(
            moments[4].spots, actor.shown(), False)}
    assert 'hand_open' not in look()
    for i in range(len(window.document.poses)):
        window.document.set_picture(i, 'hand_front', 'open')
    assert {'hand_open', 'hand'} <= look()      # The back hand is a fist


# From Rigby2D

def test_send_the_whole_character(tmp_path, monkeypatch):
    game = shutil.copytree(GAME, tmp_path.resolve() / 'mine')
    window = start(RIGBY, tmp_path, monkeypatch)
    family = send.Family(window.document, game, 'friend')
    assert not any('show' in note for note in family.notes)
    family.send()
    window.close()
    opened = character.Opened(game / 'assets/friend.json')
    data = json.loads((opened.moves / 'block.json').read_text())
    shows = [pose.get('show', {}) for pose in data['poses']]
    name = 'hand_front/default/hand_open'
    assert any(show.get(name) for show in shows)
    assert not shows[0]
    assert opened.body.choices()['hand_front/default/hand'][
        'hand_front/default/hand_open'][name] is True
    slash = json.loads((opened.moves / 'slash.json').read_text())
    assert all(pose['show'] == {'sword/default/sword': True}
               for pose in slash['poses'])


def test_send_one_move(tmp_path, monkeypatch):
    game = shutil.copytree(GAME, tmp_path.resolve() / 'mine')
    window = start(RIGBY, tmp_path, monkeypatch)
    window.open('block')
    parcel = send.Parcel(window.document, game, 'guard')
    assert any(pose.get('show', {}).get('open_hand_front')
               for pose in parcel.data['poses'])
    assert not parcel.notes
    # A fighter without this picture
    file = game / 'assets/fighter.json'
    data = json.loads(file.read_text())
    data['parts'] = [part for part in data['parts'] if 'instead' not in part]
    file.write_text(json.dumps(data))
    parcel = send.Parcel(window.document, game, 'guard')
    assert not any('show' in pose for pose in parcel.data['poses'])
    assert 'no picture hand_open' in parcel.notes[0]
    window.close()
