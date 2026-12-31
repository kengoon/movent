title: The start
description: Choose a character, or find one in other folders.
---
![The start of Movent](start.webp)

First, a small window shows a kick with a sound. Click on it if you don't want to wait.

Then you see cards. Each one is a character:

- **Your game** in blue: you make moves here.
- **From Rigby2D** in yellow: you get it ready for a game here.

You see the characters you opened before, the ones in folders next to Movent, and the two examples.

## My character is not in the list

Click **My character is not in the list...**, and go into the folder of your game.

Movent looks in the usual places first:

| It looks for | Usual place |
|---|---|
| The bones | `assets/`, any `.json` file with bones in it |
| The moves | `moves/ninja/` or `moves/`, if the bones are in `ninja.json` |
| The atlas | Next to the bones, with the same name: `ninja.atlas` |

If it finds everything, it opens the character. If not, it asks you only for the missing part. It
remembers your answer, so it asks only once.

If your game has several characters, it asks which one you want.

## Open a character at once

Write the folder behind the command, and you don't need to choose:

```bash
movent ../my_game
```

`../my_game` means: the folder `my_game`, next to the folder where your terminal is.
