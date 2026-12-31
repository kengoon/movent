title: Use it in your game
description: What your game needs, and how it plays the moves.
---
Do you want to write a game from the first line? Then do the tutorial
[Play it in KivEnt](../../tutorials/play-it-in-kivent/). This page is for looking things up.

## What goes into the folder of your game

```text
my_game/
    main.py
    assets/
        fighter.json              bones, parts and touch areas
        fighter.atlas             where every part is in the picture
        fighter.png               the picture
        positionshader.glsl       tells the graphics card how to draw
    moves/
        stand.json
        kick.json                 one file for each move
```

- Copy `assets` and `moves` from `fighter_game`, or use your own.
- If you installed Movent, `fighter_game` is in the folder `Movent` in your home folder. In your own copy of the code, it is in `examples`.

## What Python needs

The [one line that installs Movent with pip](../installation/#install-it-with-one-line) also installs KivEnt and the bones, `kivent_skeleton`. You
don't have to copy anything else.

Don't install `kivent-skeleton` into the same Python. It has the same folder, and [the last one replaces the other](../installation/#install-it-with-one-line).

Does a friend only want to play your game, without Movent? On Windows and Linux, `kivent-skeleton` alone is enough:

```bash
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ kivent-skeleton
```

It can't play [pictures that change](../pictures-that-change/) yet. For the Mac, there is no ready file yet. In both cases, your friend
needs the line that installs Movent.

## Load the character

```python
texture_manager.load_atlas('assets/fighter.atlas')
fighter = skeletons.load_skeleton('fighter', 'assets/fighter.json')
for file in pathlib.Path('moves').glob('*.json'):
    fighter.load_move(file)
```

- `load_atlas` loads the picture. Do this first.
- `load_skeleton` loads the bones. `'fighter'` is the name you give them.
- `load_move` loads one move. The loop does it for every file in `moves`.

## Put her into the world

```python
lady = skeletons.add_character(
    'fighter', (400, 100), 'stand', facing=1, scale=2)
```

- `'fighter'` is the name from `load_skeleton`.
- `(400, 100)` is the point on the ground between her feet.
- `'stand'` is the move she starts with.
- `facing=1` looks to the right, and `facing=-1` to the left.
- `scale=2` makes her twice as big.
- `lady` is her number. You need it for everything else.

## Play a move

```python
skeletons.play(lady, 'kick', then='stand')
```

She kicks, and then she stands. She goes from one move to the next smoothly, also in the middle of a move.

## Give her the sword, or a hat

```python
skeletons.show(lady, 'sword', True)
skeletons.show(lady, 'hat', False)
```

`True` shows it, and `False` hides it.

More about it: [The skeleton system](../skeleton-system/) and [Hits in your game](../hits-in-your-game/).
