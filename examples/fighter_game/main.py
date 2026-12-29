"""A tiny KivEnt game that shows the example fighter.

    python examples/fighter_game/main.py

The arrows walk. The other keys are written on the screen: every move in the
folder moves/ has one, also your own moves from Movent.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
# The bone system is in the folder of Movent. Your own game has a copy of it.
sys.path.insert(0, str(HERE.parents[1]))

from kivy.app import App                        # noqa: E402
from kivy.clock import Clock                    # noqa: E402
from kivy.core.window import Window             # noqa: E402
from kivy.lang import Builder                   # noqa: E402
from kivy.metrics import dp                     # noqa: E402
from kivy.properties import StringProperty      # noqa: E402
from kivy.uix.widget import Widget              # noqa: E402

import kivent_core                                          # noqa: E402,F401
import kivent_core.systems.position_systems                 # noqa: E402,F401
import kivent_core.systems.renderers                        # noqa: E402,F401
import kivent_skeleton                                      # noqa: E402,F401
from kivent_core.managers.resource_managers import (        # noqa: E402
    texture_manager)

texture_manager.load_atlas(str(HERE / 'assets/fighter.atlas'))
GROUND = 90
# These are played by the game itself
OWN = 'stand', 'walk'
KEYS = '1234567890abcdefghijklmnopqrstuvwxyz'

Builder.load_string(f'''
<Game>:
    canvas.before:
        Color:
            rgb: 1, .62, .36
        Rectangle:
            size: self.size
        Color:
            rgb: .24, .12, .24
        Rectangle:
            size: self.width, {GROUND}
    GameWorld:
        id: world
        zones: {{'general': 100}}
        size_of_gameworld: 8 * 1024
        system_count: 4
        PositionSystem2D:
            system_id: 'position'
            gameworld: world
            zones: ['general']
        SkeletonSystem:
            system_id: 'skeleton'
            gameworld: world
            zones: ['general']
        Renderer:
            system_id: 'renderer'
            gameworld: world
            zones: ['general']
            size_of_batches: 64
            max_batches: 4
            shader_source: {str(HERE / 'assets/positionshader.glsl')!r}
    Label:
        text: root.text
        color: .2, .08, .16, 1
        size: self.texture_size
        pos: dp(16), root.height - self.height - dp(16)
''')


class Game(Widget):
    text = StringProperty()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.world = self.ids.world
        self.fighter = None
        # One frame later, everything from the kv file is there
        Clock.schedule_once(lambda _: self.world.init_gameworld(
            ['position', 'skeleton', 'renderer'], callback=self.begin))

    def begin(self):
        """KivEnt is ready: load her, and put her on the ground"""
        skeletons = self.world.system_manager['skeleton']
        fighter = skeletons.load_skeleton(
            'fighter', str(HERE / 'assets/fighter.json'))
        for file in sorted((HERE / 'moves').glob('*.json')):
            fighter.load_move(file)
        self.fighter = skeletons.add_character(
            'fighter', (Window.width / 2, GROUND), 'stand', scale=dp(1.3))
        # Which key plays which move
        self.moves = dict(zip(KEYS, (
            name for name in fighter.moves if name not in OWN)))
        self.text = 'Left, right: walk\n' + '\n'.join(
            f'{key}: {name}' for key, name in self.moves.items())
        Window.bind(on_key_down=self.press, on_key_up=self.release)

    def play(self, *args, **more):
        self.world.system_manager['skeleton'].play(
            self.fighter, *args, **more)

    def press(self, _, key, *__):
        entity = self.world.entities[self.fighter]
        if key in (275, 276):       # Right, left
            entity.skeleton.facing = 1 if key == 275 else -1
            self.play('walk')
        elif 0 < key < 128 and chr(key) in self.moves:
            name = self.moves[chr(key)]
            # She takes the sword only for this move
            self.world.system_manager['skeleton'].show(
                self.fighter, 'sword', name == 'slash')
            self.play(name, then=None if name == 'fall' else 'stand')

    def release(self, _, key, *__):
        if key in (275, 276):
            self.play('stand')


class FighterApp(App):
    title = 'The fighter from Movent'

    def build(self):
        return Game()


if __name__ == '__main__':
    FighterApp().run()
