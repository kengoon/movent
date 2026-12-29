"""The fighter as a game shows him, to compare the editor with"""
import json
import pathlib

from kivy.clock import Clock
from kivy.core.window import Window  # KivEnt needs a window
from kivy.lang import Builder

import kivent_core
import kivent_core.systems.position_systems
import kivent_core.systems.renderers
import kivent_skeleton
from kivent_core.managers.resource_managers import texture_manager

HERE = pathlib.Path(__file__).parent
GAME = HERE.parent / 'examples/fighter_game'
RIGBY = HERE.parent / 'examples/rigby2d_fighter'
FRAME = 1 / 60
texture_manager.load_atlas(str(GAME / 'assets/fighter.atlas'))


class World:
    def __init__(self, bones=GAME / 'assets/fighter.json'):
        self.game = Builder.load_string(f'''
GameWorld:
    zones: {{'general': 20}}
    size_of_gameworld: 8 * 1024
    system_count: 4
    PositionSystem2D:
        system_id: 'position'
        gameworld: root
        zones: ['general']
    SkeletonSystem:
        system_id: 'skeleton'
        gameworld: root
        zones: ['general']
    Renderer:
        system_id: 'renderer'
        gameworld: root
        zones: ['general']
        size_of_batches: 64
        max_batches: 2
        shader_source: {str(GAME / 'assets/positionshader.glsl')!r}
''')
        Clock.tick()
        self.game.init_gameworld(['position', 'skeleton', 'renderer'],
                                 callback=lambda: None)
        Clock.unschedule(self.game.update)
        self.system = self.game.system_manager['skeleton']
        skeleton = self.system.load_skeleton(
            'fighter', str(bones))
        for file in (GAME / 'moves').glob('*.json'):
            skeleton.load_move(file)

    def add(self):
        return self.game.entities[self.system.add_character(
            'fighter', (500, 0), 'stand')]

    def play(self, entity, *args, **more):
        self.system.play(entity.entity_id, *args, **more)
