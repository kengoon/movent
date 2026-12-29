"""python -m pytest tests"""
import json
import pathlib
import shutil

import pytest

import editing
from world import FRAME, GAME, World

MOVES = GAME / 'moves'


@pytest.fixture(scope='module')
def body():
    return editing.Body(GAME / 'assets/fighter.json')


@pytest.fixture
def document(body, tmp_path):
    for file in MOVES.glob('*.json'):
        shutil.copy(file, tmp_path)
    document = editing.Document(body, tmp_path)
    document.open('kick')
    return document


@pytest.mark.parametrize('name', ['kick', 'walk', 'fall', 'block'])
def test_it_looks_the_same_in_the_game(document, body, name):
    """Also the loose bones, while it plays"""
    world = World()
    entity = world.add()
    world.play(entity, name, blend=0)
    document.open(name)
    move, springs = document.move(), editing.Springs()
    stand = json.loads((MOVES / 'stand.json').read_text())['poses'][0]
    body.places(body.full(stand), springs)
    start = document.data.get('start', 0)
    for i in range(1, 40):
        world.game.update(FRAME)
        spots = body.places(document.pose_at(start + i * FRAME, move),
                            springs, FRAME)
        for bone in ('head', 'hand_front', 'hand_back', 'foot_back'):
            assert body.point(spots[bone], 10) == pytest.approx(
                entity.skeleton.point_on(bone, 10), abs=.15), (i, bone)


@pytest.mark.parametrize('limb, end', [('arm', 'hand'), ('leg', 'foot')])
def test_a_limb_reaches(document, body, limb, end):
    pose = document.poses[0]
    for side in editing.SIDES:
        upper = {'arm': 'upper_arm', 'leg': 'thigh'}[limb]
        x, y, _ = body.places(pose)[f'{upper}_{side}']
        turned = body.places(pose)[f'{end}_{side}'][2]
        for by in ((40, 30), (-50, -20), (10, -70)):
            body.reach(pose, limb, side, x + by[0], y + by[1])
            spot = body.places(pose)[f'{end}_{side}']
            assert spot[:2] == pytest.approx((x + by[0], y + by[1]), abs=.01)
            assert editing.shortest(spot[2] - turned) == pytest.approx(
                0, abs=.01)
        # Too far away: it is stretched out in this direction
        body.reach(pose, limb, side, x + 900, y)
        spot = body.places(pose)[f'{end}_{side}']
        assert spot[1] == pytest.approx(y, abs=.01) and spot[0] > x + 90


def test_the_feet_stay(document, body):
    pose = document.poses[0]
    before = body.places(pose)

    def lower():
        pose['y'] -= 25
        pose['x'] += 10
    body.with_feet(pose, lower)
    after = body.places(pose)
    assert after['hip'][1] == before['hip'][1] - 25
    for side in editing.SIDES:
        assert after[f'foot_{side}'] == pytest.approx(
            before[f'foot_{side}'], abs=.01)


def test_twist(document, body):
    pose = document.poses[0]
    for what in ('shoulders', 'hips'):
        body.twist(pose, what, 33)
        assert body.twist(pose, what) == 33


def test_poses_in_time(document):
    count, length = len(document.poses), document.length
    time = (document.poses[4]['time'] + document.poses[5]['time']) / 2
    looks = document.pose_at(time)
    i = document.add_pose(time)
    assert i == 5 and len(document.poses) == count + 1
    assert document.poses[5]['angles'] == pytest.approx(looks['angles'])
    # It can't be moved past the ones next to it
    document.set_time(5, 9)
    assert document.poses[4]['time'] < document.poses[5]['time'] < (
        document.poses[6]['time'])
    document.delete_pose(5)
    assert len(document.poses) == count
    with pytest.raises(ValueError):
        document.delete_pose(0)
    document.stretch(length * 2)
    assert document.length == pytest.approx(2 * length)
    document.move()


@pytest.mark.parametrize('name', [file.stem for file in MOVES.glob('*.json')])
def test_fewer_poses_look_the_same(document, body, name):
    document.open(name)
    before, count = document.move(), len(document.poses)
    document.fewer()
    # Your own moves can have only a few, and need all of them
    assert len(document.poses) <= (count * .75 if count > 16 else count)
    after = document.move()
    for i in range(41):
        time = document.length * i / 40
        a, b = (body.places(document.pose_at(time, move))
                for move in (before, after))
        for bone in a:
            assert abs(a[bone][0] - b[bone][0]) < 14, (time, bone)
            assert abs(a[bone][1] - b[bone][1]) < 14, (time, bone)


def test_undo(document):
    first = json.dumps(document.data)
    assert not document.changed
    document.remember()
    document.poses[1]['x'] = 50
    document.remember()
    document.delete_pose(1)
    second = json.dumps(document.data)
    assert document.changed
    document.undo()
    document.undo()
    assert json.dumps(document.data) == first and not document.changed
    document.undo()
    document.redo()
    document.redo()
    assert json.dumps(document.data) == second


def test_save(document, body):
    original = (document.folder / 'kick.json').read_bytes()
    for x in (3, 4):
        document.poses[0]['x'] = x
        document.save()
    # The backup is still the first one, and nothing else is in the folder
    assert (document.folder / 'backup/kick.json').read_bytes() == original
    assert not list(document.folder.glob('*.new'))
    before = document.pose_at(.33)
    other = editing.Document(body, document.folder)
    other.open('kick')
    assert other.data['edited'] and not other.changed
    after = other.pose_at(.33)
    assert after['angles'] == pytest.approx(before['angles'], abs=.02)


@pytest.mark.parametrize('name', ['walk', 'hit_head'])
def test_the_way_is_saved(document, name):
    document.open(name)
    before = [pose['travel'] for pose in document.poses]
    assert any(before)
    document.save()
    document.open(name)
    assert [pose['travel'] for pose in document.poses] == pytest.approx(
        before, abs=.06)


def test_new(document):
    for name in ('kick', 'Jump Kick', '../bad', ''):
        with pytest.raises(ValueError):
            document.new(name)
    document.new('jump_kick')
    assert document.changed and len(document.poses) == 2
    document.save()
    assert 'jump_kick' in document.names()
    assert not (document.folder / 'backup').exists()


def test_loop_and_back(document):
    length = document.length
    document.set_loop(True)
    document.move()
    assert document.length == length
    document.set_loop(False)
    document.move()
    assert document.length == length


def test_the_hit_stays_inside(document):
    document.data.pop('hit', None)
    document.set_hit('foot_back', 1, .3)
    assert document.data['hit'] == {
        'from': .25, 'to': .35, 'with': 'foot_back', 'power': 1}
    document.move_hit('from', .9)
    assert document.data['hit']['from'] == pytest.approx(.33)
    document.move_hit('to', 7)
    assert document.data['hit']['to'] == document.length
    document.stretch(.5)
    assert document.data['hit']['to'] == .5
    document.set_hit(None, 0)
    assert 'hit' not in document.data
