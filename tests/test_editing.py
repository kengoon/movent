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


# The speed between two poses

def two_poses(document, **more):
    """A new move: 100 to the right, and a leg that goes up"""
    document.new('new_move')
    document.poses[1].update(x=100, **more)
    document.poses[1]['angles']['thigh_back'] += 90
    return document


@pytest.mark.parametrize('way, early, late', [
    ('slow_start', 9, 64), ('slow_end', 51, 96), ('explode', 1, 41)])
def test_ways(document, way, early, late):
    """How far he is after 0.3 and 0.8 of the way"""
    two_poses(document)
    start, end = document.pose_at(0), document.pose_at(.6)
    document.set_way(0, way)
    assert len(document.poses) == 2
    assert document.pose_at(0) == start and document.pose_at(.6) == end
    assert document.pose_at(.18)['x'] == pytest.approx(early, abs=1.5)
    assert document.pose_at(.48)['x'] == pytest.approx(late, abs=1.5)
    # It never goes back or too far
    xs = [document.pose_at(.6 * i / 100)['x'] for i in range(101)]
    assert xs == sorted(xs) and xs[-1] == 100
    document.set_way(0, None)
    assert 'way' not in document.poses[0]
    assert document.pose_at(.3)['x'] == pytest.approx(50)


@pytest.mark.parametrize('way', editing.WAYS)
def test_a_way_does_not_change_how_far_he_walks(document, way):
    two_poses(document, travel=200)
    document.poses[0]['travel'] = 200
    document.set_way(0, way)
    move = document.move()
    assert sum(document.pose_at(.0005 + i * .001, move)['travel'] * .001
               for i in range(600)) == pytest.approx(120, rel=.03)


def test_the_game_gets_the_ways(document, body):
    """The file has poses in between, and Movent hides them again"""
    two_poses(document).set_way(0, 'explode')
    document.save()
    data = json.loads((document.folder / 'new_move.json').read_text())
    assert len(data['poses']) == 2 + len(editing.WAYS['explode'])
    game = editing.Move('new_move', body.skeleton.bones, data)
    other = editing.Document(body, document.folder)
    other.open('new_move')
    assert len(other.poses) == 2 and other.way(0) == 'explode'
    assert not other.changed
    for i in range(31):
        time = i * .02
        now, x = document.pose_at(time), game.pose_at(time)[0]
        assert now['x'] == pytest.approx(x, abs=.05)
        assert now['angles']['thigh_back'] == pytest.approx(
            other.pose_at(time)['angles']['thigh_back'], abs=.05)
    first = other._copy()
    other.save()
    assert json.loads((document.folder / 'new_move.json').read_text()
                      ) == data | {'edited': True}
    assert other._copy() == first


def test_ways_in_a_loop(document):
    document.open('walk')
    last = len(document.poses) - 1
    document.set_way(last, 'slow_end')
    assert document.leg_at(document.length - .01) == last
    document.pose_at(document.length - .01)
    document.set_way(0, 'explode')
    document.set_loop(False)
    assert 'way' not in document.poses[-1]      # Nothing comes after it
    assert document.leg_at(document.length) is None
    document.set_loop(True)
    assert document.way(last) == 'slow_end'


def test_fewer_poses_keep_the_ways(document):
    document.open('kick')
    time = document.poses[3]['time'], document.poses[4]['time']
    document.set_way(3, 'explode')
    document.fewer()
    i = document.pose_near(time[0])
    assert document.way(i) == 'explode'
    assert document.poses[i + 1]['time'] == time[1]


def test_very_close_poses_can_have_a_way(document):
    two_poses(document)
    document.set_time(1, .001)
    for way in editing.WAYS:
        document.set_way(0, way)
        document.save()
        document.open('new_move')
        assert document.way(0) == way


def test_a_way_that_movent_does_not_know(document):
    file = document.folder / 'jab.json'
    data = json.loads(file.read_text())
    data['poses'][0]['way'] = 'teleport'
    file.write_text(json.dumps(data))
    document.open('jab')
    assert document.way(0) is None


def assert_swapped(body, before, after):
    for bone in body.bones:
        if bone == 'sword':
            continue        # It stays in the front hand
        assert after[bone] == pytest.approx(
            before[editing.other_side(bone)], abs=1e-6), bone


def test_swap_the_whole_move(document, body):
    before = [body.places(pose) for pose in document.poses]
    data = document._copy()
    assert document.swap()
    after = [body.places(pose) for pose in document.poses]
    # It begins and ends as the fighter stands. The rest is swapped.
    assert after[0] == before[0] and after[-1] == before[-1]
    for old, new in zip(before[1:-1], after[1:-1]):
        assert_swapped(body, old, new)
    assert document.hit['with'] == 'foot_front'
    document.swap()
    assert document._copy() == data


@pytest.mark.parametrize('name', ['walk', 'stand'])
def test_swap_everything(document, body, name):
    document.open(name)
    before = [body.places(pose) for pose in document.poses]
    assert not document.swap()
    for old, pose in zip(before, document.poses):
        assert_swapped(body, old, body.places(pose))


def test_swap_a_move_after_stand_is_swapped(document, body):
    """So you can turn a whole fighter to the other side"""
    document.open('stand')
    document.swap()
    document.save()
    document.open('kick')
    assert not document.swap()
    stand = document._read_move('stand')['poses'][0]
    assert document.poses[0]['angles'] == stand['angles']


def test_swap_without_stand(document, body):
    (document.folder / 'stand.json').unlink()
    assert not document.swap()


def test_swap_only_one_pose(document, body):
    old = [json.dumps(pose) for pose in document.poses]
    before = body.places(document.poses[3])
    document.swap_pose(3)
    assert_swapped(body, before, body.places(document.poses[3]))
    assert [i for i, pose in enumerate(document.poses)
            if json.dumps(pose) != old[i]] == [3]
    assert document.hit['with'] == 'foot_back'


def test_swap_if_the_sides_are_built_differently(body):
    data = json.loads(json.dumps(body.data))
    for bone in data['bones']:
        if bone['name'] == 'thigh_front':
            bone['angle'] = 30
    other = editing.Body(data)
    pose = other.full({'angles': {'thigh_front': 10, 'thigh_back': -20}})
    before = other.places(pose)
    other.swap(pose)
    assert_swapped(other, before, other.places(pose))


def test_a_sword_can_not_be_swapped(document):
    document.open('slash')
    before = document._copy()
    with pytest.raises(ValueError, match='sword'):
        document.swap()
    assert document._copy() == before


def test_other_side():
    assert editing.other_side('hand_front') == 'hand_back'
    assert editing.other_side('hand_back') == 'hand_front'
    assert editing.other_side('head') == 'head'
