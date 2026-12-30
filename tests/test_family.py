"""A whole character from Rigby2D goes into a game"""
import json
import pathlib
import shutil

import pytest

import character
import send
from kivent_core.managers.resource_managers import texture_manager
from world import GAME, RIGBY, World


@pytest.fixture
def game(tmp_path):
    return shutil.copytree(GAME, tmp_path.resolve() / 'game')


@pytest.fixture
def document(tmp_path):
    folder = shutil.copytree(RIGBY, tmp_path.resolve() / 'fighter')
    document = character.Opened(folder).document()
    document.open('kick')
    document.set_hit('foot_back', .75, .3)
    return document


def files(folder):
    return {file.relative_to(folder).as_posix(): file.read_bytes()
            for file in folder.rglob('*') if file.is_file()}


def test_the_files(document, game):
    before, rigby = files(game), files(document.character.file.parent)
    family = send.Family(document, game, 'ninja')
    assert files(game) == before        # Nothing is written before send
    family.send()
    after = files(game)
    assert before.items() <= after.items()
    new = set(after) - set(before)
    assert new == {f'assets/ninja.{end}' for end in (
        'json', 'atlas', 'png')} | {
            f'moves/ninja/{name}.json' for name in document.names()}
    assert files(document.character.file.parent) == rigby
    assert after['assets/ninja.png'] == rigby['fighter.png']
    kick = json.loads(after['moves/ninja/kick.json'])
    assert kick['hit']['with'] == 'foot_back'
    assert 'hit' not in json.loads(after['moves/ninja/walk.json'])
    assert json.loads(after['assets/ninja.json'])['areas'] == document.areas
    # The game still opens with its own fighter
    assert character.find(game)[1].name == 'fighter.json'
    assert character.Opened(game).path == game
    ninja = character.Opened(game / 'assets/ninja.json')
    assert ninja.document().names() == document.names()
    assert not character.told()     # They are all in the usual places


def test_a_game_can_show_him(document, game, monkeypatch):
    """With the lines that the editor gives you"""
    family = send.Family(document, game, 'ninja_seen')
    family.send()
    world = World()
    monkeypatch.chdir(game)
    found = {'texture_manager': texture_manager, 'pathlib': pathlib,
             'skeletons': world.system}
    exec(family.code(), found)
    skeleton = found['ninja_seen']
    assert set(skeleton.moves) == set(document.names())
    # Every bone is where Rigby2D has it
    opened = character.Opened(game / 'assets/ninja_seen.json')
    there = opened.document()
    for name in document.names():
        document.open(name)
        there.open(name)
        assert there.loop == document.loop
        assert there.length == pytest.approx(document.length, abs=.001)
        for i in range(11):
            time = document.length * i / 10.01
            a, b = (one.body.places(one.pose_at(time))
                    for one in (document, there))
            for bone in a:
                assert b[bone] == pytest.approx(a[bone], abs=.3), (name, bone)
    entity = world.game.entities[world.system.add_character(
        'ninja_seen', (500, 0), 'kick')]
    world.system.update(1 / 60)
    assert entity.skeleton.entity_id == entity.entity_id


def test_names(document, game):
    assert send.free_name(document, game) == 'fighter_2'
    for name in 'Ninja', 'my ninja', 'backup', '../ninja', '':
        with pytest.raises(ValueError):
            send.Family(document, game, name)
    with pytest.raises(ValueError, match='of its own'):
        send.Family(document, game, 'fighter')
    (game / 'moves/robot').mkdir()
    with pytest.raises(ValueError, match='something else'):
        send.Family(document, game, 'robot')


def test_send_him_again(document, game):
    send.Family(document, game, 'ninja').send()
    folder = game / 'moves/ninja'
    before = files(game)
    again = send.Family(document, game, 'ninja')
    assert again.replaces and send.free_name(document, game) == 'fighter_2'
    again.send()
    assert files(game) == before        # Nothing is new, so nothing changes

    # You change one move here, and make another one
    ninja = character.Opened(game / 'assets/ninja.json').document()
    ninja.open('jab')
    ninja.set_loop(True)
    ninja.save()
    changed = (folder / 'jab.json').read_bytes()
    ninja.new('mine')
    ninja.save()
    mine = (folder / 'mine.json').read_bytes()
    # And squat is gone in Rigby2D
    del document.character.moves['squat']
    send.Family(document, game, 'ninja').send()
    assert (folder / 'jab.json').read_bytes() == before['moves/ninja/jab.json']
    assert changed in files(folder / 'backup').values()
    assert (folder / 'mine.json').read_bytes() == mine
    assert not (folder / 'squat.json').exists()
    assert (folder / 'backup/squat.json').exists()


def test_what_you_should_know(document, game):
    moves = document.character.moves
    moves['Jump Kick!'] = moves['kick']
    moves['jump kick'] = moves['kick']
    document.extras['hits']['jab'] = {
        'from': .1, 'to': 99, 'with': 'hand_front', 'power': 1}
    family = send.Family(document, game, 'ninja')
    names = {file.stem for file in family.files}
    assert {'jump_kick', 'jump_kick_2'} <= names
    text = '\n'.join(family.notes)
    assert 'Jump Kick! is jump_kick in the game' in text
    assert 'jab does not hit' in text
    assert 'changes in' not in text     # The move shows it itself


def test_a_game_with_other_folders(document, tmp_path):
    data = tmp_path.resolve() / 'other/data'
    for folder in 'heroes', 'pictures', 'animations':
        (data / folder).mkdir(parents=True)
    shutil.copy(GAME / 'assets/fighter.json', data / 'heroes/boss.json')
    shutil.copy(GAME / 'assets/fighter.png', data / 'pictures')
    shutil.copy(GAME / 'assets/fighter.atlas', data / 'pictures/boss.atlas')
    shutil.copytree(GAME / 'moves', data / 'animations/boss')
    boss = data / 'heroes/boss.json'
    character.tell(boss, 'moves', data / 'animations/boss')
    character.tell(boss, 'atlas', data / 'pictures/boss.atlas')
    send.Family(document, boss, 'ninja').send()
    assert (data / 'pictures/ninja.atlas').exists()
    assert (data / 'animations/ninja/kick.json').exists()
    ninja = character.Opened(data / 'heroes/ninja.json')
    assert ninja.document().names() == document.names()
