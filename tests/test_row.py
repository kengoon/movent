"""Several moves in a row: does it go over like in the game?"""
import shutil

import pytest
from kivy.uix.boxlayout import BoxLayout

import character
import editor
import film
import hearing
import settings
from playing import Row, report
from world import GAME, RIGBY, World

FPS = 60


@pytest.fixture(params=[GAME])
def window(request, tmp_path, monkeypatch):
    monkeypatch.setattr(character, 'RECENT', tmp_path / 'recent.json')
    monkeypatch.setattr(settings, 'FILE', tmp_path / 'settings.json')
    app = editor.EditorApp()
    app.place = BoxLayout()
    monkeypatch.setattr(editor.App, '_running_app', app)
    assert app.choose(shutil.copytree(
        request.param, tmp_path.resolve() / 'game')) is None
    app.editor.ids.stage.size = 1000, 700
    app.editor.open('jab')
    yield app.editor
    app.editor.close()


def played(row, seconds):
    for _ in range(round(seconds * FPS)):
        row.step(1 / FPS)
        yield row


def test_the_order(window):
    row = Row(window.document, ['jab', 'cross', 'kick'])
    names, hits = [], []
    for now in played(row, row.seconds + .4):
        if not names or names[-1] != now.name:
            names.append(now.name)
        if now.hits:
            hits.append(now.name)
    assert names == hits == ['jab', 'cross', 'kick']
    assert row.rounds == 0
    list(played(row, .3))
    assert row.rounds == 1 and row.name == 'jab'


def test_like_in_the_game(window):
    """She goes over from the middle of a jab to a kick"""
    world = World()
    her = world.add()
    # The game starts without a blend here
    world.play(her, 'jab', blend=1e-6)
    row = Row(window.document, ['jab', 'kick'], soon=True)
    end, started = row.end, False
    most = 0
    for i in range(round((row.seconds) * FPS) - 1):
        time = (i + 1) / FPS
        if not started and time >= end:
            world.play(her, 'kick')
            started = True
        world.game.update(1 / FPS)
        row.step(1 / FPS)
        assert row.name == her.skeleton.move
        for bone in 'hand_front', 'foot_back', 'head':
            x, y, _ = row.spots[bone]
            a, b = her.skeleton.point_on(bone)
            most = max(most, abs(x - a), abs(y - b))
    # The game sees the end one picture later or earlier, so not exactly 0
    assert started and most < 14


def test_no_jump_between_them(window):
    for soon in False, True:
        row = Row(window.document, ['jab', 'cross', 'kick'], soon=soon)
        before, name = row.spots['foot_front'], row.name
        for now in played(row, row.seconds):
            if now.name != name:
                x, y, _ = now.spots['foot_front']
                assert abs(x - before[0]) < 8 and abs(y - before[1]) < 8
            before, name = now.spots['foot_front'], now.name


def test_right_after_the_hit(window):
    slow = Row(window.document, ['jab', 'kick'])
    fast = Row(window.document, ['jab', 'kick'], soon=True)
    hit = window.document.hit
    assert slow.seconds - fast.seconds == pytest.approx(
        window.document.length - hit['to'], abs=.001)


def test_a_loop_is_played_once(window):
    row = Row(window.document, ['walk', 'kick'])
    walk, kick = row.pieces[0].move, row.pieces[1].move
    assert row.seconds == pytest.approx(walk.length + kick.length, abs=.001)
    list(played(row, walk.length + .05))
    assert row.name == 'kick' and row.way > 20


def test_what_is_not_saved_is_played(window):
    window.document.stretch(1)
    assert Row(window.document, ['jab', 'jab']).seconds == pytest.approx(2)


def test_if_it_fits(window):
    found = report(Row(window.document, ['jab', 'cross']))
    assert found == ['jab to cross: fits well.']
    x = window.document.poses[0]['x']
    # She ends with her feet somewhere else
    last = window.document.poses[-1]
    last['x'] = x + 40
    assert 'slides 40 px' in report(Row(
        window.document, ['jab', 'cross']))[0]


def test_what_it_hits(window, monkeypatch):
    heard = []
    monkeypatch.setattr(hearing.Hearing, 'play',
                        lambda self, hit: heard.append(hit['with']))
    window.has_partner = True
    window.set_far(135)
    window.row = ['jab', 'kick', 'Nothing', 'Nothing']
    window.in_row = True
    window.write_row(0)
    assert 'jab hits.' in window.row_text and 'kick hits.' in window.row_text
    window.play()
    hurt = 0
    for _ in range(round(1.2 * FPS)):
        window.tick(1 / FPS)
        hurt += window.partner.hit_at is not None
    window.stop()
    assert len(heard) == 2 and heard[1] == 'foot_back' and hurt > 10
    window.set_far(330)
    window.write_row(0)
    assert 'jab misses by' in window.row_text


def test_in_the_window(window):
    window.in_row = True
    assert window.row[0] == 'jab' and window.row[1] in window.document.names()
    window.set_row(1, 'cross')
    window.set_row(2, 'kick')
    window.set_row(1, 'Nothing')
    assert window.row_names() == ['jab', 'kick']
    window.play()
    for _ in range(35):
        window.tick(1 / FPS)
    assert window.played.name == 'kick' and window.title.startswith('kick')
    window.stop()
    window.open('kick')
    assert window.in_row            # It is one of them
    window.open('bow')
    assert not window.in_row
    window.in_row = True
    assert window.row[0] == 'bow'


def test_as_a_film(window):
    window.row = ['jab', 'cross', 'Nothing', 'Nothing']
    window.in_row = True
    row = Row(window.document, ['jab', 'cross'])
    moments = film.watch(window.document, None, 25, window.row_names())
    assert len(moments) == pytest.approx((row.seconds + .5) * 25, abs=2)
    assert [moment.hit['with'] for moment in moments if moment.hit] == [
        'hand_front', 'hand_back']
    window.ask_film()
    assert window.popup.ids.field.text == 'jab_cross'


def test_a_move_is_broken(window):
    window.row = ['jab', 'cross', 'Nothing', 'Nothing']
    window.in_row = True
    (window.document.folder / 'cross.json').write_text('{')
    window.play()
    assert not window.playing and 'cross.json is broken' in window.message


@pytest.mark.parametrize('window', [RIGBY], indirect=True)
def test_from_rigby(window):
    window.row = ['jab', 'slash', 'Nothing', 'Nothing']
    window.in_row = True
    window.play()
    swords = []
    for _ in range(50):
        window.tick(1 / FPS)
        swords.append('sword/default/sword' in window.shown())
    assert not swords[0] and swords[-1]
