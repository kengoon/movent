import json
import pathlib

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.uix.widget import Widget

import kivent_core
import kivent_core.systems.position_systems
import kivent_core.systems.renderers
import kivent_skeleton
from kivent_core.managers.resource_managers import texture_manager

texture_manager.load_atlas('assets/fighter.atlas')

Builder.load_string('''
<Game>:
    canvas.before:
        Color:
            rgb: 1, .62, .36
        Rectangle:
            size: self.size
    GameWorld:
        id: world
        zones: {'general': 100}
        size_of_gameworld: 8 * 1024
        system_count: 4
        PositionSystem2D:
            system_id: 'position'
            gameworld: world
            zones: ['general']
        SkeletonSystem:
            id: skeletons
            system_id: 'skeleton'
            update_callback: root.look_for_hits
            gameworld: world
            zones: ['general']
        Renderer:
            system_id: 'renderer'
            gameworld: world
            zones: ['general']
            size_of_batches: 64
            max_batches: 4
            shader_source: 'assets/positionshader.glsl'
''')


class Game(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lady = self.other = None
        self.hits = {}
        self.has_hit = False
        Clock.schedule_once(self.prepare)

    def prepare(self, dt):
        self.ids.world.init_gameworld(
            ['position', 'skeleton', 'renderer'], callback=self.begin)

    def begin(self):
        skeletons = self.ids.skeletons
        fighter = skeletons.load_skeleton('fighter', 'assets/fighter.json')
        for file in pathlib.Path('moves').glob('*.json'):
            fighter.load_move(file)
            data = json.loads(file.read_text('utf-8'))
            if 'hit' in data:
                self.hits[file.stem] = data['hit']
        middle = Window.width / 2
        self.lady = skeletons.add_character(
            'fighter', (middle - 150, 100), 'stand', scale=2)
        self.other = skeletons.add_character(
            'fighter', (middle + 150, 100), 'stand', facing=-1, scale=2)
        Window.bind(on_key_down=self.press)

    def press(self, window, key, *more):
        if key == ord('k'):
            self.has_hit = False
            self.ids.skeletons.play(self.lady, 'kick', then='stand')

    def look_for_hits(self, dt):
        if self.lady is None or self.other is None or self.has_hit:
            return
        now = self.ids.world.entities[self.lady].skeleton
        hit = self.hits.get(now.move)
        if hit is None or not hit['from'] <= now.time <= hit['to']:
            return
        found = self.ids.skeletons.touch(
            self.lady, [hit['with']], self.other, ['head', 'chest', 'belly'])
        if found:
            self.has_hit = True
            print('Hit:', found[1], 'power', hit['power'])
            self.ids.skeletons.play(self.other, 'hit_head', then='stand')


class FighterApp(App):
    def build(self):
        return Game()


if __name__ == '__main__':
    FighterApp().run()
