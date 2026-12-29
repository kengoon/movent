title: Send it to your game
description: One move, or the whole character.
---
The green button **Send to the game...** is there for characters from Rigby2D. The first time, Movent asks for the folder
of your game.

## Send one move

Do this if the fighter in your game has the same bones, and only needs the move.

![Movent asks for the name of the move in the game](ask_send.webp)

1. Open the move, and say [when it hits](../the-hit/).
2. Click **Send to the game...**.
3. Write its name in the game, and click **Send**.

Movent checks first if the move fits. For example, the game needs the same bones. If something is wrong, it says so, and writes
nothing.

If the game already has a move with this name, Movent asks. The old one goes into `moves/backup`.

## Send the whole character

Do this if your game doesn't have this character yet.

![Movent asks for the name of the character in the game](ask_send_all.webp)

1. Click **Send to the game...**, and then **Whole character...**.
2. Write a name, for example `ninja`, and click **Send**.

Movent writes these files into your game:

| File | What is in it | Your game loads it with |
|---|---|---|
| `assets/ninja.png` | The picture | It comes with the atlas |
| `assets/ninja.atlas` | Where every part is in the picture | `load_atlas` |
| `assets/ninja.json` | Bones, parts and touch areas | `load_skeleton` |
| `moves/ninja/*.json` | One file for each move, with its hit | `load_move` |

At the end, it shows the lines that load the character. Click **Copy the lines**, and paste them into your game.

![The lines for your game](code_lines.webp)

```python
texture_manager.load_atlas('assets/ninja.atlas')
ninja = skeletons.load_skeleton(
    'ninja', 'assets/ninja.json')
for file in pathlib.Path('moves/ninja').glob('*.json'):
    ninja.load_move(file)
```

- `load_atlas` loads the picture, and where every part of the body is in it.
- `load_skeleton` loads the bones, and calls them `ninja`. `skeletons` is the skeleton system of your game.
- The `for` line goes through all files in `moves/ninja` that end with `.json`.
- `load_move` loads one move. Its name is the name of the file.

## You changed the character?

Export it in Rigby2D, and send it again with the same name. The old files are kept in folders with the name `backup`.

Movent never replaces a character that it didn't send. If you changed a sent file yourself, use another name.

## Another game

Click **Send to the game...**, and then **Other game...**.
