"""Broken files, work that isn't saved, and other names for moves"""
import shutil

import pytest
from kivy.base import ExceptionManager
from kivy.uix.boxlayout import BoxLayout

import character
import drafts
import editor
import settings
from world import GAME, RIGBY


@pytest.fixture
def game(tmp_path):
    return shutil.copytree(GAME, tmp_path.resolve() / 'game')


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    yield app
    close(app)


def close(app):
    """Like a crash: nobody is asked"""
    if app.editor:
        if app.editor.popup:
            app.editor.popup.dismiss(animation=False)
        app.editor.close()
        app.editor = None
        app.place.clear_widgets()


def answer(app, answer, name=''):
    popup = app.editor.popup
    popup.ids.field.text = name
    popup.answer(answer)
    return popup.text


def change(app):
    """Something that isn't saved yet"""
    app.editor.change(app.editor.document.set_loop, True)
    assert app.editor.document.changed


BROKEN = ['{"poses": [{"time"', '{"poses": []}', '{"poses": [{"x": 1}]}',
          '[]', '{"poses": 3}', '', '{"poses": [{"time": 0, "angles": 5}]}',
          '{"poses": [{"time": 0, "angles": {"tail": 5}}]}']


@pytest.mark.parametrize('text', BROKEN)
def test_a_broken_move(app, game, text):
    (game / 'moves/walk.json').write_text(text)
    assert app.choose(game) is None
    app.editor.choose('walk')
    assert app.editor.document.name == 'kick'
    assert app.editor.ids.moves.value == 'kick'
    assert app.editor.message_is_bad
    assert 'walk.json is broken' in app.editor.message
    app.editor.choose('jab')
    assert app.editor.document.name == 'jab'


def test_the_first_move_is_broken(app, game):
    (game / 'moves/kick.json').write_text('{')
    assert app.choose(game) is None
    assert app.editor.document.name != 'kick'
    close(app)
    for file in (game / 'moves').glob('*.json'):
        file.write_text('{"poses": []}')
    assert 'is broken' in app.choose(game)


def test_work_comes_back_after_a_crash(app, game):
    before = (game / 'moves/kick.json').read_bytes()
    app.choose(game)
    app.editor.keep_draft()
    assert not list(drafts.FOLDER.glob('*'))
    change(app)
    app.editor.keep_draft()
    work = app.editor.document._copy()
    close(app)
    assert (game / 'moves/kick.json').read_bytes() == before

    app.choose(game)
    assert not app.editor.document.changed
    app.editor.ask_draft()
    answer(app, 'Bring it back')
    document = app.editor.document
    assert document._copy() == work and document.changed
    app.editor.undo()
    assert not document.changed
    app.editor.redo()
    assert app.editor.save()
    app.editor.keep_draft()
    assert not list(drafts.FOLDER.glob('*'))


def test_a_new_move_comes_back(app, game):
    app.choose(game)
    app.editor.document.new('jump')
    app.editor.keep_draft()
    close(app)
    app.choose(game)
    app.editor.ask_draft()
    answer(app, 'Bring it back')
    assert app.editor.document.name == 'jump'
    assert not (game / 'moves/jump.json').exists()
    assert app.editor.save()
    assert (game / 'moves/jump.json').exists()


def test_settings_of_rigby_come_back(app, tmp_path):
    folder = shutil.copytree(RIGBY, tmp_path.resolve() / 'fighter')
    app.choose(folder)
    app.editor.document.remember()
    app.editor.document.set_hit('foot_back', 1, .3)
    app.editor.keep_draft()
    close(app)
    app.choose(folder)
    assert app.editor.document.hit is None
    app.editor.ask_draft()
    answer(app, 'Bring it back')
    assert app.editor.document.hit['with'] == 'foot_back'


def test_throw_it_away(app, game):
    app.choose(game)
    change(app)
    app.editor.keep_draft()
    # "Don't save" is an answer too
    app.editor.choose('jab')
    answer(app, "Don't save")
    assert app.editor.document.name == 'jab'
    assert not list(drafts.FOLDER.glob('*'))
    change(app)
    app.editor.keep_draft()
    close(app)
    app.choose(game)
    app.editor.ask_draft()
    answer(app, 'Throw it away')
    assert not list(drafts.FOLDER.glob('*'))


def test_work_that_does_not_fit(app, game):
    app.choose(game)
    file = app.editor.opened.file
    drafts.keep(file, 'kick', '{"poses": [{"time": 0}]}')
    app.editor.ask_draft()
    assert 'does not fit' in answer(app, 'Bring it back')
    assert app.editor.document.name == 'kick'
    assert not app.editor.document.changed
    (drafts.FOLDER / 'x.json').write_text('{')      # Half a file
    assert len(drafts.find(file)) == 1


def test_an_error_does_not_end_movent(app, game):
    app.choose(game)
    change(app)
    careful = editor.Careful(app)
    for _ in range(5):
        assert careful.handle_exception(
            RuntimeError('oops')) == ExceptionManager.PASS
    assert 'oops' in app.editor.message
    assert len(list(drafts.FOLDER.glob('*.json'))) == 1
    # Again and again: it stops, but the work is there
    assert careful.handle_exception(
        RuntimeError('oops')) == ExceptionManager.RAISE
    assert careful.handle_exception(
        KeyboardInterrupt()) == ExceptionManager.RAISE


def test_rename(app, game):
    moves = game / 'moves'
    before = (moves / 'kick.json').read_bytes()
    app.choose(game)
    change(app)
    app.editor.keep_draft()
    app.editor.ask_rename()
    assert 'already' in answer(app, 'OK', 'jab')
    assert 'small letters' in answer(app, 'OK', 'High Kick')
    answer(app, 'OK', 'high_kick')
    assert (moves / 'high_kick.json').read_bytes() == before
    assert not (moves / 'kick.json').exists()
    assert app.editor.ids.moves.value == 'high_kick'
    assert app.editor.document.changed      # Still not saved
    app.editor.keep_draft()
    assert [one[0] for one in drafts.find(app.editor.opened.file)] == [
        'high_kick']


def test_delete(app, game):
    moves = game / 'moves'
    before = (moves / 'kick.json').read_bytes()
    names = sorted(file.stem for file in moves.glob('*.json'))
    app.choose(game)
    change(app)
    app.editor.keep_draft()
    app.editor.ask_delete()
    answer(app, 'Go back')
    assert (moves / 'kick.json').exists()
    app.editor.ask_delete()
    answer(app, 'Delete')
    assert not (moves / 'kick.json').exists()
    assert (moves / 'backup/kick.json').read_bytes() == before
    assert app.editor.document.name == names[names.index('kick') + 1]
    assert not app.editor.document.changed
    assert not list(drafts.FOLDER.glob('*'))


def test_the_last_move_stays(app, game):
    for file in (game / 'moves').glob('*.json'):
        if file.stem != 'kick':
            file.unlink()
    app.choose(game)
    app.editor.ask_delete()
    assert 'only move' in answer(app, 'Delete')
    assert (game / 'moves/kick.json').exists()


def test_a_new_move_can_be_deleted(app, game):
    app.choose(game)
    app.editor.document.new('jump')
    app.editor.ask_delete()
    answer(app, 'Delete')
    assert app.editor.document.name != 'jump'
    assert not (game / 'moves/backup').exists()


def test_not_for_rigby(app, tmp_path):
    app.choose(shutil.copytree(RIGBY, tmp_path.resolve() / 'fighter'))
    ids = app.editor.ids
    for button in ids.rename_button, ids.delete_button:
        assert button.parent is None


def test_choose_a_way(app, game):
    assert app.choose(game) is None
    window = app.editor
    window.choose('kick')
    poses = [pose['time'] for pose in window.document.poses]
    window.go(poses[2])
    window.ids.way.dispatch('on_change', 'Explode')
    assert window.document.way(2) == 'explode'
    assert window.ids.way.value == 'Explode'
    assert window.ids.timeline.links[2] == 'Explode'
    # It belongs to the whole way, and makes no new pose
    window.go((poses[2] + poses[3]) / 2)
    assert window.ids.way.value == 'Explode'
    window.go(poses[3])
    assert window.ids.way.value == 'Even'
    assert len(window.document.poses) == len(poses)
    window.go(poses[-1])
    assert window.leg == -1 and window.ids.way.disabled
    window.undo()
    assert window.document.way(2) is None


def test_swap(app, game):
    assert app.choose(game) is None
    window = app.editor
    window.choose('kick')
    window.swap_move()
    assert window.ids.limb.value == 'Front foot'
    assert 'front foot' in window.message and 'stand' in window.message
    window.undo()
    assert window.ids.limb.value == 'Back foot'
    # Between two poses, it makes a new one
    poses = window.document.poses
    count = len(poses)
    window.go((poses[2]['time'] + poses[3]['time']) / 2)
    window.swap_pose()
    assert len(window.document.poses) == count + 1
    window.choose('slash')
    if window.popup:        # It asks about the changes
        window.popup.answer("Don't save")
    window.document.open('slash')
    window.show()
    window.swap_move()
    assert window.message_is_bad and 'sword' in window.message
