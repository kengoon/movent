title: Play it in KivEnt
description: Write a small game from an empty file. Every line is explained.
---
**What you will learn:** how to load the fighter in KivEnt, and how to play your moves.

![She kicks in your own game](my_game.webp)

You need to know a little Python for this, and Movent [installed with pip](../../docs/installation/#install-it-with-one-line). That one line
also brings KivEnt and the bones, so your game finds them. Do you have only the app, or used uv? Then write the line with pip now.

## Step 1: Make the folder

Make a new folder with the name `my_game`. Copy these two folders into it:

| Copy this from `fighter_game` | What it is |
|---|---|
| `assets` | Her bones and her picture |
| `moves` | Her moves, and the ones you made |

If you installed Movent, `fighter_game` is in the folder `Movent` in your home folder. In your own copy of the code, it is in `examples`.

Now make an empty file `main.py` in it:

```text
my_game/
    assets/
    moves/
    main.py
```

## Step 2: Import what you need

Open `main.py` in your editor, and write:

```python
import pathlib

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.uix.widget import Widget
```

- `pathlib` finds files. We need it for the moves.
- `App` is the program itself.
- `Clock` does something a bit later.
- `Window` is the window. It tells us which key is pressed.
- `Builder` reads the layout that we write in kv.
- `Widget` is a thing on the screen. Our game will be one.

Below that:

```python
import kivent_core
import kivent_core.systems.position_systems
import kivent_core.systems.renderers
import kivent_skeleton
from kivent_core.managers.resource_managers import texture_manager
```

- `kivent_core` is the game engine.
- `position_systems` remembers where everybody is.
- `renderers` draws them.
- `kivent_skeleton` moves the bones.
- `texture_manager` loads pictures.

## Step 3: Load her picture

```python
texture_manager.load_atlas('assets/fighter.atlas')
```

An atlas is one big picture with all the parts of her body. The file `fighter.atlas` says where each part is, and it loads
`fighter.png` by itself.

## Step 4: Build the world

```python
Builder.load_string('''
<Game>:
    canvas.before:
        Color:
            rgb: 1, .62, .36
        Rectangle:
            size: self.size
''')
```

- `Builder.load_string` reads kv from a text.
- `<Game>:` means: this is how a `Game` looks. We write the class `Game` later.
- `canvas.before` is drawn first, so it is behind everything.
- `Color` is orange here: red `1`, green `.62` and blue `.36`.
- `Rectangle` fills the whole window with it.

Now add the world. Write this **before** the last three quotation marks, with four spaces in front of `GameWorld`:

```yaml
    GameWorld:
        id: world
        zones: {'general': 100}
        size_of_gameworld: 8 * 1024
        system_count: 4
```

- `GameWorld` is where everything of KivEnt lives.
- `id: world` is its name, so that we can find it.
- `zones` is a piece of memory with a name. There is space for 100 things in `general`.
- `size_of_gameworld` is how much memory it may use: 8 times 1024 kilobytes, and that is 8 megabytes.
- `system_count` is how many systems there can be. We have three.

And now the three systems. They have eight spaces in front, because they are inside of the world:

```yaml
        PositionSystem2D:
            system_id: 'position'
            gameworld: world
            zones: ['general']
```

This one remembers where everybody is. `system_id` is its name, `gameworld` is the world it belongs to, and `zones` is the memory it
uses.

```yaml
        SkeletonSystem:
            id: skeletons
            system_id: 'skeleton'
            gameworld: world
            zones: ['general']
```

This one moves the bones. It also has an `id`, because we will need it in Python.

```yaml
        Renderer:
            system_id: 'renderer'
            gameworld: world
            zones: ['general']
            size_of_batches: 64
            max_batches: 4
            shader_source: 'assets/positionshader.glsl'
```

This one draws. KivEnt draws many things at once, in a **batch**. `size_of_batches` is how big one is, in kilobytes, and
`max_batches` is how many there can be. `shader_source` is a small program for the graphics card. It is in the folder that you copied.

## Step 5: Write the game

Below the kv text, without spaces in front:

```python
class Game(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lady = None
        Clock.schedule_once(self.prepare)
```

- `class Game(Widget)` is the `Game` from the kv text.
- `__init__` runs when the game is made.
- `super().__init__(**kwargs)` lets Kivy do its part first.
- `self.lady` will be the fighter. There is nobody yet, so it is `None`.
- `Clock.schedule_once(self.prepare)` calls `prepare` a moment later. Then everything from the kv text is there.

```python
    def prepare(self, dt):
        self.ids.world.init_gameworld(
            ['position', 'skeleton', 'renderer'], callback=self.begin)
```

- `self.ids.world` is the `GameWorld` with `id: world`.
- `init_gameworld` starts it. The list has the names of our three systems.
- `callback=self.begin` means: call `begin` when you are ready.
- `dt` is the time that has passed. `Clock` always gives it to us, but we don't need it.

## Step 6: Load her bones and her moves

```python
    def begin(self):
        skeletons = self.ids.skeletons
        fighter = skeletons.load_skeleton('fighter', 'assets/fighter.json')
        for file in pathlib.Path('moves').glob('*.json'):
            fighter.load_move(file)
```

- `skeletons` is the system that moves the bones. It is shorter to write.
- `load_skeleton` loads the bones, and calls them `'fighter'`.
- `pathlib.Path('moves').glob('*.json')` finds all files in `moves` that end with `.json`.
- `load_move` loads each one. The name of the file is the name of the move, so `kick.json` is `'kick'`.

## Step 7: Put her on the ground

This is still in `begin`:

```python
        self.lady = skeletons.add_character(
            'fighter', (Window.width / 2, 100), 'stand', scale=2)
        Window.bind(on_key_down=self.press)
```

- `add_character` makes her. `'fighter'` is the name of the bones.
- `(Window.width / 2, 100)` is the place of her feet: in the middle of the window, and 100 pixels above the bottom.
- `'stand'` is her first move.
- `scale=2` makes her twice as big.
- `Window.bind` means: when a key is pressed, call `press`.

## Step 8: Let her kick

```python
    def press(self, window, key, *more):
        if key == ord('k'):
            self.ids.skeletons.play(self.lady, 'kick', then='stand')
        if key == ord('j'):
            self.ids.skeletons.play(self.lady, 'jump_kick', then='stand')
```

- `key` is a number. `ord('k')` is the number of the letter K.
- `*more` takes everything else that Kivy tells us. We don't need it.
- `play` starts a move. `then='stand'` means that she stands again afterwards.
- <kbd>J</kbd> plays `jump_kick` from [tutorial 2](../jump-kick/). If you don't have it, leave out the last two lines.

## Step 9: Start it

```python
class FighterApp(App):
    def build(self):
        return Game()


if __name__ == '__main__':
    FighterApp().run()
```

- `FighterApp` is the program. `build` gives it what is in the window: our game.
- The last two lines start it, but only if you start this file.

In the terminal, go into your folder, and start your game:

```bash
cd my_game
python main.py
```

Press <kbd>K</kbd>. She kicks, in a game that you wrote yourself!

## The whole code

<< my_game.py

## If it doesn't work

- **There is no such file 'assets/fighter.atlas':** start the game in the folder `my_game`.
- **KeyError: 'jump_kick':** you don't have this move. Copy it into `moves`, or press only <kbd>K</kbd>.
- **No module named 'kivent_skeleton':** Movent isn't installed for this Python. Write the [line with pip](../../docs/installation/#install-it-with-one-line) again.

Do you want somebody to feel the kick? Go on with [Hits in your game](../../docs/hits-in-your-game/).
