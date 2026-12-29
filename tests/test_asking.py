"""Files of a character that aren't in the usual places"""
import json
import shutil

import pytest

import asking
import character
import send
import settings
from world import GAME, RIGBY


@pytest.fixture
def other(tmp_path):
    """The same fighter in a game with other folders, and without a sword"""
    root = (tmp_path / 'other').resolve()
    for folder in 'heroes', 'pictures', 'animations/ninja':
        (root / 'data' / folder).mkdir(parents=True)
    data = json.loads((GAME / 'assets/fighter.json').read_text())
    for key in 'bones', 'parts', 'areas':
        data[key] = [one for one in data[key] if 'sword' not in (
            one.get('bone'), one.get('name'), one.get('parent'))]
    (root / 'data/heroes/ninja.json').write_text(json.dumps(data))
    shutil.copy(GAME / 'assets/fighter.png', root / 'data/pictures')
    shutil.copy(GAME / 'assets/fighter.atlas',
                root / 'data/pictures/heroes.atlas')
    move = json.loads((GAME / 'moves/kick.json').read_text())
    for pose in move['poses']:
        pose['angles'].pop('sword', None)
    (root / 'data/animations/ninja/kick.json').write_text(json.dumps(move))
    return root


@pytest.fixture
def ask(monkeypatch):
    """Finds a character. The answers are given one after the other."""
    asked, texts = [], []

    class Dialog:
        def __init__(self, answers, done, title, text):
            texts.append(text)
            self.done, self.first = done, answers[0]

        def open(self):
            self.done(self.first, '')

    class FileDialog:
        def __init__(self, done, endings, path, title, icon):
            asked.append(title.split()[-1].strip('?'))
            self.done = done

        def open(self):
            if ask.answers:
                self.done(str(ask.answers.pop(0)))

    class Clock:
        @staticmethod
        def schedule_once(do):
            do(0)
    monkeypatch.setattr(asking, 'Dialog', Dialog)
    monkeypatch.setattr(asking, 'FileDialog', FileDialog)
    monkeypatch.setattr(asking, 'Clock', Clock)

    def ask(path, *answers, pick=False):
        asked.clear()
        texts.clear()
        ask.answers, found, wrong = list(answers), [], []
        # A dialog calls the next one before its own variable is there
        asking.Finder(path, found.append, wrong.append, pick)
        assert not ask.answers
        return (found or [None])[0], list(asked), wrong
    ask.texts = texts
    return ask


def test_no_question_if_all_is_in_its_place(ask):
    assert ask(GAME, pick=True) == (GAME.resolve(), [], [])
    assert ask(RIGBY, pick=True) == (RIGBY.resolve(), [], [])


def test_everything_somewhere_else(ask, other):
    data = other / 'data'
    bones = data / 'heroes/ninja.json'
    answers = bones, data / 'animations/ninja', data / 'pictures/heroes.atlas'
    assert ask(other, *answers) == (bones, ['bones', 'moves', 'atlas'], [])
    # Only once
    assert ask(bones) == (bones, [], [])
    opened = character.Opened(bones)
    assert (opened.name, opened.path) == ('ninja', bones)
    assert opened.document().names() == ['kick']
    assert opened.images()['head'].width > 10
    # If one of them is gone later, it asks only for that one
    shutil.move(data / 'pictures', data / 'images')
    assert ask(bones, data / 'images/heroes.atlas')[1] == ['atlas']


def test_only_what_is_missing(ask, tmp_path):
    game = (tmp_path / 'game').resolve()
    shutil.copytree(GAME, game)
    bones = game / 'assets/fighter.json'
    shutil.move(game / 'moves', game / 'animations')
    assert ask(game, game / 'animations') == (bones, ['moves'], [])
    shutil.move(game / 'animations', game / 'moves')
    shutil.move(game / 'assets/fighter.atlas', game / 'assets/all.atlas')
    assert ask(game, game / 'assets/all.atlas') == (bones, ['atlas'], [])
    assert character.Opened(game).path == game


def test_a_wrong_answer_is_asked_again(ask, other):
    data = other / 'data'
    bones = data / 'heroes/ninja.json'
    wrong = data / 'animations/ninja/kick.json'
    found, asked, _ = ask(
        other, wrong, bones, data / 'heroes', data / 'animations/ninja',
        RIGBY / 'fighter.atlas', data / 'pictures/heroes.atlas')
    assert found == bones
    assert asked == ['bones'] * 2 + ['moves'] * 2 + ['atlas'] * 2
    assert 'not an atlas of Kivy' in ask.texts[-1]


def test_an_atlas_of_another_character(other):
    atlas = other / 'data/pictures/heroes.atlas'
    pages = json.loads(atlas.read_text())
    del next(iter(pages.values()))['head']
    atlas.write_text(json.dumps(pages))
    with pytest.raises(ValueError, match='it has no head'):
        character.check_atlas(other / 'data/heroes/ninja.json', atlas)


def test_several_fighters_in_one_game(ask, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    game = (tmp_path / 'root/game').resolve()
    shutil.copytree(GAME, game)
    for end in '.json', '.atlas':
        shutil.copy(game / f'assets/fighter{end}', game / f'assets/ninja{end}')
    (game / 'moves/ninja').mkdir()
    shutil.copy(GAME / 'moves/jab.json', game / 'moves/ninja')
    ninja = game / 'assets/ninja.json'
    assert ask(game, ninja, pick=True) == (ninja, ['bones'], [])
    assert character.Opened(ninja).document().names() == ['jab']
    assert ask(game)[1] == []       # The card of the first one
    character.remember(ninja)
    assert character.nearby(tmp_path / 'root', tmp_path / 'none') == [
        ('game', ninja), ('game', game)]


def test_a_new_move_without_stand(ask, other):
    data = other / 'data'
    bones = data / 'heroes/ninja.json'
    ask(bones, data / 'animations/ninja', data / 'pictures/heroes.atlas')
    document = character.Opened(bones).document()
    document.new('jump')
    document.save()
    assert (data / 'animations/ninja/jump.json').exists()


def test_send_into_other_places(ask, other, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    data = other / 'data'
    bones = data / 'heroes/ninja.json'
    ask(bones, data / 'animations/ninja', data / 'pictures/heroes.atlas')
    send.choose_game(bones)
    assert send.game() == bones
    shutil.copytree(RIGBY, tmp_path / 'rigby')
    document = character.Opened(tmp_path / 'rigby').document()
    document.open('walk')
    send.Parcel(document, send.game(), 'stroll').send()
    assert (data / 'animations/ninja/stroll.json').exists()
