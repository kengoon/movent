"""A move from Rigby2D goes into a game"""
import json
import shutil

import pytest

import character
import send
import settings
from kivent_skeleton.skeleton import Move
from world import GAME, RIGBY


@pytest.fixture
def game(tmp_path):
    return shutil.copytree(GAME, tmp_path / 'game')


@pytest.fixture
def document(tmp_path):
    folder = shutil.copytree(RIGBY, tmp_path / 'fighter')
    document = character.Opened(folder).document()
    document.open('kick')
    return document


def look(game, name):
    """The move as the game plays it"""
    opened = character.Opened(game)
    document = opened.document()
    document.open(name)
    return document


@pytest.mark.parametrize('name', ['kick', 'slash', 'fall', 'squat'])
def test_it_looks_the_same_in_the_game(document, game, name):
    document.open(name)
    if name in ('kick', 'slash'):
        document.set_hit('foot_back', 1, .3)
    send.Parcel(document, game, 'my_' + name).send()
    there = look(game, 'my_' + name)
    assert not there.loop and there.length == pytest.approx(
        document.length, abs=.001)
    for i in range(31):
        time = document.length * i / 30.01
        a, b = (one.body.places(one.pose_at(time))
                for one in (document, there))
        for bone in b:
            assert b[bone][:2] == pytest.approx(a[bone][:2], abs=1), (
                time, bone)


def test_only_one_file_is_written(document, game):
    before = {file: file.read_bytes() for file in game.rglob('*')
              if file.is_file()}
    document.set_hit('foot_back', .75, .3)
    parcel = send.Parcel(document, game, 'my_kick')
    assert not parcel.replaces
    parcel.send()
    after = {file: file.read_bytes() for file in game.rglob('*')
             if file.is_file()}
    new = json.loads(after.pop(game / 'moves/my_kick.json'))
    assert after == before
    assert new['hit'] == document.hit and new['source'] == 'Rigby2D'


def test_old_moves_are_kept(document, game):
    document.set_hit('foot_back', 1, .3)
    original = (game / 'moves/kick.json').read_bytes()
    for power in (.35, .75, .75):
        document.set_hit('foot_back', power)
        parcel = send.Parcel(document, game, 'kick')
        assert parcel.replaces
        parcel.send()
    backup = game / 'moves/backup'
    assert (backup / 'kick.json').read_bytes() == original
    assert json.loads((backup / 'kick_2.json').read_text())[
        'hit']['power'] == .35
    # The third one is the same as the second, so nothing is replaced
    assert json.loads((game / 'moves/kick.json').read_text())[
        'hit']['power'] == .75
    assert len(list(backup.iterdir())) == 2


def test_a_kick_without_a_hit_would_break_the_game(document, game):
    with pytest.raises(ValueError, match='In the game, kick hits'):
        send.Parcel(document, game, 'kick')
    assert send.Parcel(document, game, 'dance')     # A new one may


def test_a_loop_stays_a_loop_and_he_still_goes_forward(document, game):
    document.open('walk')
    old = json.loads((game / 'moves/walk.json').read_text())
    parcel = send.Parcel(document, game, 'walk')
    assert parcel.data['loop'] and parcel.data['start'] == old['start']
    bones = character.Opened(game).body.skeleton.bones
    a, b = (Move('walk', bones, data) for data in (old, parcel.data))
    for i in range(10):
        assert b.pose_at(i / 20)[2] == pytest.approx(
            a.pose_at(i / 20)[2], abs=1)
    document.open('fall')
    with pytest.raises(ValueError, match='end as it begins'):
        send.Parcel(document, game, 'walk')
    document.set_hit('foot_back', 1, .3)
    with pytest.raises(ValueError, match='can not hit'):
        send.Parcel(document, game, 'walk')


def test_what_the_game_does_not_know(document, game):
    document.add_area('tail', 'hip')
    document.set_hit('tail', 1, .3)
    with pytest.raises(ValueError, match='no touch area "Tail"'):
        send.Parcel(document, game, 'my_kick')
    for name in ('My Kick', '../kick', ''):
        with pytest.raises(ValueError, match='small letters'):
            send.Parcel(document, game, name)
    document.set_hit('foot_back', 1, .3)
    document.extras['hits']['kick']['to'] = 9
    with pytest.raises(ValueError, match='ends before'):
        send.Parcel(document, game, 'my_kick')
    with pytest.raises(ValueError, match='not the folder of a game'):
        send.Parcel(document, document.folder, 'my_kick')


def test_the_game_is_remembered(game, document, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    assert send.game() is None
    with pytest.raises(ValueError):
        send.choose_game(document.folder)
    send.choose_game(game)
    assert send.game() == game.resolve()
    shutil.rmtree(game)
    assert send.game() is None
