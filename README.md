<div align="center">

<img src="icon/movent.png" width="150" alt="The icon of Movent: a fighter with a ponytail in front of a big orange sun">

# Movent

**Make your KivEnt fighters move.**

Movent is a free pose editor for the [KivEnt](https://github.com/kivy/kivent) game engine.<br>
You drag dots. Your fighter punches, kicks and jumps. Your game plays it.

[**Website**](https://kengoon.github.io/movent/) ·
[**Download**](https://kengoon.github.io/movent/download/) ·
[**Tutorials**](https://kengoon.github.io/movent/tutorials/) ·
[**Docs**](https://kengoon.github.io/movent/docs/) ·
[**Try her live**](https://kengoon.github.io/movent/demos/)

[![Tests](https://github.com/kengoon/movent/actions/workflows/tests.yml/badge.svg)](https://github.com/kengoon/movent/actions/workflows/tests.yml)
[![App](https://github.com/kengoon/movent/actions/workflows/app.yml/badge.svg)](https://github.com/kengoon/movent/actions/workflows/app.yml)
![Python 3.11 to 3.14](https://img.shields.io/badge/python-3.11%20to%203.14-3776ab)
![Kivy 2.3](https://img.shields.io/badge/kivy-2.3-ff7a3d)
![License: MIT](https://img.shields.io/badge/license-MIT-2b8354)

<img src="website/media/splash.gif" width="640" alt="Movent starts: a fighter winds up, turns, and kicks high in front of the sun">

</div>

## A move is only a few poses

Say how your fighter stands at the start, in the middle and at the end. Movent makes everything in
between. This is a jump kick, made from nothing:

<img src="website/media/jump_kick.gif" width="860" alt="A new move is made: the hips are dragged up, the foot is dragged forward, and the fighter plays the jump kick">

1. Click **+**, and give your move a name.
2. Click on a time in the timeline.
3. Drag the dots. The knees and the elbows bend by themselves.
4. Press the space bar, and watch her jump.
5. Click **Save**. The move is in your game.

## What you can do

| | |
|---|---|
| **Drag the dots** | Hips, waist, head, hands, elbows, knees and feet. The feet can stay on the ground while the body moves. |
| **Let it explode** | Choose how fast she goes to the next pose: even, slow start, slow end or explode. |
| **See if it reaches** | Put another fighter in front of her. Movent says where the kick hits, or how much is missing. |
| **Swap front and back** | One click, and the same kick is done with the other leg. |
| **Go closer** | Turn the mouse wheel, and small things such as fists are easy to drag. |
| **Change several poses at once** | Choose some diamonds with Shift. What you change in one pose, changes in all of them. |
| **Say when it hits** | Choose the hand, the foot or the sword, and how hard it is. Your game reads it from the same file. |
| **Play a combo** | Jab, cross, kick: play up to four moves in a row, and see if they fit together. |
| **Open a fist** | A pose can show another picture, for example an open hand. You can add your own drawings. |
| **Hear it hit** | A deep punch, or the metal of the sword, exactly when the move reaches. |
| **Show it to others** | Save a move as a GIF or a video with two clicks. |
| **Copy a real move** | Put a video behind your fighter, and drag the dots onto the person. |
| **Touch areas** | Say where the body can be hit: drag simple shapes on the fighter. |
| **Bring your Rigby2D character** | Open the export, add the hits and the touch areas, and send everything to your game with one click. |
| **Never lose your work** | Undo as often as you like. If the computer stops, Movent asks if you want your work back. |
| **Feel at home** | Light and dark like your computer. On a Mac, it has a real menu bar. |

<table>
<tr>
<td width="50%"><img src="website/media/editor_dark.webp" alt="Movent in dark colors: the fighter in the middle, her moves on the left and the timeline below"></td>
<td width="50%"><img src="website/media/editor_light.webp" alt="The same window in light colors"></td>
</tr>
<tr>
<td align="center">Dark ...</td>
<td align="center">... and light</td>
</tr>
<tr>
<td><img src="website/media/video_copy.webp" alt="A video of a person in purple trousers is behind the fighter, and the dots are on the person"></td>
<td><img src="website/media/areas.webp" alt="The fighter with colored touch areas. The foot that hits is red"></td>
</tr>
<tr>
<td align="center">Copy a move from a video</td>
<td align="center">Say where the body can be hit</td>
</tr>
</table>

## Install it

**[Download the app](https://kengoon.github.io/movent/download/)** for Mac, Windows or Linux, also for Linux on ARM. Everything is
inside, so you don't need Python. The page says how to open it the first time.

All versions are in the [releases](https://github.com/kengoon/movent/releases).

### Or with Python

This is for you if you like the terminal, or if your Mac has an Intel chip. One line installs everything:

```bash
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ https://github.com/kengoon/movent/archive/refs/heads/main.zip
```

Then start it:

```bash
movent
```

Click **fighter_game**. She is waiting for you.

The first address is KivEnt, which isn't on PyPI yet, so this is a ready-made [test build](https://kengoon.github.io/kivent/).
You need [Python](https://www.python.org/downloads/) 3.11 to 3.14, and a C compiler, because one small part of Movent is built on
your computer:

| Your computer | How you get a C compiler |
|---|---|
| Mac | `xcode-select --install` |
| Windows | [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/), with **Desktop development with C++** |
| Linux | `sudo apt install build-essential libgl1-mesa-dev` |

Does pip say "externally-managed-environment"? [Here is what to do](https://kengoon.github.io/movent/docs/installation/#it-says-externally-managed-environment).

<details>
<summary><b>Do you like uv?</b></summary>

It gets Python for you too:

```bash
uv tool install --index https://kengoon.github.io/kivent/simple/ https://github.com/kengoon/movent/archive/refs/heads/main.zip
movent
```

</details>

<details>
<summary><b>Do you want to change the code?</b></summary>

```bash
git clone https://github.com/kengoon/movent.git
cd movent
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ -e ".[dev]"
movent
```

With uv, `uv run movent` in that folder does the last two lines.

</details>

<details>
<summary><b>An icon for your own copy, on a Mac</b></summary>

With Xcode on your Mac, this makes a `Movent.app` that starts the code of this folder:

```bash
python app/make.py
```

It works only on the Mac that made it. To give Movent to a friend, use the download.

</details>

To make moves from videos, you also need [ffmpeg](https://ffmpeg.org/download.html).

## Play it in your game

The example `fighter_game` is a small, complete KivEnt game. If you installed Movent with pip, start it like this:

```bash
python $HOME/Movent/fighter_game/main.py
```

In your own copy of the code, it is `examples/fighter_game/main.py`.

<img src="website/media/game.gif" width="560" alt="The fighter kicks, punches, swings a sword, bows and walks in the example game">

Make a move in Movent, save it, and start the game again. Your move has a key of its own. These are the
lines that load the fighter:

```python
texture_manager.load_atlas('assets/fighter.atlas')
fighter = skeletons.load_skeleton('fighter', 'assets/fighter.json')
for file in pathlib.Path('moves').glob('*.json'):
    fighter.load_move(file)
```

The tutorial [Play it in KivEnt](https://kengoon.github.io/movent/tutorials/play-it-in-kivent/)
builds a game from an empty file, and explains every line.

## Your character from Rigby2D

[Rigby2D](https://rigby2d.com) is a free editor where you draw characters on bones and animate them.
Movent opens its export (**File > Export > JSON + atlas**) and gets it ready for KivEnt:

```text
Rigby2D                  Movent                        your KivEnt game
draw, bones, moves  -->  hits, touch areas, send  -->  load and play
```

Movent never changes the files of Rigby2D. For now, Rigby2D is the only rig editor that Movent reads.

## What comes next

- [ ] Real work on Windows and Linux, and not only tests
- [ ] A signed app, so that your computer doesn't warn you

Do you miss something else? [Tell me](https://github.com/kengoon/movent/issues).

## Help to make it better

Reports, ideas and pull requests are welcome. In [your own copy of the code](https://kengoon.github.io/movent/docs/installation/#to-change-the-code), this runs the tests:

```bash
python -m pytest tests
```

| Folder or file | What is in it |
|---|---|
| `editor.py`, `stage.py` | The window, and the fighter in the middle |
| `editing.py` | Poses, undo and saving, without a window |
| `partner.py` | The other fighter, and if a move reaches |
| `playing.py`, `hearing.py`, `film.py` | Play moves, their sound, and save them as a GIF or a video |
| `speaker.py` | Keeps Movent from hanging on Linux when it opens the loudspeaker |
| `programs.py` | Puts Movent into the list of programs on Linux, if you say yes |
| `pictures.py` | Puts new pictures into the atlas |
| `rigby2d.py`, `rig.py`, `extras.py`, `send.py` | Everything for characters from Rigby2D |
| `widgets/` | Buttons, lists and the timeline. They only need Kivy, and you can [use them in your own tools](widgets/README.md). |
| `kivent_skeleton/` | The bone system for KivEnt |
| `examples/` | The fighter, her game, and her export of Rigby2D. `make_fighter.py` draws her. |
| `website/` | The website and the docs |

The [page for developers](https://kengoon.github.io/movent/docs/developers/) explains more.

## License

[MIT](LICENSE). The moves you make with Movent are yours.

The font is [Inter](https://rsms.me/inter/), under the [SIL Open Font License](widgets/fonts/OFL.txt).
