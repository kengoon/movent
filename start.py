"""The command "movent", and the start of the installed app"""
import os
import pathlib
import sys

HERE = str(pathlib.Path(__file__).resolve().parent)


def app():
    """The class of the program. Kivy opens its window when it is loaded."""
    # The options are for Movent, and not for Kivy
    os.environ.setdefault('KIVY_NO_ARGS', '1')
    if HERE not in sys.path:
        sys.path.insert(0, HERE)    # The files of Movent find each other
    import places
    places.prepare()
    from editor import EditorApp
    return EditorApp


def main():
    """movent [folder of a character] [name of a move]"""
    app()(*sys.argv[1:3]).run()


if __name__ == '__main__':
    main()
