"""Movent, the pose editor for KivEnt. Make moves with the mouse, or watch those
of Rigby2D and say when they hit.

    python editor.py [folder of a character] [name of a move]
"""
import copy
import math
import os
import pathlib
import subprocess
import sys
import threading
import time
import traceback

from kivy.config import Config

# First a small window without a title bar. See Splash.
Config.set('graphics', 'borderless', 1)
Config.set('graphics', 'width', 560)
Config.set('graphics', 'height', 320)
# open_window sets the real ones. Kivy warns if one of them is still 0.
Config.set('graphics', 'minimum_width', 1)
Config.set('graphics', 'minimum_height', 1)
ICON = str(pathlib.Path(__file__).resolve().parent / 'icon/movent.png')
Config.set('kivy', 'window_icon', ICON)
# Smooth lines
Config.set('graphics', 'multisamples', 4)
Config.set('input', 'mouse', 'mouse,disable_multitouch')
# Escape is only for the small windows
Config.set('kivy', 'exit_on_escape', 0)

from kivy.app import App
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty, StringProperty)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.modalview import ModalView
from kivy.utils import escape_markup

import behind
import character
import drafts
import editing
import film
import hearing
import send
import settings
import partner
import pictures
import programs
from areas import label, usual
from asking import Finder
from places import GAMES
from playing import Playing, Row, report
from splash import KickSplash
from stage import Stage     # Used in the kv
from widgets import (
    HELP, LINE, Caption, Card, ColorsButton, Dialog, FileDialog, FlatButton,
    Item, Select, mac, menu_bar, open_window, theme)

SIZE, LEAST = (1280, 800), (1100, 640)      # Of the window

LIMBS = {'Nothing': None, 'Front hand': 'hand_front', 'Back hand': 'hand_back',
         'Front foot': 'foot_front', 'Back foot': 'foot_back',
         'Sword': 'sword'}
SPEED_NAMES = {'Even': None, 'Slow start': 'slow_start',
               'Slow end': 'slow_end', 'Explode': 'explode'}
SPEED_TEXTS = {
    'Even': 'The same speed all the way.',
    'Slow start': 'Slow first, then faster. Good for lifting a leg.',
    'Slow end': 'Fast first, then slower. Good for coming back.',
    'Explode': 'Almost still, then very fast. Good for a kick or a punch.'}
POWERS = {'Light': .35, 'Hard': .75, 'Very hard': 1}
# What to do with a photo or a video. The first step is only for a video.
STEPS = [
    'Find the moment: drag "Video starts at" to where the move begins. '
    'The arrows go one picture back or forward.',
    'Drag the picture, and scroll to make it bigger, until the person is as '
    'big as the fighter. Does the person look to the left? Click the mirror '
    'on the right.',
    'Drag the dots onto the person: first the hips, then the feet, the hands '
    'and the head.',
    'Click "A bit later" and drag the dots onto the person again. Do this '
    'until the move is over.',
    'Press the space bar to watch it. Go to the moment when it hits, and '
    'choose the hand or foot next to "Hits with". Then click "Save".']
FIND, FIT, COPY, GO_ON, WATCH = range(5)
# The kinds of characters, as they are explained at the start
KINDS = {
    'game': ('Your game', 'game', 'ACCENT',
             'Make and change moves here. "Save" puts them straight into the '
             'game.'),
    'rigby': ('From Rigby2D', 'bone', 'WARNING',
              'Watch the moves you made in Rigby2D, say when they hit, and '
              'send them to the game.')}
NOTHING = 'Nothing'
SPEEDS = {'Normal': 1, 'Half': .5, 'Slow': .2}
HELP_GAME = """\
[b]Make a move[/b]
1. Click [b]+[/b] next to Moves, and write a name.
2. Click on a time in the timeline.
3. Drag the dots of the fighter. That makes a pose.
4. Press the space bar to watch it.
5. Too even? Choose [b]Explode[/b] for the way to the kick.
6. Does it hit? Choose with what under [b]The hit[/b].
7. Does it reach? Turn on [b]Someone to hit[/b].
8. Click [b]Save[/b], and start the game again.

Blue dots are his front side, orange dots his back side.
Turn on [b]Touch areas[/b] on the left to say where he can be hit.

[b]Keys[/b]
Space: play and stop
Left, right: pose before, next pose
Shift and click: choose several poses. Cmd or Ctrl with A: all. Esc: one
Comma, period: one picture back or forward
Delete: delete the pose
Plus, minus or the mouse wheel: bigger, smaller. 0: everything
Cmd or Ctrl with Z: undo, S: save, C and V: copy and paste a pose"""
HELP_RIGBY = """\
[b]Send a move to your game[/b]
1. Choose the move on the left. You change its poses in Rigby2D.
2. Click in the timeline on the moment when it hits.
3. Choose the hand or the foot under [b]The hit[/b].
4. Click [b]Save[/b].
5. Click [b]Send to the game...[/b], and start the game again.

If you export again in Rigby2D, you see it here by itself.

[b]Keys[/b]
Space: play and stop
Left, right: a bit back or forward
Plus, minus or the mouse wheel: bigger, smaller. 0: everything
Cmd or Ctrl with Z: undo, S: save"""

Builder.load_string('''
#:import theme widgets.base.theme

<Start>:
    canvas.before:
        Color:
            rgb: theme.BACK[:3]
        Rectangle:
            pos: self.pos
            size: self.size
    ScrollView:
        BoxLayout:
            id: column
            orientation: 'vertical'
            size_hint_y: None
            height: self.minimum_height
            padding: max(dp(20), (self.width - dp(720)) / 2), max(dp(30), root.height * .14), max(dp(20), (self.width - dp(720)) / 2), dp(30)
            spacing: dp(12)
            Words:
                text: 'Movent'
                font_size: '26sp'
                bold: True
                tone: 'TEXT'
            Words:
                text: 'Which character do you want to open?'
                font_size: '14sp'
            Widget:
                size_hint_y: None
                height: dp(8)
            BoxLayout:
                id: found
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(10)
            Words:
                text: root.message
                tone: 'WARNING'
                font_size: '13sp'
            FlatButton:
                icon: 'folder'
                text: 'My character is not in the list...'
                on_release: root.ask_folder()
    TitleBar:
        pos_hint: {'top': 1}
        tone: 'BACK'
        line: ''
        Widget:
        ColorsButton:
            on_change: app.save_colors(args[1])

<Editor>:
    orientation: 'vertical'
    TitleBar:
        FlatButton:
            icon: 'left'
            text: 'Characters'
            kind: 'quiet'
            tip: 'Open another character'
            on_release: root.change_character()
        Caption:
            text: root.heading
            markup: True
            font_size: '13sp'
        FlatButton:
            icon: 'undo'
            kind: 'quiet'
            tip: 'Undo (Cmd Z)'
            on_release: root.undo()
        FlatButton:
            icon: 'redo'
            kind: 'quiet'
            tip: 'Redo (Cmd Shift Z)'
            on_release: root.redo()
        ColorsButton:
            on_change: app.save_colors(args[1])
        FlatButton:
            icon: 'help'
            kind: 'quiet'
            tip: 'How does it work?'
            on_release: root.help()
        FlatButton:
            icon: 'save'
            text: 'Save'
            kind: 'primary'
            tip: 'Save this move (Cmd S)'
            on_release: root.save()
        FlatButton:
            id: send_button
            icon: 'send'
            text: 'Send to the game...'
            kind: 'good'
            tip: 'Put this move into your game'
            on_release: root.ask_send()
    BoxLayout:
        Bar:
            size_hint_x: None
            width: dp(200)
            orientation: 'vertical'
            line: 'right'
            BoxLayout:
                size_hint_y: None
                height: dp(38)
                padding: dp(12), dp(5), dp(8), dp(5)
                spacing: dp(2)
                Caption:
                    text: 'Moves'
                    bold: True
                    tone: 'TEXT'
                    font_size: '13sp'
                FlatButton:
                    id: rename_button
                    icon: 'pencil'
                    kind: 'quiet'
                    tip: 'Give this move another name'
                    on_release: root.ask_rename()
                FlatButton:
                    id: delete_button
                    icon: 'trash'
                    kind: 'quiet'
                    tip: 'Delete this move'
                    on_release: root.ask_delete()
                FlatButton:
                    id: copy_button
                    icon: 'copy'
                    kind: 'quiet'
                    tip: 'Copy this move with a new name'
                    on_release: root.ask_new(copy=True)
                FlatButton:
                    id: new_button
                    icon: 'plus'
                    kind: 'quiet'
                    tip: 'Make a new move'
                    on_release: root.ask_new()
            ItemList:
                id: moves
                icon: 'move'
                on_change: root.choose(args[1])
            BoxLayout:
                id: area_title
                size_hint_y: None
                height: dp(38)
                padding: dp(12), dp(5), dp(8), dp(5)
                spacing: dp(2)
                SwitchRow:
                    text: 'Touch areas'
                    tip: 'Show and change where he can be hit'
                    active: root.shows_areas
                    on_change: root.shows_areas = args[1]
                FlatButton:
                    icon: 'trash'
                    kind: 'quiet'
                    width: self.fit if root.shows_areas else 0
                    opacity: 1 if root.shows_areas else 0
                    disabled: not root.shows_areas
                    tip: 'Delete the chosen touch area'
                    on_release: root.delete_area()
                FlatButton:
                    icon: 'plus'
                    kind: 'quiet'
                    width: self.fit if root.shows_areas else 0
                    opacity: 1 if root.shows_areas else 0
                    disabled: not root.shows_areas
                    tip: 'Make a new touch area'
                    on_release: root.ask_area()
            ItemList:
                id: areas
                size_hint_y: .8 if root.shows_areas else None
                height: dp(100) if root.shows_areas else 0
                opacity: 1 if root.shows_areas else 0
                disabled: not root.shows_areas
                icon: 'target'
                on_change: root.select_area(args[1])
        BoxLayout:
            orientation: 'vertical'
            Bar:
                size_hint_y: None
                height: max(dp(46), guide.texture_size[1] + dp(18)) if root.has_picture else 0
                opacity: 1 if root.has_picture else 0
                disabled: not root.has_picture
                padding: dp(12), dp(8)
                spacing: dp(6)
                tone: 'RAISED'
                line: 'bottom'
                Label:
                    id: guide
                    text: root.guide
                    markup: True
                    text_size: self.width, None
                    font_name: theme.FONT
                    font_size: '12sp'
                    line_height: 1.15
                    color: theme.TEXT
                FlatButton:
                    text: 'A bit later'
                    icon: 'right'
                    width: self.fit if root.step == 3 else 0
                    opacity: 1 if root.step == 3 else 0
                    disabled: root.step != 3
                    on_release: root.step_picture(2)
                FlatButton:
                    text: 'Back'
                    disabled: root.step <= (0 if root.has_video else 1)
                    on_release: root.go_to_step(root.step - 1)
                FlatButton:
                    text: 'Next step'
                    kind: 'primary'
                    disabled: root.step >= 4
                    on_release: root.go_to_step(root.step + 1)
            FloatLayout:
                Stage:
                    id: stage
                    editor: root
                    size_hint: None, None
                    pos: self.parent.pos
                    size: self.parent.size
                BoxLayout:
                    size_hint: None, None
                    size: self.minimum_size
                    pos: self.parent.right - self.width - dp(10), self.parent.y + dp(10)
                    spacing: dp(4)
                    FlatButton:
                        icon: 'minus'
                        tip: 'Smaller (-)'
                        disabled: stage.closer <= 1
                        on_release: root.zoom_out()
                    FlatButton:
                        text: f'{stage.closer * 100:.0f} %'
                        tip: 'Show everything (0)'
                        size_hint_x: None
                        disabled: stage.closer <= 1
                        on_release: stage.show_all()
                    FlatButton:
                        icon: 'plus'
                        tip: 'Bigger (+), or turn the mouse wheel'
                        disabled: stage.closer >= 8
                        on_release: root.zoom_in()
        Bar:
            size_hint_x: None
            width: dp(272)
            line: 'left'
            padding: dp(1), 0, 0, 0
            ScrollView:
                id: settings
                bar_width: dp(4)
                bar_color: theme.FAINT
                scroll_type: ['bars']
                do_scroll_x: False
                BoxLayout:
                    orientation: 'vertical'
                    size_hint_y: None
                    height: self.minimum_height
                    padding: dp(8)
                    spacing: dp(2)
                    Section:
                        title: 'The start of the video'
                        shown: root.can_edit and root.has_video
                        opened: root.step == 0
                        ValueBar:
                            id: start
                            text: 'Video starts at'
                            unit: ' s'
                            max: 1
                            step: 0
                            digits: 2
                            begin: root.begin_picture
                            on_change: root.turn('start', args[1])
                        BoxLayout:
                            size_hint_y: None
                            height: dp(28)
                            spacing: dp(6)
                            FlatButton:
                                icon: 'left'
                                size_hint_x: 1
                                tip: 'One picture back'
                                on_release: root.move_start(-1)
                            FlatButton:
                                icon: 'right'
                                size_hint_x: 1
                                tip: 'One picture forward'
                                on_release: root.move_start(1)
                    Section:
                        title: 'Fit the picture'
                        shown: root.can_edit and root.has_picture
                        opened: root.step == 1
                        SwitchRow:
                            text: 'Move the picture'
                            tip: 'Drag it, and scroll to make it bigger'
                            active: root.moving_picture
                            on_change: root.moving_picture = args[1]
                        BoxLayout:
                            size_hint_y: None
                            height: dp(28)
                            spacing: dp(6)
                            FlatButton:
                                icon: 'minus'
                                size_hint_x: 1
                                tip: 'Smaller'
                                on_release: root.zoom_picture(1 / 1.05)
                            FlatButton:
                                icon: 'plus'
                                size_hint_x: 1
                                tip: 'Bigger'
                                on_release: root.zoom_picture(1.05)
                            FlatButton:
                                icon: 'mirror'
                                size_hint_x: 1
                                tip: 'Mirror: left and right change places'
                                on_release: root.mirror_picture()
                            FlatButton:
                                icon: 'trash'
                                size_hint_x: 1
                                tip: 'Take the picture away'
                                on_release: root.remove_picture()
                        ValueBar:
                            id: fighter
                            text: 'Strength of the fighter'
                            max: 1
                            step: .05
                            digits: 2
                            begin: root.begin_picture
                            on_change: root.turn('fighter', args[1])
                    Section:
                        title: f'These {len(root.chosen)} poses' if root.chosen else 'This pose'
                        shown: root.has_dots
                        SwitchRow:
                            text: 'Change all poses at once'
                            tip: 'Or click some poses in the timeline with Shift'
                            active: root.has_all
                            on_change: root.choose_all() if args[1] else root.choose_one()
                        ValueBar:
                            id: shoulders
                            text: 'Turn the shoulders'
                            min: -90
                            max: 90
                            begin: root.begin_change
                            on_change: root.turn('shoulders', args[1])
                        ValueBar:
                            id: hips
                            text: 'Turn the hips'
                            min: -90
                            max: 90
                            begin: root.begin_change
                            on_change: root.turn('hips', args[1])
                        ValueBar:
                            id: travel
                            text: 'Goes forward'
                            unit: ' px/s'
                            min: -400
                            max: 400
                            step: 5
                            begin: root.begin_change
                            on_change: root.turn('travel', args[1])
                        SwitchRow:
                            text: 'Feet stay on their place'
                            tip: 'Turn it off for a jump'
                            active: root.feet
                            on_change: root.feet = args[1]
                        FlatButton:
                            text: 'Swap front and back'
                            icon: 'swap'
                            size_hint_x: 1
                            tip: 'Only this pose: the front leg does what the back leg did'
                            on_release: root.swap_pose()
                    Section:
                        title: 'Pictures'
                        shown: root.has_dots
                        opened: False
                        BoxLayout:
                            id: pictures
                            orientation: 'vertical'
                            size_hint_y: None
                            height: self.minimum_height
                            spacing: dp(6)
                        Words:
                            text: 'From this pose to the next one. For the whole move, choose all poses first.' if root.has_choices else 'For example, an open hand instead of a fist.'
                        BoxLayout:
                            orientation: 'vertical'
                            size_hint_y: None
                            height: self.minimum_height if root.look else 0
                            opacity: 1 if root.look else 0
                            disabled: not root.look
                            spacing: dp(6)
                            ValueBar:
                                id: look_wide
                                text: 'How long'
                                unit: ' px'
                                min: 4
                                max: 200
                                height: dp(theme.HEIGHT) if root.look else 0
                                begin: root.begin_look
                                on_change: root.turn_look(wide=args[1])
                            ValueBar:
                                id: look_x
                                text: 'Along the bone'
                                unit: ' px'
                                min: -60
                                max: 60
                                step: .5
                                digits: 1
                                height: dp(theme.HEIGHT) if root.look else 0
                                begin: root.begin_look
                                on_change: root.turn_look(x=args[1])
                            ValueBar:
                                id: look_y
                                text: 'To the side'
                                unit: ' px'
                                min: -60
                                max: 60
                                step: .5
                                digits: 1
                                height: dp(theme.HEIGHT) if root.look else 0
                                begin: root.begin_look
                                on_change: root.turn_look(y=args[1])
                            FlatButton:
                                text: 'Delete this picture...'
                                icon: 'trash'
                                size_hint_x: 1
                                height: dp(28) if root.look else 0
                                on_release: root.ask_delete_picture()
                        BoxLayout:
                            size_hint_y: None
                            height: dp(theme.HEIGHT)
                            Caption:
                                text: 'A new one for'
                                size_hint_x: .55
                            Select:
                                id: new_for
                        FlatButton:
                            text: 'Choose a picture...'
                            icon: 'picture'
                            size_hint_x: 1
                            tip: 'A PNG with a transparent background'
                            on_release: root.ask_new_picture()
                    Section:
                        title: 'The way to the next pose'
                        shown: root.has_dots
                        Choice:
                            id: way
                            options: root.ways
                            value: 'Even'
                            disabled: root.leg < 0
                            on_change: root.set_way(args[1])
                        Words:
                            text: 'This is the last pose. Go to one before it.' if root.leg < 0 else root.way_texts.get(way.value, '')
                    Section:
                        title: 'The hit'
                        BoxLayout:
                            size_hint_y: None
                            height: dp(28)
                            Caption:
                                text: 'Hits with'
                                size_hint_x: .55
                            Select:
                                id: limb
                                options: root.limbs
                                on_change: root.set_hit()
                        Choice:
                            id: power
                            options: root.powers
                            value: 'Hard'
                            disabled: limb.value == 'Nothing'
                            on_change: root.set_hit()
                        Words:
                            text: 'Go to the moment when it hits, and choose the hand or the foot.' if limb.value == 'Nothing' else 'It hits in the red part of the timeline. Drag its two ends.'
                        SwitchRow:
                            text: 'Sound when it hits'
                            tip: 'You hear it while the move plays'
                            active: root.hears
                            on_change: root.hears = args[1]
                    Section:
                        title: 'Touch area: ' + root.area_label
                        shown: root.shows_areas and bool(root.area)
                        Words:
                            text: f'It is on the bone {root.area_bone}. Drag its two dots to make it longer, or its middle to move it.'
                        ValueBar:
                            id: radius
                            text: 'How thick'
                            min: 2
                            max: 80
                            begin: root.begin_area
                            on_change: root.turn('radius', args[1])
                    Section:
                        title: 'Touch areas'
                        shown: root.shows_areas and not root.area
                        Words:
                            text: 'There are none yet, so nothing can hit him.'
                        FlatButton:
                            text: 'Make the first ones'
                            icon: 'target'
                            size_hint_x: 1
                            on_release: root.first_areas()
                    Section:
                        title: 'Someone to hit'
                        SwitchRow:
                            text: 'Show another fighter'
                            active: root.has_partner
                            on_change: root.has_partner = args[1]
                        BoxLayout:
                            orientation: 'vertical'
                            size_hint_y: None
                            height: self.minimum_height if root.has_partner else 0
                            opacity: 1 if root.has_partner else 0
                            disabled: not root.has_partner
                            spacing: dp(6)
                            ValueBar:
                                id: far
                                text: 'How far away'
                                unit: ' px'
                                max: 400
                                height: dp(theme.HEIGHT) if root.has_partner else 0
                                on_change: root.set_far(args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.has_partner else 0
                                Caption:
                                    text: 'Their move'
                                    size_hint_x: .55
                                Select:
                                    id: does
                                    on_change: root.set_partner(does=args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.has_partner else 0
                                Caption:
                                    text: 'When hit'
                                    size_hint_x: .55
                                Select:
                                    id: hurt
                                    on_change: root.set_partner(hurt=args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.has_partner else 0
                                Caption:
                                    text: 'What counts'
                                    size_hint_x: .55
                                Select:
                                    id: where
                                    on_change: root.set_partner(where=args[1])
                            Words:
                                text: root.partner_text
                    Section:
                        title: 'Several moves in a row'
                        SwitchRow:
                            text: 'Play them in a row'
                            tip: 'For example: jab, cross, kick'
                            active: root.in_row
                            on_change: root.in_row = args[1]
                        BoxLayout:
                            orientation: 'vertical'
                            size_hint_y: None
                            height: self.minimum_height if root.in_row else 0
                            opacity: 1 if root.in_row else 0
                            disabled: not root.in_row
                            spacing: dp(6)
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.in_row else 0
                                opacity: 1 if root.in_row else 0
                                disabled: not (root.in_row)
                                Caption:
                                    text: 'First'
                                    size_hint_x: .55
                                Select:
                                    options: root.row_options
                                    value: root.row[0]
                                    height: dp(theme.HEIGHT) if root.in_row else 0
                                    on_change: root.set_row(0, args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.in_row else 0
                                opacity: 1 if root.in_row else 0
                                disabled: not (root.in_row)
                                Caption:
                                    text: 'Then'
                                    size_hint_x: .55
                                Select:
                                    options: root.row_options + ['Nothing']
                                    value: root.row[1]
                                    height: dp(theme.HEIGHT) if root.in_row else 0
                                    on_change: root.set_row(1, args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.in_row and root.row[1] != 'Nothing' else 0
                                opacity: 1 if root.in_row and root.row[1] != 'Nothing' else 0
                                disabled: not (root.in_row and root.row[1] != 'Nothing')
                                Caption:
                                    text: 'Then'
                                    size_hint_x: .55
                                Select:
                                    options: root.row_options + ['Nothing']
                                    value: root.row[2]
                                    height: dp(theme.HEIGHT) if root.in_row and root.row[1] != 'Nothing' else 0
                                    on_change: root.set_row(2, args[1])
                            BoxLayout:
                                size_hint_y: None
                                height: dp(theme.HEIGHT) if root.in_row and root.row[1] != 'Nothing' and root.row[2] != 'Nothing' else 0
                                opacity: 1 if root.in_row and root.row[1] != 'Nothing' and root.row[2] != 'Nothing' else 0
                                disabled: not (root.in_row and root.row[1] != 'Nothing' and root.row[2] != 'Nothing')
                                Caption:
                                    text: 'Then'
                                    size_hint_x: .55
                                Select:
                                    options: root.row_options + ['Nothing']
                                    value: root.row[3]
                                    height: dp(theme.HEIGHT) if root.in_row and root.row[1] != 'Nothing' and root.row[2] != 'Nothing' else 0
                                    on_change: root.set_row(3, args[1])
                            SwitchRow:
                                text: 'Go on right after the hit'
                                tip: 'Or else, every move is played to its end'
                                active: root.soon
                                height: dp(28) if root.in_row else 0
                                on_change: root.set_soon(args[1])
                            Words:
                                text: root.row_text
                    Section:
                        title: 'The whole move'
                        shown: root.can_edit
                        BoxLayout:
                            size_hint_y: None
                            height: dp(28)
                            Caption:
                                text: 'Seconds'
                                size_hint_x: .55
                            TextField:
                                id: length
                                on_change: root.stretch(args[1])
                        SwitchRow:
                            id: loop
                            text: 'Starts again at the end'
                            tip: 'For a walk, for example'
                            on_change: root.set_loop(args[1])
                        FlatButton:
                            text: 'Fewer poses'
                            icon: 'less'
                            size_hint_x: 1
                            tip: 'The same move with fewer poses, so it is easier to change'
                            on_release: root.fewer()
                        FlatButton:
                            text: 'Swap front and back'
                            icon: 'swap'
                            size_hint_x: 1
                            tip: 'All poses: a kick with the back leg is one with the front leg'
                            on_release: root.swap_move()
                    Section:
                        title: 'Show'
                        shown: root.can_edit
                        BoxLayout:
                            orientation: 'vertical'
                            size_hint_y: None
                            height: dp(62) if root.can_edit else 0
                            spacing: dp(6)
                            SwitchRow:
                                text: 'The poses next to it'
                                active: root.ghosts
                                height: dp(28) if root.can_edit else 0
                                opacity: 1 if root.can_edit else 0
                                disabled: not root.can_edit
                                on_change: root.ghosts = args[1]
                            SwitchRow:
                                text: 'The sword in his hand'
                                active: root.has_sword
                                height: dp(28) if root.can_hold else 0
                                opacity: 1 if root.can_hold else 0
                                disabled: not root.can_hold
                                on_change: root.has_sword = args[1]
                    Section:
                        title: 'Clothes'
                        shown: not root.can_edit
                        Select:
                            options: root.skins
                            value: root.skin
                            on_change: root.skin = args[1]
                    Section:
                        title: 'Photo or video'
                        shown: root.can_edit
                        Words:
                            text: '' if root.has_picture else 'Put a photo or a video behind the fighter, and copy the move from it.'
                            height: 0 if root.has_picture else self.texture_size[1]
                        FlatButton:
                            icon: 'picture'
                            text: 'Another one...' if root.has_picture else 'Choose...'
                            size_hint_x: 1
                            on_release: root.ask_picture()
                    Section:
                        title: 'Not shown here'
                        shown: bool(root.notes)
                        Words:
                            text: root.notes
    Bar:
        size_hint_y: None
        height: dp(40)
        padding: dp(10), dp(6)
        line: 'top'
        BoxLayout:
            spacing: dp(4)
            FlatButton:
                text: 'Add a pose'
                icon: 'plus'
                tip: 'Make a pose at this time'
                disabled: not root.can_edit
                opacity: 1 if root.can_edit else 0
                on_release: root.add_pose()
            FlatButton:
                icon: 'copy'
                kind: 'quiet'
                tip: 'Copy this pose (Cmd C)'
                disabled: not root.can_edit
                opacity: 1 if root.can_edit else 0
                on_release: root.copy_pose()
            FlatButton:
                icon: 'paste'
                kind: 'quiet'
                tip: 'Paste the pose (Cmd V)'
                disabled: not root.can_edit
                opacity: 1 if root.can_edit else 0
                on_release: root.paste_pose()
            FlatButton:
                icon: 'trash'
                kind: 'quiet'
                tip: 'Delete this pose (Delete)'
                disabled: not root.can_edit
                opacity: 1 if root.can_edit else 0
                on_release: root.delete_pose()
            Widget
        BoxLayout:
            size_hint_x: None
            width: self.minimum_width
            spacing: dp(4)
            FlatButton:
                icon: 'first'
                kind: 'quiet'
                tip: 'Pose before (Left)' if root.can_edit else 'A bit back (Left)'
                on_release: root.back_or_on(-1)
            FlatButton:
                icon: 'pause' if root.playing else 'play'
                text: 'Stop' if root.playing else 'Play'
                kind: 'primary'
                tip: 'Space bar'
                size_hint_x: None
                on_release: root.play()
            FlatButton:
                icon: 'last'
                kind: 'quiet'
                tip: 'Next pose (Right)' if root.can_edit else 'A bit forward (Right)'
                on_release: root.back_or_on(1)
        BoxLayout:
            spacing: dp(10)
            Caption:
                text: root.title
                halign: 'right'
            Choice:
                id: speed
                size_hint_x: None
                width: dp(150)
                options: ['Slow', 'Half', 'Normal']
                value: 'Normal'
            FlatButton:
                icon: 'film'
                kind: 'quiet'
                tip: 'Save this move as a GIF or a video'
                on_release: root.ask_film()
    Timeline:
        id: timeline
        size_hint_y: None
        height: dp(86)
        rows: ['Poses', 'Hit'] if root.can_edit else ['Time', 'Hit']
        span_text: 'hits'
        on_seek: root.seek(args[1])
        chosen: root.chosen
        on_choose: root.choose_pose(*args[1:])
        on_grab: root.document.remember()
        on_key: root.move_key(*args[1:])
        on_end: root.move_end(args[1])
        on_span: root.move_hit(*args[1:])
        on_drop: root.show()
    Bar:
        size_hint_y: None
        height: dp(28)
        padding: dp(12), 0
        line: 'top'
        tone: 'RAISED'
        Caption:
            text: root.message
            tone: 'WARNING' if root.message_is_bad else 'MUTED'
''')


def show_file(file):
    """Opens its folder in the Finder, or what the computer has instead"""
    command = {'darwin': ['open', '-R', str(file)],
               'win32': ['explorer', f'/select,{file}']}.get(
                   sys.platform, ['xdg-open', str(file.parent)])
    try:
        subprocess.Popen(command)
    except OSError:
        pass    # The window says where it is


class Editor(BoxLayout):
    playing = BooleanProperty(False)
    message = StringProperty()
    message_is_bad = BooleanProperty(False)
    title = StringProperty()     # Time and pose, above the timeline
    heading = StringProperty()   # Character and move, at the top
    feet = BooleanProperty(True)        # They stay on their place
    can_hold = BooleanProperty(False)       # If he has a bone for the sword
    has_sword = BooleanProperty(False)
    ghosts = BooleanProperty(True)      # The poses before and after
    hears = BooleanProperty(True)       # A sound when it hits
    in_row = BooleanProperty(False)     # Play several moves
    row = ListProperty(['', NOTHING, NOTHING, NOTHING])
    row_options = ListProperty()
    row_text = StringProperty()
    soon = BooleanProperty(False)       # The next one begins after the hit
    look = StringProperty()     # The picture that this pose shows instead
    has_choices = BooleanProperty(False)
    shows_areas = BooleanProperty(False)    # Then they can be dragged
    has_dots = BooleanProperty(True)        # You drag the pose
    moving_picture = BooleanProperty(False)
    skins = ListProperty(['default'])
    has_picture = BooleanProperty(False)
    has_video = BooleanProperty(False)
    step = NumericProperty(0)   # In STEPS
    guide = StringProperty()
    time = NumericProperty(0)
    limbs = ListProperty()
    powers = list(POWERS)
    ways = list(SPEED_NAMES)
    way_texts = SPEED_TEXTS
    leg = NumericProperty(0)    # The pose before now, or -1 after the last one
    chosen = ListProperty()     # The numbers of the poses, if it is not one
    has_all = BooleanProperty(False)
    has_partner = BooleanProperty(False)    # Someone who is hit
    partner_text = StringProperty()
    can_edit = BooleanProperty(True)    # False for an export from Rigby2D
    skin = StringProperty('default')
    area = StringProperty()             # The touch area that is chosen
    area_label = StringProperty()
    area_bone = StringProperty()
    notes = StringProperty()
    size_of_body = 1
    document = None

    def __init__(self, opened, name=None, **kwargs):
        self.opened = opened
        self.body = opened.body
        self.images = opened.images()
        self.document = opened.document()
        self.stamp = self.new_stamp = opened.stamp()
        self.told = []
        self.closed = False
        self.clipboard = None
        self.popup = None
        self.picture = None     # The photo or video behind him
        self.loading = False
        self.last_folder = str(pathlib.Path.home())
        can_edit = self.document.can_edit
        self.hearing = hearing.Hearing()
        self.rows = {}      # The lists to choose pictures, by their place
        self.look_at_row = Clock.create_trigger(self.write_row, .3)
        super().__init__(can_edit=can_edit, hears=settings.read().get(
            'hears') is not False, can_hold=can_edit and (
            'sword' in self.body.bones), **kwargs)
        self.limbs = list(self.limb_names())
        self.shows_areas = not can_edit
        self.look_for_dots()
        # What this kind of character doesn't need
        ids = self.ids
        for unused in ([ids.send_button] if can_edit else [
                           ids.rename_button, ids.delete_button,
                           ids.copy_button, ids.new_button]):
            unused = unused.__self__
            unused.parent.remove_widget(unused)
        for name in 'has_sword', 'ghosts', 'shows_areas', 'moving_picture', 'skin':
            self.fbind(name, ids.stage.redraw)
        self.fbind('shows_areas', self.look_for_dots)
        self.fbind('hears', self.keep_hears)
        self.partner = None
        self.count, self.before = 0, {}
        self.measure()
        names = self.document.names()
        self.drafted = None     # The name of the work that is kept now
        self.kept = ''
        self.open_first([n for n in (name, 'kick') if n in names] + names)
        if not can_edit:
            self.tell_problems()
            Clock.schedule_interval(self.look_for_export, .5)
        Window.bind(on_key_down=self.key, on_request_close=self.closing,
                    on_drop_file=self.dropped)
        Clock.schedule_interval(self.tick, 0)
        Clock.schedule_interval(self.keep_draft, 1)

    def look_for_dots(self, *_):
        """You drag the pose or the touch areas, but never both"""
        self.has_dots = self.can_edit and not self.shows_areas
        if self.can_edit and self.document.data:
            self.stop()
            self.ids.stage.hover = None
            self.say('Drag a touch area. They are the same in all moves.'
                     if self.shows_areas else 'Drag the dots.')
            self.show()

    @property
    def pose(self):
        """How he looks now. If there is a pose at this time, it is the real
        one."""
        i = self.document.pose_near(self.time)
        return self.document.pose_at(self.time) if i is None else (
            self.document.poses[i])

    def shown(self):
        """The parts that are seen now, see editing.is_seen"""
        if self.playing:
            return self.played.shown(self.skin)
        if self.can_edit:
            return self.document.show_at(self.time)
        return self.document.character.shown(
            self.document.name, self.time, self.skin)

    def seen_areas(self):
        """All touch areas, but not that of a sword he doesn't hold"""
        shown, carry, seen = self.shown(), set(), set()
        for part in self.body.parts:
            carry.add(part['bone'])
            if editing.is_seen(part, shown, self.has_sword):
                seen.add(part['bone'])
        return [area for area in self.document.areas
                if area['bone'] in seen or area['bone'] not in carry
                or area['name'] == self.area]

    def neighbours(self):
        """The poses before and after this time, and how strong they are"""
        if self.chosen:
            now = self.document.pose_near(self.time)
            near = sorted((abs(i - (now or 0)), i) for i in self.chosen
                          if i != now)
            return [(i, .13) for _, i in near[:8]]
        before = [i for i, pose in enumerate(self.document.poses)
                  if pose['time'] < self.time - .004]
        after = [i for i, pose in enumerate(self.document.poses)
                 if pose['time'] > self.time + .004]
        return [(i, .22) for i in before[-1:]] + [(i, .13) for i in after[:1]]

    def say(self, text, bad=False):
        self.message = text
        self.message_is_bad = bad

    def show(self):
        """After every change"""
        document = self.document
        self.time = min(self.time, document.length)
        if len(document.poses) != self.count:
            # The numbers mean other poses now
            self.count, self.chosen = len(document.poses), []
        self.has_all = len(self.chosen) == self.count
        ids, pose = self.ids, self.pose
        ids.moves.items = document.names()
        ids.moves.value = document.name
        ids.loop.active = document.loop
        ids.length.value = f'{document.length:.2f}'
        if self.can_edit:
            ids.shoulders.value = self.body.twist(pose, 'shoulders')
            ids.hips.value = self.body.twist(pose, 'hips')
            ids.travel.value = pose['travel']
            leg = document.leg_at(self.time)
            self.leg = -1 if leg is None else leg
            way = None if leg is None else document.way(leg)
            ids.way.value = next(name for name, one in SPEED_NAMES.items()
                                 if one == way)
        self.show_area()
        hit = document.hit
        limb = hit['with'] if hit else None
        ids.limb.value = next((text for text, one in self.limb_names().items()
                               if one == limb), f'{limb} (gone)')
        if hit:
            ids.power.value = min(POWERS, key=lambda text: abs(
                POWERS[text] - hit['power']))
        self.show_partner()
        self.show_pictures()
        self.row_options = document.names()
        self.look_at_row()
        self.find_picture()
        i = document.pose_near(self.time)
        self.title = f'{self.time:.2f} of {document.length:.2f} s' + (
            '' if not self.can_edit else '   between two poses' if i is None
            else f'   pose {i + 1} of {len(document.poses)}')
        folder, unsaved = self.opened.name, document.changed
        self.heading = (
            f'{escape_markup(folder)}   /   [b][color={theme.hex("TEXT")}]'
            f'{escape_markup(document.name)}[/color][/b]'
            + (f'   [color={theme.hex("WARNING")}]not saved yet[/color]'
               if unsaved else ''))
        App.get_running_app().title = 'Movent: {}, {}{}'.format(
            folder, document.name, ' (not saved)' if unsaved else '')
        self.show_time()
        ids.stage.redraw()

    def on_has_partner(self, *_):
        self.stop()
        self.ids.stage.fit()
        self.show()

    def show_partner(self):
        ids, other = self.ids, self.partner
        ids.stage.way = 0
        self.partner_text = ''
        if not self.has_partner:
            return
        other.look()
        ids.far.max = round(400 * self.size_of_body)
        ids.far.value = other.far
        ids.does.options = ids.hurt.options = self.document.names()
        ids.does.value, ids.hurt.value = other.does, other.hurt
        ids.where.options, ids.where.value = other.places(), other.where
        result = other.check()
        if result is not None:
            # He can have walked closer until now
            ids.stage.way = other.way_at(self.document.move(), self.time)
        self.partner_text = other.text() + (
            '' if result is None or result.time is not None else
            '. Drag the other one closer, or lean the hips forward.')

    def set_far(self, far):
        most = round(400 * self.size_of_body)
        self.stop()
        self.partner.far = min(max(round(far), 0), most)
        self.show()

    def set_partner(self, **moves):
        """does, hurt or where, see Partner"""
        self.stop()
        vars(self.partner).update(moves)
        self.show()

    def show_time(self):
        """Only the timeline"""
        document, timeline = self.document, self.ids.timeline
        timeline.length = document.length
        timeline.time = self.time
        # Those of Rigby2D are very many, and they can't be changed here
        timeline.keys = [pose['time'] for pose in document.poses
                         ] if self.can_edit else []
        names = {way: name for name, way in SPEED_NAMES.items() if way}
        timeline.links = [names.get(pose.get('way'), '')
                          for pose in document.poses] if self.can_edit else []
        timeline.end_moves = document.loop and self.can_edit
        hit = document.hit
        timeline.span = [hit['from'], hit['to']] if hit else []

    # What you do in the timeline

    def seek(self, time):
        self.stop()
        self.go(time)

    def choose_pose(self, i, many):
        """One more, or one less. many: all from here to there"""
        self.stop()
        now = self.document.pose_near(self.time)
        if now is None:
            self.go(self.document.poses[i]['time'])
            return
        chosen = set(self.chosen) | {now}
        if many:
            chosen |= set(range(min(now, i), max(now, i) + 1))
        elif i != now:
            chosen ^= {i}
        self.choose_poses(chosen)

    def choose_poses(self, chosen):
        self.chosen = sorted(chosen) if len(chosen) > 1 else []
        self.say(f'{len(self.chosen)} poses are chosen. What you change in '
                 'one, changes in all of them. Esc: only one again.'
                 if self.chosen else 'Only one pose is changed now.')
        self.show()

    def choose_all(self):
        if len(self.document.poses) < 2:
            self.say('There is only one pose.')
            self.has_all = True     # So that the switch goes back
            self.show()
            return
        self.choose_poses(range(len(self.document.poses)))

    def choose_one(self):
        if self.chosen:
            self.choose_poses(())

    def move_key(self, i, time):
        if i in self.chosen:
            self.document.set_times(self.chosen, i, time)
        else:
            self.document.set_time(i, time)
        self.time = self.document.poses[i]['time']
        self.show()

    def move_end(self, time):
        self.document.set_end(time)
        self.show()

    def move_hit(self, which, time):
        self.document.move_hit(('from', 'to')[which], time)
        self.show()

    # Files

    def open(self, name):
        self.stop()
        self.document.open(name)
        self.time, self.chosen = 0, []
        if name not in self.row:
            self.in_row = False
        count = len(self.document.poses)
        if self.can_edit:
            self.look_for_sword()
        if not self.can_edit:
            self.say(f'{name}: choose what it hits with. You change the '
                     'poses in Rigby2D.')
        elif self.document.data.get('source') == send.SOURCE:
            self.say(f'{name} comes from Rigby2D. Better change it there: if '
                     'you send it again, changes from here are replaced.')
        elif count > 16:
            self.say(f'{name} has {count} poses. Press "Fewer poses" before '
                     'you change it, or a change is only a short twitch.')
        else:
            self.say(f'{name} is open. Drag the dots.')
        self.show()

    def open_first(self, names):
        """Opens the first one of these moves that isn't broken"""
        problem = 'There are no moves'
        for name in names:
            try:
                self.open(name)
                return
            except (OSError, ValueError) as error:
                problem = str(error)
        raise ValueError(problem)

    def try_to_open(self, name):
        try:
            self.open(name)
        except (OSError, ValueError) as error:
            self.say(f'{error}. It can not be opened.', bad=True)
            self.show()

    # Work that isn't saved yet

    def keep_draft(self, *_):
        """Once in a second, and if something goes wrong"""
        document = self.document
        try:
            if document.changed:
                name, text = document.draft_name, document._copy()
                if (name, text) != (self.drafted, self.kept):
                    if self.drafted not in (None, name):
                        self.drop_draft()
                    drafts.keep(self.opened.file, name, text)
                    self.drafted, self.kept = name, text
            else:
                self.drop_draft()
        except OSError:
            pass    # For example, the disk is full. Saving will tell it.

    def drop_draft(self):
        if self.drafted is not None:
            drafts.drop(self.opened.file, self.drafted)
            self.drafted = None

    def ask_draft(self):
        """Did the editor stop before you could save?"""
        found = drafts.find(self.opened.file)
        if not found or self.closed:
            return
        name, text, when = found[0]
        what = f'your work on {name}' if name else (
            'when the moves hit, and the touch areas')

        def done(answer, _):
            if answer == 'Bring it back':
                try:
                    self.document.restore(name, text)
                except (ValueError, KeyError, TypeError, AttributeError):
                    return ('It does not fit to this character any more. You '
                            'can only throw it away.')
                self.time = 0
                self.drafted, self.kept = name, ''
                self.show()
                self.say('It is back. Click "Save" to keep it.')
            else:
                drafts.drop(self.opened.file, name)
                Clock.schedule_once(lambda _: self.ask_draft())
        self.ask(['Bring it back', 'Throw it away'], done,
                 title='You have work that is not saved',
                 text=f'Movent stopped before you could save {what}, on '
                      + time.strftime('%d.%m.%Y at %H:%M',
                                      time.localtime(when)) + '.')

    def look_for_sword(self):
        """Shows the sword, if the move needs it"""
        document = self.document
        needs = (document.hit or {}).get('with') == 'sword' or any(
            abs(pose['angles'].get('sword', 0)) > .1 for pose in document.poses)
        self.has_sword = needs

    def choose(self, name):
        if name == self.document.name:
            return
        if self.can_edit:
            self.first_save(lambda: self.try_to_open(name))
        else:
            self.try_to_open(name)      # The settings of all moves are saved together
        self.show()

    def ask(self, *args, **kwargs):
        popup = self.popup = Dialog(*args, **kwargs)

        def closed(*_):
            # The answer can have opened the next one already
            if self.popup is popup:
                self.popup = None
        popup.bind(on_dismiss=closed)
        popup.open()

    def first_save(self, then):
        """Asks before something is lost"""
        self.stop()
        if not self.document.changed:
            then()
            return

        def done(answer, _):
            if answer == 'Save' and not self.save():
                return self.message
            if answer != 'Go back':
                self.drop_draft()
                then()
            else:
                self.show()
        self.ask(['Save', "Don't save", 'Go back'], done,
                 title='Not saved yet',
                 text=f'You changed {self.changed_things()}. '
                      'Do you want to save that?' if self.can_edit else
                 'You changed when it hits, or the touch areas. Do you want '
                 'to save that?')

    def changed_things(self):
        document = self.document
        return ' and '.join(
            [document.name] * document.move_changed
            + ['the touch areas'] * document.areas_changed)

    def ask_new(self, copy=False):
        def done(answer, name):
            if answer == 'Go back':
                return
            try:
                if copy:
                    self.document.check_name(name)
                    self.document.name = name
                    self.document.saved = None
                else:
                    self.document.new(name)
                    self.time = 0
            except ValueError as error:
                return str(error)
            self.say(f'{name} is new. Click on a time in the timeline, and drag '
                     'the dots. That makes a new pose.')
            self.show()

        def ask():
            self.ask(['OK', 'Go back'], done, with_field=True,
                     title='A copy with another name' if copy
                     else 'A new move',
                     text='What is its name? For example: jump_kick')
        if copy:
            self.stop()
            ask()
        else:
            self.first_save(ask)

    def ask_rename(self):
        old = self.document.name

        def done(answer, name):
            if answer == 'Go back' or name == old:
                return
            try:
                self.document.rename(name)
            except (OSError, ValueError) as error:
                return str(error)
            self.say(f'{old} is {name} now.')
            self.show()
        self.stop()
        self.ask(['OK', 'Go back'], done, with_field=True, field=old,
                 title=f'Another name for {old}',
                 text='If your game uses this name, change it there too.')

    def ask_delete(self):
        name = self.document.name

        def done(answer, _):
            if answer != 'Delete':
                return
            names = self.document.names()
            areas = copy.deepcopy(self.document.all_areas)
            try:
                self.document.delete()
            except (OSError, ValueError) as error:
                return str(error)
            self.drop_draft()
            # The next one in the list
            others = [one for one in names if one != name]
            self.open_first([one for one in others if one > name]
                            + others[::-1])
            self.document.put_areas(areas)      # They belong to all moves
            self.show()
            self.say(f'{name} is deleted. A copy is in the folder backup.'
                     if name in names else f'{name} is gone.')
        self.stop()
        self.ask(['Delete', 'Go back'], done, title=f'Delete {name}?',
                 text='If your game uses this move, it will miss it. A copy '
                      'goes into the folder backup, next to your moves.')

    def ask_copy(self):
        self.ask_new(copy=True)

    def save(self):
        areas, move = self.document.areas_changed, self.document.move_changed
        try:
            self.document.save()
        except (OSError, ValueError) as error:
            self.say(f'It could not be saved: {error}', bad=True)
            return False
        what = f'{self.document.name} is' if not areas else (
            f'{self.document.name} and the touch areas are' if move
            else 'The touch areas are')
        self.say(f'{what} saved. Start the game again to '
                 'see it there.' if self.can_edit else
                 f'Saved in {self.document.file.name}. The files of Rigby2D '
                 'are not changed.')
        self.show()
        return True

    def change_character(self):
        self.first_save(App.get_running_app().start)

    def close(self):
        """Another character is coming. This one doesn't listen any more."""
        self.closed = True
        Window.unbind(on_key_down=self.key, on_request_close=self.closing,
                      on_drop_file=self.dropped)
        Window.unbind(mouse_pos=self.ids.stage.look)
        Clock.unschedule(self.tick)
        Clock.unschedule(self.keep_draft)
        Clock.unschedule(self.look_for_export)

    def help(self):
        self.stop()
        self.ask(['OK'], title='How does it work?', markup=True,
                 text=HELP_GAME if self.can_edit else HELP_RIGBY)

    def closing(self, *_, **__):
        if self.popup:
            return True
        if self.document.changed:
            self.first_save(App.get_running_app().stop)
            return True
        return False

    # An export from Rigby2D

    def measure(self):
        """How big the body is, compared to the fighter"""
        if not self.can_edit:
            spots = self.body.places(self.body.full(
                self.document.character.moves[self.document.names()[0]]
                ['poses'][0]))
            self.size_of_body = max(
                max(spot[1] for spot in spots.values()) / 240, .05)
            notes = self.document.character.notes
            self.notes = '\n'.join(notes[:5]) + (
                f'\nand {len(notes) - 5} more' if notes[5:] else '')
            self.skins = ['default', *self.document.character.skins]
        self.partner = partner.Partner(self.document, self.size_of_body)
        self.ids.stage.fit()

    def look_for_export(self, _):
        """Is there a new one? It waits until all files are written."""
        stamp = self.opened.stamp()
        if stamp == self.stamp:
            self.new_stamp = stamp
        elif (stamp != self.new_stamp or self.popup or self.ids.stage.dragged
              or self.ids.timeline.dragged):
            self.new_stamp = stamp
        else:
            self.stamp = stamp
            self.load_export()

    def load_export(self):
        self.stop()
        try:
            new = character.Opened(self.opened.file)
            images = new.images()
        # Half a picture or a wrong file can fail in many ways
        except Exception as error:
            self.say(f'The new export does not work: {error}', bad=True)
            return
        self.opened, self.body, self.images = new, new.body, images
        before = self.document.name
        self.document.replace(new.body, new.rigby)
        if self.skin not in self.document.character.skins:
            self.skin = 'default'
        self.measure()
        self.say('This is the new export from Rigby2D.' + (
            '' if self.document.name == before else f' {before} is gone.'))
        self.show()
        self.tell_problems()

    def tell_problems(self):
        problems = self.document.problems()
        if problems and problems != self.told:
            more = len(problems) - 3
            self.ask(['OK'], lambda *_: None,
                     title='Some settings do not fit any more',
                     text='\n'.join(problems[:3]) + (
                         f'\nand {more} more' if more > 0 else '')
                     + '\nThe settings are kept.')
        self.told = problems

    # Into the game

    def ask_send(self):
        self.stop()
        folder = send.game()
        if folder is None:
            self.ask_game()
            return

        def done(answer, name):
            if answer == 'Other game...':
                self.ask_game()
            elif answer == 'Whole character...':
                self.ask_send_all()
            elif answer == 'Send':
                try:
                    parcel = send.Parcel(self.document, folder, name)
                    if parcel.replaces:
                        self.ask_replace(parcel)
                    else:
                        self.send(parcel)
                except (OSError, ValueError, KeyError) as error:
                    return str(error)
        self.ask(['Send', 'Whole character...', 'Other game...', 'Go back'],
                 done, with_field=True, field=self.document.name,
                 title=f'Send {self.document.name} to {folder.name}',
                 text='What is its name in the game?')

    def ask_send_all(self):
        """The character himself, with all his moves"""
        self.stop()
        folder = send.game()
        if folder is None:
            self.ask_game(self.ask_send_all)
            return

        def done(answer, name):
            if answer == 'Send':
                try:
                    family = send.Family(self.document, folder, name)
                    if family.notes or family.replaces:
                        self.ask_family(family)
                    else:
                        self.send_family(family)
                except (OSError, ValueError, KeyError) as error:
                    return str(error)
        try:
            name = send.free_name(self.document, folder)
        except (OSError, KeyError) as error:
            self.say(str(error), bad=True)
            return
        self.ask(['Send', 'Go back'], done, with_field=True, field=name,
                 title=f'Send the whole character to {folder.stem}',
                 text='The game gets his picture, his atlas, his bones and all '
                      'his moves.\n\nWhat is his name in the game?')

    def ask_family(self, family):
        def done(answer, _):
            if answer != 'Go back':
                try:
                    self.send_family(family)
                except OSError as error:
                    return str(error)
        text = ''
        if family.replaces:
            text = (f'{family.name} is in the game already. Do you want to '
                    'replace him? Files that change are kept in the folders '
                    'with the name backup.\n\n')
        if family.notes:
            text += 'You should know:\n' + '\n'.join(
                f'- {note}' for note in family.notes[:6])
            if family.notes[6:]:
                text += f'\n- and {len(family.notes) - 6} more'
        self.ask(['Replace' if family.replaces else 'Send', 'Go back'], done,
                 title=f'Send {family.name}', text=text.strip())

    def send_family(self, family):
        family.send()
        self.say(f'{family.name} is in the game, with '
                 f'{len(family.files) - 3} moves.')

        def done(answer, _):
            if answer == 'Copy the lines':
                Clipboard.copy(family.code())
                self.say('Copied. Paste the lines into your game.')
        # The question before this one is still open
        Clock.schedule_once(lambda _: self.ask(
            ['Copy the lines', 'OK'], done,
            title=f'{family.name} is in the game',
            text='Your game has to load him. These lines do it. skeletons is '
                 f'the skeleton system of your game.\n\n{family.code()}'))

    def ask_replace(self, parcel):
        def done(answer, _):
            if answer == 'Replace it':
                try:
                    self.send(parcel)
                except OSError as error:
                    return str(error)
        self.ask(['Replace it', 'Go back'], done,
                 title=f'The game already has {parcel.name}',
                 text=f'Do you want to replace {parcel.name} in the game? '
                          'The old one is kept in moves/backup.')

    def send(self, parcel):
        parcel.send()
        self.say(f'{parcel.name} is in the game. Start the game again. '
                 + ' '.join(parcel.notes))

    def ask_game(self, then=None):
        def chosen(folder):
            try:
                send.choose_game(folder)
            except (OSError, ValueError) as error:
                self.say(str(error), bad=True)
                return
            Clock.schedule_once(lambda _: (then or self.ask_send)())

        def look(folder):
            self.finder = Finder(folder, chosen, lambda text: self.say(
                text, bad=True), pick=True)
        games = {folder.stem if folder.is_file() else folder.name: folder
                 for kind, folder in character.nearby()
                 if kind == 'game'}

        def done(answer, _):
            if answer in games:
                chosen(games[answer])
            elif answer == 'Another folder...':
                FileDialog(look, path=GAMES,
                           title='Go into the folder of the game').open()
        self.ask([*list(games)[:2], 'Another folder...', 'Go back'], done,
                 title='Which game?',
                 text='Choose the game that gets the '
                      f'{"character" if then else "move"}.')

    def limb_names(self):
        """What a move can hit with"""
        if self.can_edit:
            areas = {area['name']: label(area['name'])
                     for area in self.document.areas}
            first = {text: limb for text, limb in LIMBS.items()
                     if limb in areas or limb is None or not areas}
            if not self.can_hold:
                first.pop('Sword', None)
            return first | {text: name for name, text in areas.items()
                            if name not in LIMBS.values()}
        return {'Nothing': None} | {label(area['name']): area['name']
                                    for area in self.document.areas}

    def show_area(self):
        areas = {label(area['name']): area['name']
                 for area in self.document.areas}
        if self.area not in areas.values():
            self.area = next(iter(areas.values()), '')
        self.limbs = list(self.limb_names())
        self.ids.areas.items = list(areas)
        self.area_label = label(self.area) if self.area else ''
        self.ids.areas.value = self.area_label
        area = self.document.area(self.area)
        self.area_bone = area['bone'] if area else ''
        if area:
            self.ids.radius.value = area['radius']

    def select_area(self, text):
        self.area = next((area['name'] for area in self.document.areas
                          if label(area['name']) == text), '')
        area = self.document.area(self.area)
        if self.can_hold and area and area['bone'] == 'sword':
            self.has_sword = True
        self.show()

    def first_areas(self):
        self.change(lambda: self.document.put_areas(usual(self.body.bones)))
        self.say('These fit to most fighters. Now drag them to their places.')

    def begin_area(self):
        self.stop()
        self.document.remember()
        return bool(self.area)

    def ask_area(self):
        self.stop()

        def done(answer, text):
            if answer == 'Go back':
                return
            name, _, bone = text.partition(' ')
            bones = self.document.places_for_areas()
            bone = bone.strip() or self.area_bone
            if bone not in bones:
                return ('There is no such bone. These are the bones: '
                        + ', '.join(bones))
            self.document.remember()
            try:
                self.document.add_area(name, bone)
            except ValueError as error:
                return str(error)
            self.area = name
            self.show()
            self.say(f'{label(name)} is new. Drag it to its place.')
        self.ask(['OK', 'Go back'], done, with_field=True,
                 title='A new touch area',
                 text='Write its name, a space, and the bone it is on. '
                          'For example: ear head')

    def delete_area(self):
        name = self.area
        if name and self.change(self.document.delete_area, name):
            self.say('The touch area is deleted. Undo brings it back.'
                     + (f' If your game uses the name {name}, change it there '
                        'too.' if self.can_edit else ''))

    # The photo or video behind him

    @property
    def place(self):
        """Where the picture is, and how big"""
        return self.document.data['behind']

    @property
    def moves_picture(self):
        return self.has_picture and self.moving_picture

    def find_picture(self):
        """After every change, because undo can bring another one"""
        place, before = self.document.data.get('behind'), self.picture
        if not place:
            self.picture = None
        elif not self.picture or self.picture.name != place['name']:
            try:
                self.picture = behind.Behind(place['name'])
            except (OSError, ValueError, KeyError):
                self.picture = None
                self.say(f"The picture behind/{place['name']} is gone.",
                         bad=True)
        self.has_picture = self.picture is not None
        self.has_video = self.has_picture and self.picture.is_video
        if self.has_picture:
            if self.picture is not before:   # The move was made earlier
                self.go_to_step(COPY)
            ids = self.ids
            ids.fighter.value = place['fighter']
            ids.start.max = max(self.picture.seconds, .01)
            ids.start.value = place['start']
        else:
            self.moving_picture = False

    def ask_picture(self):
        self.stop()
        popup = self.popup = FileDialog(
            self.load_picture, behind.PHOTOS | behind.VIDEOS,
            self.last_folder, title='Choose a photo or a video. You can also '
                                    'drop it into the window.')
        popup.bind(on_dismiss=lambda *_: setattr(self, 'popup', None))
        popup.open()

    def dropped(self, _, path, *__):
        if not self.can_edit:
            self.say('Photos and videos only work for moves that you make '
                     'here.', bad=True)
        elif not self.popup:
            self.load_picture(os.fsdecode(path))

    def load_picture(self, path):
        """It works in the background, or the window would stand still"""
        if self.loading:
            return
        self.stop()
        self.loading = True
        self.last_folder = str(pathlib.Path(path).parent)
        self.say(f'Loading {pathlib.Path(path).name}...')
        document = self.document.name

        def work():
            try:
                name, problem = behind.load(path), None
            except (behind.Problem, OSError, ValueError) as error:
                name, problem = None, str(error)
            Clock.schedule_once(lambda _: self.loaded(
                document, name, problem))
        threading.Thread(target=work, daemon=True).start()

    def loaded(self, document, name, problem):
        self.loading = False
        if self.closed:
            return
        if problem:
            self.say(problem, bad=True)
            return
        if document != self.document.name:
            self.say('Another move is open now. Load the picture again.',
                     bad=True)
            return
        self.document.remember()
        self.document.data['behind'] = behind.settings(name)
        self.show()
        self.go(0)
        self.go_to_step(self.first_step)
        self.say('Only the first minute of the video is used.'
                 if self.has_video and self.picture.seconds > behind.SECONDS - 1
                 else 'It is behind the fighter now. The line at the top '
                      'tells you what to do.')

    @property
    def first_step(self):
        return FIND if self.has_video else FIT

    def go_to_step(self, step):
        self.step = step
        self.moving_picture = step == FIT
        self.write_guide()

    def write_guide(self):
        first, color = self.first_step, theme.hex('ACCENT')
        self.guide = (f'[b][color={color}]Step {self.step - first + 1} of '
                      f'{len(STEPS) - first}[/color][/b]   '
                      f'{STEPS[self.step]}')

    def recolor(self):
        """Light or dark: the texts with colors inside are written again"""
        self.write_guide()
        self.show()

    def move_start(self, way):
        """The video starts one picture earlier or later"""
        self.begin_picture()
        start = self.place['start'] + way / self.picture.fps
        self.place['start'] = min(max(start, 0), self.picture.seconds)
        self.show()

    def begin_picture(self):
        self.stop()
        self.document.remember()
        return True

    def move_picture(self, x, y):
        self.place['x'] += x
        self.place['y'] += y
        self.show()

    def zoom_picture(self, factor, x=0, y=0):
        self.begin_picture()
        behind.zoom(self.place, factor, x, y)
        self.show()

    def mirror_picture(self):
        self.begin_picture()
        self.place['flip'] = not self.place['flip']
        self.show()

    def remove_picture(self):
        self.begin_picture()
        del self.document.data['behind']
        self.show()
        self.say('The picture is away. Undo brings it back.')

    def step_picture(self, way):
        """One picture of the video back or forward"""
        self.stop()
        fps = self.picture.fps * self.place['speed'] if self.has_video else 30
        time = (round(self.time * fps) + way) / fps
        if time > self.document.length + .001 and self.can_edit:
            self.say('The move ends here. Does the video go on? Drag the last '
                     'pose in the timeline to the right.')
        self.go(min(max(time, 0), self.document.length))

    # Changes

    def begin_change(self):
        """Before a change of the pose. Between two poses, it makes a new one.
        """
        self.stop()
        self.document.remember()
        if self.document.pose_near(self.time) is None and (
                not self.add_pose(False)):
            return False
        now = self.document.pose_near(self.time)
        self.before = {i: copy.deepcopy(self.document.poses[i])
                       for i in {now, *self.chosen}} if self.chosen else {}
        return True

    def follow(self, what, bone=None):
        """The other chosen poses do the same. It always begins with how they
        were before, so nothing is lost while you drag here and there."""
        now = self.document.pose_near(self.time)
        for i, old in self.before.items():
            if i != now:
                pose = copy.deepcopy(old)
                self.body.same(pose, what, bone, self.before[now],
                               self.pose, self.feet)
                self.document.poses[i] = pose

    def drag(self, handle, x, y):
        _, bone, _, what = handle
        body, pose = self.body, self.pose
        bone = {'waist': 'hip', 'back': 'chest'}.get(what, bone)
        if what in ('upper_arm', 'thigh'):
            bone = f"{what}_{bone.rsplit('_', 1)[1]}"
        if what in ('arm', 'leg'):
            body.reach(pose, what, bone.rsplit('_', 1)[1], x, y)
        elif what not in ('waist', 'body'):
            body.aim(pose, bone, x, y)
        else:
            def change():
                if what == 'waist':
                    body.aim(pose, bone, x, y)
                else:
                    pose['x'], pose['y'] = x, y
            if self.feet:
                body.with_feet(pose, change)
            else:
                change()
        self.follow(what, bone)
        self.show()

    def turn(self, what, value):
        if what in ('fighter', 'start'):
            self.place[what] = value
            self.show()
            return
        if what == 'radius':
            area = self.document.area(self.area)
            if area:
                area['radius'] = round(value, 1)
                self.show()
            return
        pose = self.pose
        if what == 'travel':
            pose['travel'] = value
        elif what == 'hips' and self.feet:
            self.body.with_feet(
                pose, lambda: self.body.twist(pose, what, value))
        else:
            self.body.twist(pose, what, value)
        self.follow(what)
        self.show()

    def change(self, do, *args):
        """Does something with undo, and says what is wrong"""
        self.stop()
        self.document.remember()
        try:
            do(*args)
        except ValueError as error:
            self.say(str(error), bad=True)
            self.show()
            return False
        self.show()
        return True

    def add_pose(self, say=True):
        there = self.document.pose_near(self.time) is not None
        chosen = self.chosen[:]
        done = self.change(self.document.add_pose, self.time)
        if done and not there and chosen:
            # It belongs to them, and those after it have other numbers now
            new = self.document.pose_near(self.time)
            self.chosen = sorted([new] + [i + (i >= new) for i in chosen])
            self.show()
        if done and there and say:
            self.say('There already is a pose. Click on another time first.')
        elif done:
            self.say(f'A new pose at {self.time:.2f} seconds.')
        return done

    def delete_pose(self):
        i = self.document.pose_near(self.time)
        if i is None:
            self.say('Click on a pose in the timeline first.', bad=True)
        elif self.chosen:
            count = len(self.chosen)
            if self.change(self.document.delete_poses, self.chosen[:]):
                self.say(f'{count} poses are deleted. Undo brings them back.')
        elif self.change(self.document.delete_pose, i):
            self.say('The pose is deleted. Undo brings it back.')

    def copy_pose(self):
        self.clipboard = self.body.full(self.pose) | {
            'show': dict(self.document.show_at(self.time))}
        self.say('Copied. Go to another time, and paste it.')

    def paste_pose(self):
        if self.clipboard is None:
            self.say('Copy a pose first.', bad=True)
        elif self.begin_change():
            self.pose.pop('show', None)
            self.pose.update(self.body.full(self.clipboard)
                             | self.document.known(self.clipboard))
            self.say('Pasted.')
            self.show()

    def fewer(self):
        before = len(self.document.poses)
        if self.change(self.document.fewer):
            self.say(f'{before} poses before, {len(self.document.poses)} now. '
                     'It looks almost the same.')

    def swap_pose(self):
        if self.begin_change():
            for i in self.chosen or [self.document.pose_near(self.time)]:
                self.document.swap_pose(i)
            self.say(f'Front and back are swapped in {len(self.chosen)} poses.'
                     if self.chosen else
                     'Front and back are swapped in this pose.')
            self.show()

    def swap_move(self):
        stays = []
        if not self.change(lambda: stays.append(self.document.swap())):
            return
        text = 'Front and back are swapped.'
        if self.document.hit:
            text += f' It hits with the {self.ids.limb.value.lower()} now.'
        if stays[0]:
            text += ' It still begins or ends like "stand".'
        self.say(text)

    def set_way(self, name):
        def do():
            for i in {self.leg, *self.chosen} & set(
                    range(len(self.document.legs()))):
                self.document.set_way(i, SPEED_NAMES[name])
        if self.change(do):
            self.say(f'{name}: {SPEED_TEXTS[name]}')

    def set_loop(self, loop):
        self.change(self.document.set_loop, loop)

    def stretch(self, text):
        def do():
            try:
                length = float(text.replace(',', '.'))
            except ValueError:
                raise ValueError('Write a number, for example 0.8') from None
            part = self.time / self.document.length
            self.document.stretch(length)
            self.time = part * length
        if self.change(do):
            self.say('The whole move is slower or faster now.')

    def set_hit(self):
        limb = self.limb_names().get(self.ids.limb.value, '')
        if limb == '':
            return      # It is gone
        new = not self.document.hit
        self.change(self.document.set_hit, limb,
                    POWERS[self.ids.power.value], self.time)
        if limb == 'sword' and self.can_edit:
            self.has_sword = True
        if limb and new:
            self.say('It hits in the red part of the timeline. Drag its ends.')

    def undo(self):
        self.stop()
        self.document.undo()
        self.show()

    def redo(self):
        self.stop()
        self.document.redo()
        self.show()

    # Time

    def go(self, time):
        """To this time, or to a pose that is very close"""
        i = self.document.pose_near(time, self.ids.timeline.near)
        self.time = time if i is None else self.document.poses[i]['time']
        if i is not None and i not in self.chosen:
            self.chosen = []
        self.show()

    def next_pose(self, way):
        self.stop()
        times = [pose['time'] for pose in self.document.poses]
        if way > 0:
            self.go(next((t for t in times if t > self.time + .004), times[0]))
        else:
            self.go(next((t for t in reversed(times) if t < self.time - .004),
                         times[-1]))

    def back_or_on(self, way):
        if self.can_edit:
            self.next_pose(way)
        else:
            self.step_picture(way)

    @property
    def spots(self):
        return self.played.spots

    def keep_hears(self, *_):
        try:
            settings.write(hears=self.hears)
        except OSError:
            pass    # Then it is on again next time

    def play(self):
        if self.playing:
            self.stop()
            return
        try:
            self.played = self.new_played()
        except (OSError, ValueError, KeyError) as error:
            self.say(str(error), bad=True)
            return
        self.back = self.time
        self.time = self.ids.stage.way = 0
        for piece in getattr(self.played, 'pieces', [self.played]):
            if self.hears and piece.hit:
                self.hearing.load(piece.hit)
        self.playing = True

    def stop(self):
        if self.playing:
            self.playing = False
            self.time = self.back
            self.ids.stage.way = 0
            self.show()

    def tick(self, dt):
        if not self.playing:
            return
        speed = SPEEDS[self.ids.speed.value]
        played, stage = self.played, self.ids.stage
        played.step(min(dt, .05) * speed, hearing.EARLY * speed)
        if played.hits and self.hears:
            self.hearing.play(played.hit)
        time = self.time = played.time
        edge = stage.width / stage.whole / 2 + 60
        if abs(played.way) > edge:
            played.way = -edge if played.way > 0 else edge
        stage.way = played.way
        stage.redraw()
        text = f'{min(time, played.length):.2f} of {played.length:.2f} s'
        if played.name == self.document.name:
            self.ids.timeline.time = min(time, played.length)
        self.title = f'{played.name}   {text}' if self.in_row else text

    # Several moves in a row

    def row_names(self):
        """The moves that are played, or None if it is only the open one"""
        return [name for name in self.row if name != NOTHING
                ] if self.in_row else None

    def new_played(self):
        other = self.partner if self.has_partner else None
        names = self.row_names()
        return Row(self.document, names, other, self.soon) if names else (
            Playing(self.document, other))

    def on_in_row(self, *_):
        self.stop()
        names, name = self.document.names(), self.document.name
        if self.in_row and (name not in self.row or any(
                one not in names for one in self.row_names())):
            # Another one that hits, or else how he stands
            others = [one for one in self.document.hits_with() if one != name]
            others += [one for one in ['stand', *names] if one in names]
            self.row = [name, others[0], NOTHING, NOTHING]
        self.show()

    def set_row(self, i, name):
        self.stop()
        row = [*self.row]
        row[i] = name
        # No holes
        row = [one for one in row if one != NOTHING]
        self.row = row + [NOTHING] * (4 - len(row))
        self.show()

    def set_soon(self, soon):
        self.stop()
        self.soon = soon
        self.show()

    def write_row(self, _):
        """If they fit together, and what they hit. Only after a moment, so
        that you can drag without waiting."""
        if self.closed or self.playing or not self.in_row:
            return
        try:
            row = self.new_played()
            self.row_text = '\n'.join(report(row))
        except (OSError, ValueError, KeyError) as error:
            self.row_text = str(error)

    # Pictures that change

    def show_pictures(self):
        """What this pose shows, and what it could show"""
        if not self.can_edit:
            return
        choices, document = self.body.choices(), self.document
        texts = {place: {self.choice_text(place, name): name
                         for name in names}
                 # Hands and feet first, and the front side before the back
                 for place, names in sorted(choices.items(), key=lambda one: (
                     'show' in one[1], 'back' in one[0]))}
        ids = self.ids
        if list(texts) != list(self.rows):
            ids.pictures.clear_widgets()
            self.rows = {}
            for place in texts:
                line = BoxLayout(size_hint_y=None, height=dp(theme.HEIGHT))
                line.add_widget(Caption(text=label(place.split('/')[0]),
                                        size_hint_x=.55))
                self.rows[place] = Select()
                self.rows[place].bind(
                    on_change=lambda _, text, place=place: self.set_picture(
                        place, text))
                line.add_widget(self.rows[place])
                ids.pictures.add_widget(line)
        self.has_choices = bool(texts)
        before = [i for i, pose in enumerate(document.poses)
                  if pose['time'] <= self.time + .004]
        self.look = ''
        for place, names in texts.items():
            now = document.picture(before[-1] if before else 0, place)
            self.rows[place].options = list(names)
            self.rows[place].value = self.choice_text(place, now)
            if now not in ('', 'show', 'hide'):
                self.look = self.look or next(
                    name for name, seen in choices[place][now].items() if seen)
        part = next((part for part in self.body.parts
                     if part.get('name') == self.look), None)
        if part:
            ids.look_wide.value = part['width']
            ids.look_x.value = part['x'] - part['width'] / 2
            ids.look_y.value = part['y']
        news = [label(name) for name in pictures.places(self.body)]
        ids.new_for.options = news
        if ids.new_for.value not in news:
            ids.new_for.value = 'Hand' if 'Hand' in news else (
                news[0] if news else '')

    @staticmethod
    def choice_text(place, name):
        return {'': 'Usual', 'show': 'Is there', 'hide': 'Is away'}.get(
            name, label(name))

    def set_picture(self, place, text):
        name = next(name for name in self.body.choices()[place]
                    if self.choice_text(place, name) == text)
        if self.begin_change():
            for i in self.chosen or [self.document.pose_near(self.time)]:
                self.document.set_picture(i, place, name)
            self.say('These poses show it now.' if self.chosen else
                     'It is like this from this pose to the next one.')
        self.show()

    def begin_look(self):
        self.stop()
        self.document.remember()
        return bool(self.look)

    def turn_look(self, **change):
        if self.look:
            self.document.set_look(self.look, **change)
            self.show()

    def ask_new_picture(self):
        self.stop()
        usual = next((image for name, image in pictures.places(
            self.body).items() if label(name) == self.ids.new_for.value), None)
        if usual is None:
            return
        popup = self.popup = FileDialog(
            lambda path: Clock.schedule_once(
                lambda _: self.ask_picture_name(usual, path)),
            pictures.ENDINGS, self.last_folder,
            title=f'A new picture for: {self.ids.new_for.value}')

        def closed(*_):
            if self.popup is popup:
                self.popup = None
        popup.bind(on_dismiss=closed)
        popup.open()

    def ask_picture_name(self, usual, path):
        self.last_folder = str(pathlib.Path(path).parent)

        def done(answer, name):
            if answer != 'OK':
                return None
            try:
                self.add_picture(usual, name, path)
            except (OSError, ValueError, KeyError) as error:
                return str(error)
        self.ask(['OK', 'Go back'], done, with_field=True,
                 title='What does it show?',
                 text='One word is enough, for example open.\n\nThe picture '
                      'goes into the game now. The files from before are kept '
                      'in the folder backup.')

    def add_picture(self, usual, name, path):
        added = pictures.add(self.opened, usual, name, path)
        self.images = self.opened.images()
        self.document.looks_changed()
        # So that you see it: the front side, if there are two
        part = next((one for one in added if 'front' in one), added[0])
        place = part.removeprefix(f'{name}_')
        if self.begin_change():
            self.document.set_picture(
                self.document.pose_near(self.time), place, name)
        self.show()
        self.say(f'This pose shows {label(name).lower()} now. You can choose '
                 'it in every pose, under Pictures.')

    def ask_delete_picture(self):
        self.stop()
        name = self.look
        _, names = pictures.same(self.body, name)
        used = [file.stem for file in pictures.used_by(self.opened, names)]

        def done(answer, _):
            if answer != 'Delete':
                return None
            try:
                pictures.remove(self.opened, name)
            except (OSError, ValueError, KeyError) as error:
                return str(error)
            self.document.looks_changed()
            self.ids.stage.redraw()
            self.show()
            self.say('The picture is gone. The files from before are in the '
                     'folder backup.')
        self.ask(['Delete', 'Go back'], done,
                 title=f'Delete {label(name).lower()}?',
                 text=('These moves show it, and will show the usual one '
                       f'again: {", ".join(used)}.' if used else
                       'No saved move shows it.')
                 + ' You can not undo this here, but the files from before '
                   'are kept in the folder backup.')

    # A GIF or a video

    def ask_film(self):
        self.stop()
        folder = film.folder(settings.read().get('films'))
        names = self.row_names() or [self.document.name]

        def done(answer, name):
            if answer == 'Other folder...':
                self.ask_film_folder(folder)
            elif answer in film.KINDS:
                if not film.good_name(name):
                    return ('This can not be the name of a file. Letters, '
                            'numbers, spaces, - and _ are fine.')
                file = film.free_name(folder, name, film.KINDS[answer])
                try:
                    made = film.Film(self, file, self.hears)
                except (film.Problem, OSError, ValueError, KeyError) as error:
                    return str(error)
                # This one has to be closed first
                Clock.schedule_once(lambda _: self.make_film(made))
        self.ask([*film.KINDS, 'Other folder...', 'Go back'], done,
                 with_field=True, field='_'.join(names),
                 title=f'Save {", ".join(names)} as a GIF or a video',
                 text=f'It goes into the folder {film.short(folder)}.\n\nA GIF plays '
                      'everywhere. A video is smoother, and has the sound of '
                      'the hit.')

    def ask_film_folder(self, folder):
        def chosen(path):
            try:
                settings.write(films=path)
            except OSError:
                pass
            Clock.schedule_once(lambda _: self.ask_film())
        popup = self.popup = FileDialog(
            chosen, path=folder, title='Where do you want to keep it?')

        def closed(*_):
            if self.popup is popup:
                self.popup = None
        popup.bind(on_dismiss=closed)
        # The question is still open
        Clock.schedule_once(lambda _: popup.open())

    def make_film(self, made):
        """Some pictures in every moment, so the window doesn't stand still"""
        parts = made.make()
        self.ask(['Stop'], title=f'Making {made.file.name}', text='0 %')
        popup = self.popup

        def work(_):
            end = time.time() + .05
            try:
                for part in parts:
                    popup.text = f'{round(100 * part)} %'
                    if time.time() > end:
                        return True
            except (film.Problem, OSError, ValueError) as error:
                popup.dismiss()
                self.say(str(error), bad=True)
                return False
            popup.unbind(on_dismiss=stop)
            popup.dismiss()
            self.film_ready(made.file)
            return False

        def stop(*_):
            clock.cancel()
            parts.close()
        clock = Clock.schedule_interval(work, 0)
        popup.bind(on_dismiss=stop)

    def film_ready(self, file):
        self.say(f'{file.name} is in the folder {film.short(file.parent)}.')

        def done(answer, _):
            if answer == 'Show it':
                show_file(file)
        self.ask(['Show it', 'OK'], done, title=f'{file.name} is ready',
                 text=f'It is in the folder {film.short(file.parent)}.')

    def zoom_in(self, factor=1.25):
        """To where the mouse is, or else to the middle"""
        stage = self.ids.stage
        x, y = stage.to_widget(*Window.mouse_pos)
        stage.go_closer(factor, *(
            (x, y) if stage.collide_point(x, y) else stage.center))

    def zoom_out(self):
        self.zoom_in(1 / 1.25)

    def zoom_all(self):
        self.ids.stage.show_all()

    def key(self, _, key, code, text, modifiers):
        if self.popup:
            if key == 27:
                self.popup.dismiss()
            return True
        if self.ids.length.focus:
            return False
        letter = chr(key) if 0 < key < 128 else ''
        if key == 27:
            self.choose_one()
            return True
        view = {'+': self.zoom_in, '=': self.zoom_in, '-': self.zoom_out,
                '0': self.zoom_all}.get(text if text in ('+', '-') else letter)
        if view or key in (269, 270):       # Also those next to the numbers
            (view or (self.zoom_out if key == 269 else self.zoom_in))()
            return True
        if 'meta' in modifiers or 'ctrl' in modifiers:
            do = {'z': self.redo if 'shift' in modifiers else self.undo,
                  'y': self.redo, 's': self.save, 'c': self.copy_pose,
                  'v': self.paste_pose, 'a': self.choose_all}.get(letter)
            if not self.can_edit and letter in 'cva':
                do = None
        elif not self.can_edit:
            do = {44: lambda: self.step_picture(-1), 32: self.play,
                  46: lambda: self.step_picture(1),
                  275: lambda: self.step_picture(1),
                  276: lambda: self.step_picture(-1)}.get(key)
        else:
            do = {44: lambda: self.step_picture(-1),
                  46: lambda: self.step_picture(1), 32: self.play, 275: lambda: self.next_pose(1),
                  276: lambda: self.next_pose(-1), 8: self.delete_pose,
                  127: self.delete_pose}.get(key)
        if self.shows_areas and key in (8, 127):
            do = self.delete_area       # That is what you see and choose now
        if do:
            do()
        return True


class Start(FloatLayout):
    """Here you choose the character"""
    message = StringProperty()

    def __init__(self, choose, message='', **kwargs):
        super().__init__(message=message, **kwargs)
        self.choose = choose
        home = str(pathlib.Path.home())
        for kind, folder in character.nearby():
            badge, icon, tint, does = KINDS[kind]
            card = Card(title=folder.stem if folder.is_file()
                        else folder.name, badge=badge, icon=icon, tint=tint,
                        text=does, note=str(folder).replace(home, '~'))
            card.bind(on_release=lambda _, folder=folder: self.open(folder))
            self.ids.found.add_widget(card)
        self.programs = None
        if programs.app():      # Only the app for Linux
            self.programs = FlatButton()
            self.programs.bind(on_release=self.change_programs)
            self.ids.column.add_widget(self.programs)
            self.show_programs()

    def show_programs(self):
        if self.programs:
            is_in = programs.is_in()
            self.programs.icon = 'minus' if is_in else 'plus'
            self.programs.text = 'Remove from your programs' if is_in else (
                'Add to your programs')

    def change_programs(self, *_):
        if programs.is_in():
            self.say(programs.remove() or 'Movent is not in the list of your '
                     'programs any more. Everything else is still here.')
        else:
            self.say(programs.add(ICON) or 'Movent is in the list of your '
                     'programs now. You see its icon at the next start.')
        self.show_programs()

    def open(self, folder, pick=False):
        """Asks for the files that aren't in the usual places"""
        self.say('')
        self.finder = Finder(folder, lambda path: self.say(
            self.choose(path) or ''), self.say, pick)

    def say(self, text):
        self.message = text

    def ask_folder(self):
        FileDialog(lambda folder: self.open(folder, pick=True),
                   path=GAMES,
                   title='Go into the folder of the character').open()


class Careful(ExceptionHandler):
    """If something goes wrong, your work is kept, and Movent stays open. Only
    if it goes wrong again and again, it stops."""
    def __init__(self, app):
        super().__init__()
        self.app, self.times = app, []

    def handle_exception(self, error):
        if not isinstance(error, Exception):
            return ExceptionManager.RAISE       # For example Ctrl C
        editor, now = self.app.editor, time.monotonic()
        self.times = [t for t in self.times if now - t < 3] + [now]
        if editor:
            try:
                editor.keep_draft()
            except Exception:
                Logger.exception('Movent: the work could not be kept')
        if len(self.times) > 5:
            return ExceptionManager.RAISE
        Logger.error('Movent: %s', ''.join(traceback.format_exception(error)))
        text = f'Something went wrong: {type(error).__name__} {error}.'
        if editor:
            editor.say(f'{text} Your work is kept. Better save it now.',
                       bad=True)
        return ExceptionManager.PASS


class EditorApp(App):
    title = 'Movent'

    def __init__(self, folder=None, name=None, **kwargs):
        super().__init__(**kwargs)
        self.folder, self.name_of_move = folder, name
        self.editor = None
        self.icon = ICON

    def on_start(self):
        mac.own_icon()
        programs.follow(ICON)

    def build(self):
        look = settings.read().get('look')
        theme.choose(look if look in ('light', 'dark') else 'system')
        theme.bind(mode=self.recolor)
        Window.clearcolor = theme.BACK
        self.place = BoxLayout()
        ExceptionManager.add_handler(Careful(self))
        splash = KickSplash()
        splash.bind(on_done=self.begin)
        self.place.add_widget(splash)
        return self.place

    def begin(self, *_):
        """The splash screen is over"""
        open_window(*SIZE, LEAST)
        self.make_menus()
        if self.folder and self.choose(self.folder) is None:
            return
        self.start()
        if self.folder:     # It says what is wrong, or asks for the files
            self.place.children[0].open(self.folder)
        elif programs.should_ask():
            self.ask_programs()

    def ask_programs(self):
        """Only the app for Linux, and only once"""
        def done(answer, _):
            if answer != 'Add it':
                programs.leave()
                return None
            problem = programs.add(ICON)
            self.place.children[0].show_programs()
            return problem
        Dialog(['Add it', 'No'], done, title='Add Movent to your programs?',
               text='Then you find it in the list of your programs, and it has '
                    'its own icon. You see the icon at the next start.').open()

    def make_menus(self):
        """The menu bar at the top of the screen, on a Mac. An item is grey
        when it can't be used now."""
        def item(text, do, key='', shift=False, when=lambda editor: True):
            """do: a method of the Editor, which can be another one later"""
            return Item(
                text, lambda: self.editor and getattr(self.editor, do)(),
                key, shift, lambda: bool(
                    self.editor and self.is_free() and when(self.editor)))

        def own(editor):
            return editor.can_edit

        def on_pose(editor):
            return editor.can_edit and (
                editor.document.pose_near(editor.time) is not None)

        menu_bar('Movent', {
            'File': [
                item('Open Another Character...', 'change_character'),
                LINE,
                item('Save', 'save', 's',
                     when=lambda editor: editor.document.changed),
                item('Send This Move to the Game...', 'ask_send',
                     when=lambda editor: not editor.can_edit),
                item('Send the Whole Character...', 'ask_send_all',
                     when=lambda editor: not editor.can_edit)],
            'Edit': [
                item('Undo', 'undo', 'z',
                     when=lambda editor: editor.document.undos),
                item('Redo', 'redo', 'z', shift=True,
                     when=lambda editor: editor.document.redos),
                LINE,
                item('Copy Pose', 'copy_pose', 'c', when=own),
                item('Paste Pose', 'paste_pose', 'v', when=lambda editor:
                     editor.can_edit and editor.clipboard is not None),
                item('Choose All Poses', 'choose_all', 'a', when=own)],
            'Move': [
                item(lambda: 'Stop' if self.editor and self.editor.playing
                     else 'Play', 'play'),
                LINE,
                item('New Move...', 'ask_new', when=own),
                item('Copy This Move...', 'ask_copy', when=own),
                item('Rename This Move...', 'ask_rename', when=own),
                item('Delete This Move...', 'ask_delete', when=own),
                LINE,
                item('Add a Pose', 'add_pose', when=own),
                item('Delete Pose', 'delete_pose', when=on_pose),
                LINE,
                item('Save as GIF or Video...', 'ask_film')],
            'View': [
                item('Bigger', 'zoom_in', '+', when=lambda editor:
                     editor.ids.stage.closer < 8),
                item('Smaller', 'zoom_out', '-', when=lambda editor:
                     editor.ids.stage.closer > 1),
                item('Show Everything', 'zoom_all', '0', when=lambda editor:
                     editor.ids.stage.closer > 1)],
            HELP: [item('How Does It Work?', 'help')]
        }, settings=[
            Item(text, lambda choice=choice: self.choose_colors(choice),
                 ticked=lambda choice=choice: theme.choice == choice)
            for choice, text in ColorsButton.CHOICES.items()])

    def is_free(self):
        """If no question is open"""
        return not any(isinstance(child, ModalView)
                       for child in Window.children)

    def choose_colors(self, choice):
        theme.choose(choice)
        self.save_colors(choice)

    def recolor(self, *_):
        """The person or the computer has changed the colors"""
        Window.clearcolor = theme.BACK
        if self.editor:
            self.editor.recolor()

    def save_colors(self, choice):
        try:
            settings.write(look=choice)
        except OSError:
            pass    # Then it is like the computer again next time

    def start(self, problem=''):
        """Shows the characters"""
        if self.editor:
            self.editor.close()
            self.editor = None
        self.name_of_move = None    # It was for the first character
        self.title = 'Movent'
        self.place.clear_widgets()
        self.place.add_widget(Start(self.choose, problem))

    def choose(self, folder):
        """Opens a character. Returns what is wrong, or None."""
        try:
            editor = Editor(character.Opened(folder), self.name_of_move)
        except (OSError, ValueError, KeyError) as error:
            return str(error)
        character.remember(editor.opened.path)
        self.editor = editor
        self.place.clear_widgets()
        self.place.add_widget(editor)
        Clock.schedule_once(lambda _: editor.ask_draft(), .3)


if __name__ == '__main__':
    EditorApp(*sys.argv[1:3]).run()
