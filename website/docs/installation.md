title: Installation
description: Get Movent on your computer, step by step.
---
There are two ways:

| | Good for |
|---|---|
| [The app](#the-app) | Everybody. You download one file, and don't need Python. |
| [With Python](#with-python) | You like the terminal, want to change the code, or your Mac has an Intel chip. |

## The app

Go to the [download page](../../download/). It sees which computer you have, and shows the right file.

### On a Mac

1. Open **Movent-Mac.dmg**. A small window opens.
2. Drag **Movent** onto **Applications**.
3. Open Movent. The first time, your Mac says that it can't check it. Click **Done**.
4. Open **System Settings > Privacy & Security**, go down, and click **Open Anyway**.

You need a Mac with an Apple chip, and macOS 11 or newer.

### On Windows

1. Open **Movent-Windows.exe**.
2. Windows may show a blue window. Click **More info**, and then **Run anyway**.
3. Click **Next** and **Install**. After that, Movent is in the Start menu.

You need Windows 10 or 11 with 64 bit. **Does your computer have an ARM processor**, for example a Snapdragon? Then take the same file.
It runs on Windows 11, but not on Windows 10. Windows translates it while it runs, so it's a bit slower than on other computers.

### On Linux

1. Which processor do you have? Write `uname -m` in the terminal.
    - `x86_64`: most computers. Take **Movent-Linux.AppImage**.
    - `aarch64`: ARM, for example a Raspberry Pi 4 or 5 with a 64 bit system. Take **Movent-Linux-ARM.AppImage**.
2. Click on the file with the right button, open **Properties**, and allow it to run as a program.
3. Double-click it. This one file is all of Movent.
4. Movent asks: **Add Movent to your programs?** Click **Add it**. Then you find Movent in the list of your programs, and from the next
   start on, it has its own icon. If you put the file into another folder later, start it there once.

To take it out of the list again, click **Remove from your programs** on the start screen. If you delete the file of the app, it
disappears from the list by itself.

Or in the terminal, here for `x86_64`:

```bash
chmod +x Movent-Linux.AppImage
./Movent-Linux.AppImage
```

### Is it safe?

Your computer warns you because the app isn't signed. A signature costs money every year, and Movent is free. The warning doesn't mean
that something bad was found.

The app is built by GitHub from the open code, and everybody can [watch how](https://github.com/kengoon/movent/actions/workflows/app.yml).
Only download it from the page of Movent.

### Where are my characters?

At the first start, Movent makes the folder `Movent` in your home folder. The two examples are in it, and you can change them.
Put the folders of your own characters there too, and Movent finds them.

To play your moves in a game, you need [Python and KivEnt](../in-your-game/). To make moves, you don't.

### Get a newer app

Download it again, and install it in the same way. Your characters and settings stay.

## With Python

You need two things first:

- **Python 3.11, 3.12, 3.13 or 3.14.** Get it from [python.org](https://www.python.org/downloads/).
- **A C compiler.** It is a program that builds other programs. One small part of Movent, the bones, is
  built on your computer.

### The C compiler

| Your computer | What to do |
|---|---|
| Mac | Write `xcode-select --install` in the terminal, and click **Install**. |
| Windows | Install the [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/). Choose **Desktop development with C++** when it asks. |
| Linux | On Ubuntu or Debian: `sudo apt install build-essential libgl1-mesa-dev` |

### Install it with one line

Open a terminal. On Windows, it is called **PowerShell**. Write this line:

```bash
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ https://github.com/kengoon/movent/archive/refs/heads/main.zip
```

- `python -m pip install` installs a program. If your computer doesn't know `python`, write `python3`.
- `--extra-index-url` and the first address say where KivEnt is, the game engine. This is the
  [place for its test builds](https://kengoon.github.io/kivent/), because KivEnt 3 isn't on PyPI yet.
- The second address is Movent.

pip gets everything else by itself, and builds the bones. That takes a moment.

!!! warning "Do you already have kivent-skeleton?"
    Movent brings its own copy of the bones, in the folder `kivent_skeleton`. The package `kivent-skeleton` of KivEnt uses a folder with
    the same name. In one Python, the one you install last replaces the other, and pip doesn't tell you. So use only one of them there, or
    install Movent [with uv](#with-uv), which gives it a place of its own. [This repairs it](../troubleshooting/#movent-and-kivent-skeleton-are-mixed-up).

### Start it

```bash
movent
```

She kicks, and then you see this:

![The start of Movent: two characters to choose from](start.webp)

Click **fighter_game**. That's it!

### It says "externally-managed-environment"

Some computers, for example with Ubuntu or Homebrew, don't let pip change their own Python. Then make a place only for Movent first:

```bash
python3 -m venv ~/movent-python
source ~/movent-python/bin/activate
```

- The first line makes the folder `movent-python`. Everything goes in there, and nothing else on your computer changes.
- The second line turns it on. Do that again each time you open a new terminal.

Now write the line from above again.

## With uv

[uv](https://docs.astral.sh/uv/) needs one line too. It gets Python if you don't have it, and makes the place for Movent by itself:

```bash
uv tool install --index https://kengoon.github.io/kivent/simple/ https://github.com/kengoon/movent/archive/refs/heads/main.zip
```

Then start it with `movent`. You still need [the C compiler](#the-c-compiler).

## To change the code

Get the files, and install them so that Movent uses your own copy:

```bash
git clone https://github.com/kengoon/movent.git
cd movent
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ -e ".[dev]"
```

- `git clone` copies Movent from the internet into the new folder `movent`, and `cd movent` goes into it.
- `-e` means that Movent runs from this folder. Change a file, start `movent` again, and you see it.
- `.[dev]` is this folder, with pytest for the tests.

With uv, one line in that folder does all of it, and starts Movent:

```bash
uv run movent
```

In your own copy, the settings and drafts stay in the folder `movent`.

## An icon for your own copy, on a Mac

If you have Xcode, the Movent in your folder can get an icon that you click:

```bash
python app/make.py
```

- Double-click **Movent.app** in the folder.
- To keep it in the Dock, click its icon there with the right button, and choose
  **Options > Keep in Dock**.
- It uses the code in this folder. If you move the folder, make the app again.
- It works only on the Mac that made it, so you can't give it to a friend.

## For videos: ffmpeg

You only need it if you want to [copy moves from a video](../photo-or-video/), or [save a move as a video](../gif-or-video/).
A GIF works without it.

| Your computer | Command |
|---|---|
| Mac | `brew install ffmpeg` |
| Windows | `winget install ffmpeg` |
| Linux | `sudo apt install ffmpeg` |

## Get a newer Movent

| How you installed it | What to do |
|---|---|
| With pip | Write the [same line](#install-it-with-one-line) again, with `--upgrade` after `install` |
| With uv | `uv tool upgrade movent --reinstall` |
| Your own copy | `git pull`, and then the [line with `-e`](#to-change-the-code) again |

Your moves, settings and drafts stay.

## From your own copy to the app

Did you use Movent from a folder with its code before? The app has its own settings, and doesn't know your characters yet. Click
**My character is not in the list...** at the start, and choose the folder.

Something doesn't work? Look at [Troubleshooting](../troubleshooting/).
