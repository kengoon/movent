"""Shows all widgets in one window: python -m widgets"""
import math
import os

os.environ.setdefault('KIVY_NO_ARGS', '1')

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Line
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from widgets import (
    ICONS, LINE, Dialog, FileDialog, Item, Viewport, frame, menu_bar, theme)

KV = '''
#:import theme widgets.base.theme
<Demo>:
    orientation: 'vertical'
    TitleBar:
        FlatButton:
            icon: 'folder'
            text: 'Open...'
            on_release: root.ask_file()
        FlatButton:
            icon: 'undo'
            kind: 'quiet'
            tip: 'An icon with a tip'
        IconToggle:
            icon: 'loop'
            kind: 'quiet'
            tip: 'It stays down'
        Widget
        ColorsButton
        FlatButton:
            icon: 'save'
            text: 'Save'
            kind: 'primary'
            on_release: root.ask()
        FlatButton:
            icon: 'send'
            text: 'Send'
            kind: 'good'
    BoxLayout:
        Bar:
            size_hint_x: None
            width: dp(190)
            line: 'right'
            ItemList:
                id: icons
                on_change: status.text = args[1]
        Wave:
            id: wave
        Bar:
            size_hint_x: None
            width: dp(260)
            orientation: 'vertical'
            padding: dp(8)
            spacing: dp(4)
            line: 'left'
            Section:
                title: 'Numbers'
                ValueBar:
                    id: height
                    text: 'Height'
                    value: 60
                    max: 120
                ValueBar:
                    text: 'Turn'
                    unit: ' deg'
                    min: -90
                    max: 90
                    value: 25
                TextField:
                    value: '1.00'
                    on_change: self.value = args[1]
            Section:
                title: 'Choose'
                Select:
                    options: ['Red', 'Green', 'Blue']
                    value: 'Red'
                Choice:
                    options: ['Light', 'Hard', 'Very hard']
                    value: 'Hard'
                SwitchRow:
                    text: 'Show the grid'
                    active: True
                    on_change: wave.grid = 50 if args[1] else 100000
                Words:
                    text: 'A text that goes into the next line if there is not enough room.'
            Widget
    Timeline:
        id: timeline
        size_hint_y: None
        height: dp(86)
        length: 2
        keys: [0, .5, 1.2, 2]
        span: [.6, .9]
        span_text: 'range'
        on_seek: self.time = args[1]
        on_key: root.move_key(*args[1:])
        on_span: root.move_span(*args[1:])
    Bar:
        size_hint_y: None
        height: dp(24)
        padding: dp(12), 0
        line: 'top'
        Caption:
            id: status
            text: 'Click an icon on the left to see its name.'
'''


class Wave(Viewport):
    height_of_wave = 60

    def draw_world(self):
        Color(*theme.ACCENT)
        Line(points=[n for x in range(-200, 201, 4) for n in self.to_screen(
            x, 100 + self.height_of_wave * math.sin(x / 40))], width=dp(1.5))


class Demo(BoxLayout):
    def on_kv_post(self, _):
        self.ids.icons.items = [{'text': name, 'icon': name}
                                for name in sorted(ICONS)]
        self.ids.height.bind(value=self.change)

    def change(self, _, value):
        self.ids.wave.height_of_wave = value
        self.ids.wave.redraw()

    def move_key(self, i, time):
        self.ids.timeline.keys[i] = min(time, 2)
        self.ids.timeline.time = min(time, 2)

    def move_span(self, which, time):
        span = list(self.ids.timeline.span)
        span[which] = min(time, 2)
        self.ids.timeline.span = sorted(span)

    def ask(self):
        Dialog(['Save', "Don't save", 'Go back'], title='Not saved yet',
               text='Do you want to save it?').open()

    def ask_file(self):
        FileDialog(lambda path: setattr(self.ids.status, 'text', path),
                   endings=['.png', '.jpg'], title='Choose a picture').open()


class DemoApp(App):
    title = 'Widgets'

    def build(self):
        Window.size = 1100, 680
        theme.choose('system')
        Window.clearcolor = theme.BACK
        Builder.load_string(KV)
        return Demo()

    def on_start(self):
        frame.begin()       # On a Mac, our bar is the title bar
        menu_bar('Widgets', {
            'File': [Item('Choose a Picture...', self.root.ask_file),
                     LINE,
                     Item('Save...', self.root.ask)]})


if __name__ == '__main__':
    DemoApp().run()
