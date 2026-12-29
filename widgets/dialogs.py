"""Small windows that ask something, or let you choose a file."""
import pathlib

from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty, ListProperty, ObjectProperty, StringProperty)
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

from .buttons import FlatButton
from .fields import TextField       # Used in the kv
from .panels import ItemList, Words
from .theme import theme

Builder.load_string('''
#:import theme widgets.base.theme
<DialogBase>:
    size_hint: None, None
    auto_dismiss: False
    background: ''
    background_color: 0, 0, 0, 0
    overlay_color: 0, 0, 0, .55
    canvas:
        Color:
            rgba: theme.PANEL
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]
        Color:
            rgba: theme.HOVER
        Line:
            rounded_rectangle: (*self.pos, *self.size, dp(10))
            width: dp(.6)

<Dialog>:
    width: dp(460)
    height: content.minimum_height
    BoxLayout:
        id: content
        orientation: 'vertical'
        padding: dp(22), dp(20)
        spacing: dp(14)
        Words:
            text: root.title
            font_size: '16sp'
            bold: True
            tone: 'TEXT'
        Words:
            text: root.text
            markup: root.markup
            font_size: '13sp'
            line_height: 1.2
        TextField:
            id: field
            on_change: self.value = args[1]
            on_text_validate: root.answer(root.answers[0])
        BoxLayout:
            id: buttons
            size_hint_y: None
            height: dp(32)
            spacing: dp(8)

<FileDialog>:
    size: dp(640), dp(500)
    BoxLayout:
        orientation: 'vertical'
        padding: dp(22), dp(20)
        spacing: dp(12)
        Words:
            text: root.title
            font_size: '16sp'
            bold: True
            tone: 'TEXT'
        BoxLayout:
            size_hint_y: None
            height: dp(28)
            spacing: dp(6)
            FlatButton:
                icon: 'up'
                tip: 'To the folder above'
                on_release: root.go(root.up())
            FlatButton:
                icon: 'home'
                text: 'Home'
                on_release: root.go('~')
            FlatButton:
                text: 'Desktop'
                on_release: root.go('~/Desktop')
            FlatButton:
                text: 'Downloads'
                on_release: root.go('~/Downloads')
            Widget
        Words:
            text: root.path
            shorten: True
            shorten_from: 'left'
            tone: 'ACCENT'
        ItemList:
            id: files
            on_change: root.click(args[1])
            canvas.before:
                Color:
                    rgba: theme.BACK
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(6)]
        Words:
            text: root.problem
            tone: 'WARNING'
        BoxLayout:
            size_hint_y: None
            height: dp(32)
            spacing: dp(8)
            Widget
            FlatButton:
                text: 'Go back'
                height: dp(32)
                on_release: root.dismiss()
            FlatButton:
                text: 'Open this folder' if root.folders else 'Open'
                kind: 'primary'
                height: dp(32)
                disabled: not root.folders and not files.value
                on_release: root.take()
'''.replace('widgets.', f'{__package__}.'))


class DialogBase(ModalView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._anim_duration = .08


class Dialog(DialogBase):
    """
    Asks something:

        Dialog(['Save', 'Go back'], done, title='Not saved yet',
               text='Do you want to save it?').open()

    The first answer is the blue button. **done** is called with the answer,
    and with the text of the field if **with_field** is True. If it returns a
    text, the dialog stays open and shows it.
    """
    title = StringProperty()
    text = StringProperty()
    answers = ListProperty()
    with_field = BooleanProperty(False)
    markup = BooleanProperty(False)

    def __init__(self, answers, done=None, field='', **kwargs):
        super().__init__(answers=answers, **kwargs)
        self.done = done
        self.ids.field.value = field
        if not self.with_field:
            self.ids.content.remove_widget(self.ids.field.__self__)
        else:
            Clock.schedule_once(self.start_writing, .15)
        buttons = self.ids.buttons
        buttons.add_widget(Widget())     # They are on the right
        for text in reversed(answers):
            button = FlatButton(
                text=text, kind='primary' if text == answers[0] else 'normal',
                height=dp(32))
            button.bind(on_release=lambda _, text=text: self.answer(text))
            buttons.add_widget(button)

    def start_writing(self, _):
        self.ids.field.focus = True
        self.ids.field.select_all()

    def answer(self, answer):
        problem = self.done and self.done(
            answer, self.ids.field.text.strip() if self.with_field else '')
        if problem:
            self.text = problem
            if self.with_field:
                Clock.schedule_once(self.start_writing, .05)
        else:
            self.dismiss()


class FileDialog(DialogBase):
    """
    Lets you choose a file with one of these **endings**, such as '.png', or a
    folder if there are none. Then **done** is called with its path. **icon** is
    the one next to the files.
    """
    title = StringProperty()
    path = StringProperty()
    problem = StringProperty()
    folders = BooleanProperty(True)
    icon = StringProperty('picture')

    def __init__(self, done, endings=(), path='~', **kwargs):
        self.endings = {ending.lower() for ending in endings}
        super().__init__(folders=not endings, **kwargs)
        self.done = done
        self.go(path)

    def up(self):
        return pathlib.Path(self.path).parent

    def go(self, path):
        path = pathlib.Path(path).expanduser()
        try:
            inside = sorted(path.iterdir(), key=lambda one: one.name.lower())
            folders = [one.name for one in inside if one.is_dir()
                       and not one.name.startswith('.')]
            files = [one.name for one in inside
                     if one.suffix.lower() in self.endings
                     and not one.name.startswith('.')]
        except OSError as error:
            self.problem = f'It can not be opened: {error.strerror}'
            return
        self.path, self.problem = str(path), ''
        self.inside = set(folders)
        self.ids.files.value = ''
        self.ids.files.items = [
            {'text': name, 'icon': 'folder'} for name in folders] + [
            {'text': name, 'icon': self.icon} for name in files]
        self.ids.files.scroll_y = 1

    def click(self, name):
        if name in self.inside:
            self.go(pathlib.Path(self.path) / name)

    def take(self):
        chosen = pathlib.Path(self.path)
        if not self.folders:
            chosen /= self.ids.files.value
        self.dismiss()
        self.done(str(chosen))
