"""The website plays the moves with a player of its own, in
website/static/player.js. It has to show the same as KivEnt. This needs Node,
which runs JavaScript."""
import json
import os
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).parents[1]
GAME = ROOT / 'examples/fighter_game'
HIGH = 1000        # Of the pretended picture
# Loads the player without a browser. It draws on a canvas that only
# remembers which pictures were drawn.
RUN = '''
const fs = require('fs'), vm = require('vm');
const {player, data, times, height} = JSON.parse(fs.readFileSync(0, 'utf8'));
const page = {console};
page.window = page;
vm.createContext(page);
vm.runInContext(
  fs.readFileSync(player, 'utf8') + ';window.Fighter = Fighter;', page);
const fighter = new page.Fighter(data, {height});
let drawn;
const pen = new Proxy({}, {
  get: (_, name) => (picture, x, y) => {
    if (name === 'drawImage') drawn.push([x, y]);
  },
  set: () => true});
const found = {};
for (const [name, moments] of Object.entries(times)) {
  found[name] = moments.map(time => {
    fighter.play(name);
    fighter.time = time;
    fighter.update(0);
    drawn = [];
    fighter.draw(pen);
    return {pose: fighter.move.at(time), drawn};
  });
}
console.log(JSON.stringify(found));
'''
# What the moves of the example don't have: pictures in a loop, and something
# that is hidden at the start
MORE = {
    'loop_with_pictures': {'loop': True, 'length': 1, 'poses': [
        {'time': 0, 'show': {'hat': True}},
        {'time': .4, 'angles': {'chest': 20}},
        {'time': .7, 'show': {'hand_front': False}}]},
    'one_pose': {'poses': [{'time': 0, 'show': {'open_hand_back': True}}]}}


def load(file):
    return json.loads(file.read_text('utf-8'))


@pytest.fixture(scope='module')
def data():
    moves = {file.stem: load(file) for file in (GAME / 'moves').glob('*.json')}
    return {'skeleton': load(GAME / 'assets/fighter.json'),
            'atlas': load(GAME / 'assets/fighter.atlas')['fighter.png'],
            'moves': {**moves, **MORE}}


@pytest.fixture(scope='module')
def times(data):
    """Moments in every move: right after each pose, between, and later"""
    found = {}
    for name, move in data['moves'].items():
        keys = [pose['time'] for pose in move['poses']]
        end = move.get('length', keys[-1])
        found[name] = sorted(
            [key + .001 for key in keys]
            + [end * (i + .5) / 23 for i in range(23)]
            + [end + .013, end * 1.6 + .013])
    return found


@pytest.fixture(scope='module')
def website(data, times):
    """What the player of the website does at these moments"""
    node = shutil.which('node')
    if not node:
        # GitHub's computers have it, so there it may not be left out
        assert not os.environ.get('CI'), 'Node is missing'
        pytest.skip('This test needs Node, see nodejs.org')
    done = subprocess.run(
        [node, '-e', RUN], capture_output=True, encoding='utf-8', timeout=60,
        input=json.dumps({'player': str(ROOT / 'website/static/player.js'),
                          'data': data, 'times': times, 'height': HIGH}))
    assert not done.returncode, done.stderr
    return json.loads(done.stdout)


@pytest.fixture(scope='module')
def kivent(data):
    """The same moves in KivEnt"""
    from kivent_skeleton.skeleton import Move
    skeleton = data['skeleton']
    bones = {bone['name']: i for i, bone in enumerate(skeleton['bones'])}
    parts = [part.get('name', part['bone']) for part in skeleton['parts']]
    return {name: Move(name, bones, move, parts)
            for name, move in data['moves'].items()}


def test_the_website_shows_the_same_pictures(data, times, website, kivent):
    # A canvas counts from the top, and an atlas from the bottom
    names = {(x, HIGH - y - h): image
             for image, (x, y, w, h) in data['atlas'].items()}
    for name, move in kivent.items():
        for time, found in zip(times[name], website[name], strict=True):
            show = move.show_at(time)
            seen = [part['image'] for part in data['skeleton']['parts']
                    if show.get(part.get('name', part['bone']),
                                not part.get('hidden'))]
            assert [names[tuple(place)] for place in found['drawn']] == seen, (
                f'{name} after {time:.3f} s')


def test_the_website_moves_the_same_way(times, website, kivent):
    for name, move in kivent.items():
        for time, found in zip(times[name], website[name], strict=True):
            assert found['pose'] == pytest.approx(
                move.pose_at(time), abs=.02), f'{name} after {time:.3f} s'
