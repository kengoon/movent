import os
import pathlib
import sys

import pytest

os.environ.setdefault('KIVY_NO_ARGS', '1')
os.environ.setdefault('KIVY_NO_FILELOG', '1')
HERE = pathlib.Path(__file__).parent
sys.path[:0] = [str(HERE.parent), str(HERE)]


@pytest.fixture(autouse=True)
def own_places(tmp_path_factory, monkeypatch):
    """The tests never touch what the editor remembers for you"""
    import character
    import drafts
    monkeypatch.setattr(drafts, 'FOLDER',
                        tmp_path_factory.mktemp('drafts') / 'drafts')
    monkeypatch.setattr(character, 'PLACES',
                        tmp_path_factory.mktemp('places') / 'places.json')
    # No noise while they run. test_film.py looks at what would be heard.
    import hearing
    monkeypatch.setattr(hearing.Hearing, 'play', lambda self, hit: None)
    yield
    # A dialog that is still open would cover the widgets of the next test
    from kivy.core.window import Window
    from kivy.uix.modalview import ModalView
    for child in Window.children[:]:
        if isinstance(child, ModalView):
            Window.remove_widget(child)
