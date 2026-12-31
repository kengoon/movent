"""Tries the finished app, for GitHub: it opens the example, plays a move, saves
it as a GIF, and writes into the folder MOVENT_TRY what happened."""
import json
import os
import pathlib
import time
import traceback

from places import GAMES, OWN

PLACE = pathlib.Path(os.environ['MOVENT_TRY'])


def window():
    """What is in the window. It is drawn again, because on Windows nothing is
    left of the last picture."""
    from kivy.core.window import Window
    from kivy.graphics.opengl import (
        GL_RGBA, GL_UNSIGNED_BYTE, glFinish, glReadPixels)
    from PIL import Image
    Window.dispatch('on_draw')
    glFinish()
    w, h = (int(side) for side in Window.size)
    picture = Image.frombytes('RGBA', (w, h), bytes(
        glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE)))
    return picture.convert('RGB').transpose(Image.FLIP_TOP_BOTTOM)


def story(app):
    """One yield is one frame"""
    began = time.monotonic()
    while not app.editor:
        assert time.monotonic() - began < 60, 'The example did not open'
        yield
    began = float(os.environ['MOVENT_BEGAN'])
    print(f'The editor is there after {time.time() - began:.1f} seconds')
    # The sound of a computer can hang, but Movent must not wait for it
    assert time.time() - began < 25, 'It took too long'
    editor = app.editor
    editor.choose('jab')
    editor.play()
    times = set()       # On a slow computer, it starts again soon
    for _ in range(20):
        yield
        times.add(editor.time)
    assert len(times) > 3, f'The move does not play: {times}'
    editor.stop()
    editor.document.set_picture(0, 'hand_front', 'open')
    editor.save()
    yield
    saved = (GAMES / 'fighter_game/moves/jab.json').read_text('utf-8')
    assert 'open_hand_front' in saved, 'The move was not saved'
    assert (OWN / 'recent.json').is_file()
    if os.environ.get('KIVY_GL_BACKEND') != 'mock':     # It draws nothing
        import film
        yield from film.Film(editor, PLACE / 'jab.gif').make()
        assert (PLACE / 'jab.gif').stat().st_size > 10_000
        yield
        picture = window()
        picture.save(PLACE / 'window.png')
        # A black window has one color
        colors = len(picture.getcolors(1 << 24))
        assert colors > 200, f'The window has only {colors} colors'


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
