title: For developers
description: How Movent is made, and how you can help.
---
## Run the tests

```bash
python -m pip install pytest
python -m pytest tests
```

They open small windows for a moment. Your settings and your drafts are not touched.

`test_player.py` checks that the website shows her moves like KivEnt. It needs [Node](https://nodejs.org), and is left out without it.

## The files

| File | What it does |
|---|---|
| `editor.py` | The window, the start and the menus |
| `stage.py` | The fighter in the middle, and her dots |
| `editing.py` | Poses, undo and saving, without a window |
| `character.py`, `asking.py` | Find the files of a character, and ask for what is missing |
| `rigby2d.py`, `rig.py` | Read an export of Rigby2D |
| `areas.py` | The touch areas: make, drag and delete them |
| `extras.py` | Hits and touch areas for an export |
| `send.py` | Sends a move or a whole character into a game |
| `partner.py` | The other fighter, and if a move reaches |
| `playing.py` | Plays a move, or several in a row, step by step |
| `hearing.py` | The sound when it hits |
| `pictures.py` | Puts new pictures into the atlas |
| `film.py` | Saves a move as a GIF or a video |
| `behind.py` | Photos and videos |
| `drafts.py`, `settings.py` | Keep your work and your settings |
| `kick.py`, `splash.py` | The fighter of the start and the icon, and her kick |
| `widgets/` | Buttons, lists, dialogs and the timeline |
| `kivent_skeleton/` | The bones for KivEnt, in Cython |
| `examples/make_fighter.py` | Draws the example fighter, and writes her moves |
| `icon/make.py`, `sounds/make.py` | Make the icon and the sounds |
| `website/` | This website |

## Use the widgets in your own tool

Copy the folder `widgets` into your project. It only needs Kivy. This shows all of them:

```bash
python -m widgets
```

[Its README](https://github.com/kengoon/movent/blob/main/widgets/README.md) explains every widget.

## Change the bones

After a change in `kivent_skeleton/skeleton.pyx`, build it again:

```bash
python setup.py build_ext --inplace
```

## Change this website

```bash
python -m pip install -r website/requirements.txt
python website/build.py --serve
```

- The first line installs what builds the pages.
- The second line builds them, checks all links, and shows them at `http://localhost:8000`.

The docs are in `website/docs`, the tutorials in `website/tutorials`, and the news in `website/blog`. They are Markdown files. A new page
also needs a line in the list at the top of `website/build.py`.

All pictures and videos are made by a program:

```bash
python website/make_media.py
```

It opens Movent, clicks by itself, and records the window. It needs ffmpeg.

## Send your change

1. Make a fork on GitHub, and a new branch.
2. Change something, and run the tests.
3. Open a pull request, and say in one or two sentences what it is for.
