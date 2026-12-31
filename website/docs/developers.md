title: For developers
description: How Movent is made, and how you can help.
---
## Run the tests

```bash
python -m pytest tests
```

They open small windows for a moment. Your settings and your drafts are not touched.

`test_player.py` checks that the website shows her moves like KivEnt. It needs [Node](https://nodejs.org), and is left out without it.

## Build the app

```bash
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ -e ".[app]"
python app/build.py
```

Or with uv, in one line:

```bash
uv run --python 3.14 --extra app python app/build.py
```

- `.[app]` gets [KivyForge](https://github.com/ElliotGarbus/kivyforge). It puts Movent, Python and all packages into one app. You need Python 3.14 for this.
- `app/build.py` makes it for your own computer: a `.dmg`, a setup file or an AppImage. You find it in `app/ready`.
- On Windows, you also need [Inno Setup](https://jrsoftware.org/isinfo.php). On Linux, you need Docker.
- On Linux, it makes two files: for normal computers and for ARM. The ARM part is built in a computer that Docker only plays. Turn that on
  once with `docker run --privileged --rm tonistiigi/binfmt --install arm64`. Don't need ARM? Delete `"aarch64"` in
  `app/pyproject.toml`.

## Make a release

1. Write the new version into `pyproject.toml`, and push it.
2. On GitHub, open **Releases**, and click **Draft a new release**.
3. Make a tag with the version, for example `v1.0`. Write what is new.
4. Click **Publish release**.

GitHub builds the app for Mac, Windows, Linux and Linux on ARM, and tries each one. It also tries the Windows app on a Windows computer
with ARM. If all of them work, it adds them to the release, and the website
gets the new links. A **pre-release** gets its apps too, but the website keeps the version before.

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
| `speaker.py` | Keeps Movent from hanging on Linux when it opens the loudspeaker |
| `programs.py` | Puts Movent into the list of programs on Linux, if you say yes |
| `pictures.py` | Puts new pictures into the atlas |
| `film.py` | Saves a move as a GIF or a video |
| `behind.py` | Photos and videos |
| `drafts.py`, `settings.py` | Keep your work and your settings |
| `kick.py`, `splash.py` | The fighter of the start and the icon, and her kick |
| `widgets/` | Buttons, lists, dialogs and the timeline |
| `kivent_skeleton/` | The bones for KivEnt, in Cython |
| `examples/make_fighter.py` | Draws the example fighter, and writes her moves |
| `pyproject.toml` | What Movent needs, and its version |
| `start.py` | The command `movent` |
| `places.py` | Where the settings and the characters are |
| `app/build.py` | Builds the app for the computer it runs on |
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
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ -e ".[dev]"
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
