"""Asks where the files of a character are, if they aren't in the usual places"""
import pathlib

from kivy.clock import Clock

import character
from widgets import Dialog, FileDialog

# The question, what it is for, and the endings of the files. No endings: it is
# a folder.
QUESTIONS = {
    'bones': ('Where is the file with his bones?',
              'It is a .json file, for example ninja.json.', ('.json',)),
    'moves': ('Where are his moves?',
              'Go into the folder that has one .json file for each move, for '
              'example kick.json. "Save" writes them there.', ()),
    'atlas': ('Where is his atlas?',
              'It is the .atlas file that says where the parts of his body are '
              'in the picture.', ('.atlas',))}


class Finder:
    """
    Finds a character. It looks in the usual places first, and asks only for
    what isn't there.

    done: is called with the path of the character
    problem: is called with a text, if it can't be opened
    pick: if the game has several characters, it asks which one
    """
    def __init__(self, path, done, problem, pick=False):
        self.folder = pathlib.Path(path).expanduser().resolve()
        self.path, self.done, self.problem = self.folder, done, problem
        self.dialog = None
        if self.folder.is_file():
            self.folder = self.folder.parent
        several = pick and character.bodies(self.path)[1:]
        if several:
            self.folder = several[0].parent
            self.ask('bones', 'There are several characters in this game. '
                     'Which one do you want?')
        else:
            self.look()

    def look(self):
        try:
            character.find(self.path)
        except character.Missing as missing:
            if missing.file:
                self.path = missing.file
            self.ask(missing.what, {
                'bones': f'I looked in {self.folder.name}, and there is no '
                         'character in the usual place.',
                'moves': f'I found {self.path.name}, but not his moves.',
                'atlas': f'I found {self.path.name}, but not his atlas.'
            }[missing.what])
        except (OSError, ValueError) as error:
            self.problem(str(error))
        else:
            self.done(self.path)

    def ask(self, what, why):
        title, hint, endings = QUESTIONS[what]

        def answer(button, _):
            if button == 'Show it...':
                self.dialog = FileDialog(
                    lambda path: self.check(what, pathlib.Path(path)),
                    endings=endings, path=self.folder, title=title,
                    icon='bone' if what == 'bones' else 'picture')
                # This one has to be closed first
                Clock.schedule_once(lambda _: self.dialog.open())
        self.dialog = Dialog(['Show it...', 'Go back'], answer, title=title,
                             text=f'{why}\n\n{hint}')
        self.dialog.open()

    def check(self, what, path):
        """Is this the right one? If not, it asks again."""
        path = path.resolve()
        try:
            if what == 'bones':
                character.check_bones(path)
                self.path = path
            elif what == 'moves':
                character.check_moves(path)
                character.tell(self.path, what, path)
            else:
                character.check_atlas(self.path, path)
                character.tell(self.path, what, path)
        except (OSError, ValueError, KeyError) as error:
            self.ask(what, f'{error}.')
            return
        self.folder = path if path.is_dir() else path.parent
        self.look()
