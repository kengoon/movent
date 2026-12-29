"""An export from Rigby2D: watch it, and add what a game needs"""
import json
import shutil

import pytest

import character
from world import GAME, RIGBY


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path / 'fighter'
    shutil.copytree(RIGBY, folder)
    return folder


@pytest.fixture
def document(folder):
    document = character.Opened(folder).document()
    document.open('kick')
    return document


def export(folder, change):
    """A new export from Rigby2D"""
    file = folder / 'fighter.json'
    data = json.loads(file.read_text())
    change(data)
    file.write_text(json.dumps(data))
    return character.Opened(folder)


def test_both_kinds_of_folders(folder, tmp_path):
    assert character.find(GAME)[0] == 'game'
    assert character.find(GAME / 'assets/fighter.json')[0] == 'game'
    assert character.find(folder)[0] == 'rigby'
    assert character.find(folder / 'fighter.json')[0] == 'rigby'
    # The settings are not a character
    (folder / 'fighter.extras.json').write_text('{"hits": {}, "areas": []}')
    assert character.find(folder)[1].name == 'fighter.json'
    with pytest.raises(ValueError, match='no character'):
        character.find(tmp_path)


def test_the_same_kick_in_both(document):
    """The fighter of the game and the one from Rigby2D look the same"""
    game = character.Opened(GAME).document()
    game.open('kick')
    assert document.length == pytest.approx(game.length, abs=.001)
    for i in range(20):
        time = game.length * i / 20
        a, b = (one.body.places(one.pose_at(time)) for one in (game, document))
        for bone in ('head', 'hand_front', 'foot_back'):
            assert b[bone][:2] == pytest.approx(a[bone][:2], abs=2)


def test_hits_and_areas_are_saved(document, folder):
    before = {file.name: file.read_bytes() for file in folder.iterdir()}
    assert not document.changed
    document.set_hit('foot_back', 1, .3)
    document.move_hit('to', .4)
    document.add_area('ear', 'head')
    document.drag_area('ear', 'end', 31.234, 0)
    document.drag_area('ear', 'all', 2, 3)
    assert document.changed
    document.save()
    assert not document.changed
    again = character.Opened(folder).document()
    again.open('kick')
    assert again.hit == {'from': .25, 'to': .4, 'with': 'foot_back',
                         'power': 1}
    assert again.area('ear') == {'name': 'ear', 'bone': 'head', 'start': 2,
                                 'end': 33.23, 'radius': 10, 'y': 3}
    # The files of Rigby2D are untouched, and nothing else is there
    after = {file.name: file.read_bytes() for file in folder.iterdir()}
    assert after.pop('fighter.extras.json')
    assert after == before


def test_every_move_has_its_own_hit(document):
    document.set_hit('foot_back', 1, .3)
    document.open('jab')
    assert document.hit is None
    document.set_hit('hand_front', .35, .2)
    document.open('kick')
    assert document.hit['with'] == 'foot_back'


def test_undo(document):
    document.remember()
    document.set_hit('foot_back', 1, .3)
    document.remember()
    document.delete_area('head')
    document.undo()
    assert document.area('head') and document.hit
    document.undo()
    assert not document.hit and not document.changed
    document.redo()
    assert document.hit


def test_an_area_that_is_needed_stays(document):
    document.set_hit('foot_back', 1, .3)
    with pytest.raises(ValueError, match='kick hits with Back foot'):
        document.delete_area('foot_back')
    for name in ('Ear', 'head', ''):
        with pytest.raises(ValueError):
            document.add_area(name, 'head')


def test_the_area_under_the_mouse(document):
    spots = document.body.places(document.poses[0])
    for name in ('head', 'belly', 'foot_front'):
        area = document.area(name)
        middle = document.body.point(
            spots[area['bone']], (area['start'] + area['end']) / 2)
        assert document.find_area(spots, *middle)
    assert document.find_area(spots, 500, 500) is None


def test_a_new_export_keeps_the_settings(document, folder):
    document.set_hit('foot_back', 1, .3)
    document.open('jab')
    document.set_hit('hand_front', .35, .2)
    document.save()
    settings = json.dumps(document.extras)

    def change(data):
        del data['animations']['jab']
        data['bones'] = [bone for bone in data['bones']
                         if not bone['name'].startswith('hair')
                         and bone['name'] != 'sword']
        data['slots'] = [slot for slot in data['slots'] if not (
            slot['bone'].startswith('hair') or slot['bone'] == 'sword')]
        for move in data['animations'].values():
            move.pop('slots', None)
            for bone in 'sword', 'hair_a', 'hair_b', 'hair_c':
                move['bones'].pop(bone, None)
    new = export(folder, change)
    document.replace(new.body, new.rigby)
    assert document.name in document.names() and 'jab' not in document.names()
    problems = ' '.join(document.problems())
    assert 'The move jab is gone' in problems
    assert 'The bone sword is gone' in problems
    assert 'kick' not in problems
    assert document.area('sword') is None       # It can't be shown
    assert json.dumps(document.extras) == settings
    document.save()
    assert json.loads(document.file.read_text())['hits']['jab']


def test_it_says_if_a_move_is_too_short_now(document, folder):
    document.move_hit if document.hit else document.set_hit(
        'foot_back', 1, document.length - .06)

    def change(data):
        for lines in data['animations']['kick']['bones'].values():
            for keys in lines.values():
                for key in keys:
                    key['time'] = key.get('time', 0) / 2
                    key.pop('curve', None)
    new = export(folder, change)
    document.replace(new.body, new.rigby)
    assert document.problems() == ['kick ends before it hits.']


def test_a_broken_settings_file_is_left_alone(folder):
    file = folder / 'fighter.extras.json'
    file.write_text('{"hits": ')
    with pytest.raises(ValueError, match='leave it alone'):
        character.Opened(folder).document()
    assert file.read_text() == '{"hits": '


def test_another_body_gets_areas_too(folder):
    """No bone has a name of the fighter"""
    def change(data):
        text = json.dumps(data)
        for name in ('head', 'chest', 'thigh', 'shin', 'foot', 'hand', 'arm'):
            text = text.replace(name, 'x' + name[::-1])
        data.clear()
        data.update(json.loads(text))
    file = folder / 'fighter.atlas'
    text = file.read_text()
    for name in ('head', 'chest', 'thigh', 'shin', 'foot', 'hand', 'arm'):
        text = text.replace(name, 'x' + name[::-1])
    file.write_text(text)
    document = export(folder, change).document()
    assert 5 < len(document.areas) <= 24
    assert {area['bone'] for area in document.areas} <= set(
        document.body.bones)


def test_the_characters_nearby(tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    shutil.copytree(GAME, tmp_path / 'root/game')
    shutil.copytree(RIGBY, tmp_path / 'root/other/characters/fighter')
    none = tmp_path / 'none'
    found = character.nearby(tmp_path / 'root', none)
    assert [(kind, path.name) for kind, path in found] == [
        ('game', 'game'), ('rigby', 'fighter')]
    character.remember(tmp_path / 'root/other/characters/fighter')
    assert character.nearby(tmp_path / 'root', none)[0][0] == 'rigby'


def test_the_examples_are_there(tmp_path, monkeypatch):
    """Everybody who starts Movent for the first time has something to open"""
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    assert character.nearby(tmp_path) == [('game', GAME), ('rigby', RIGBY)]
