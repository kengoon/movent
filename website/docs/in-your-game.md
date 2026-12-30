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
    kivent_skeleton/              the bones for KivEnt
```

- Copy `assets` and `moves` from `examples/fighter_game`, or use your own.
- Copy the whole folder `kivent_skeleton` from Movent, after you have
  [built it](../installation/#step-4-build-the-bones).

!!! note "Why do I have to copy it?"
    On Windows and Linux, you don't have to. The bones are a part of KivEnt now, and you can install them:

    ```bash
    python -m pip install --index-url https://kengoon.github.io/kivent/simple/ --no-deps kivent-skeleton
    ```

    Then leave the folder out of your game. For the Mac, there is no ready file yet, so copy the folder there. It is the
    same code.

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
