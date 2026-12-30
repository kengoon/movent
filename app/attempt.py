"""Tries the finished app, for GitHub: it opens the example, plays a move, saves
it as a GIF, and writes into the folder MOVENT_TRY what happened."""
import json
import os
import pathlib
import time
import traceback

from places import GAMES, OWN

PLACE = pathlib.Path(os.environ['MOVENT_TRY'])


def story(app):
    """One yield is one frame"""
    began = time.monotonic()
    while not app.editor:
        assert time.monotonic() - began < 60, 'The example did not open'
        yield
    editor = app.editor
    editor.choose('jab')
    editor.play()
    for _ in range(20):
        yield
    assert editor.time > 0, 'The move does not play'
    editor.stop()
    editor.document.set_picture(0, 'hand_front', 'open')
    editor.save()
    yield
    saved = (GAMES / 'fighter_game/moves/jab.json').read_text('utf-8')
    assert 'open_hand_front' in saved, 'The move was not saved'
    assert (OWN / 'recent.json').is_file()
    if os.environ.get('KIVY_GL_BACKEND') != 'mock':     # It draws nothing
        from kivy.core.window import Window
        import film
        yield from film.Film(editor, PLACE / 'jab.gif').make()
        assert (PLACE / 'jab.gif').stat().st_size > 10_000
        yield
        Window.screenshot(str(PLACE / 'window.png'))


def start(App):
    from kivy.clock import Clock
    PLACE.mkdir(parents=True, exist_ok=True)
    result = {'ok': False, 'error': 'It stopped too early'}
    app = App(str(GAMES / 'fighter_game'), 'kick')

    def step(_):
        try:
            next(steps)
        except StopIteration:
            result.update(ok=True, error='')
        except Exception:
            result['error'] = traceback.format_exc()
        else:
            return
        app.stop()
        return False
    steps = story(app)
    Clock.schedule_interval(step, 0)
    try:
        app.run()
    finally:
        (PLACE / 'result.json').write_text(json.dumps(result), 'utf-8')
