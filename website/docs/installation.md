title: Installation
description: Get Movent on your computer, step by step.
---
## What you need

- **Python 3.11, 3.12, 3.13 or 3.14.** Get it from [python.org](https://www.python.org/downloads/).
- **A C compiler.** It is a program that builds other programs. One small part of Movent, the bones, is
  built on your computer.
- **Git**, to get the files. Or [load them as a ZIP](https://github.com/kengoon/movent/archive/refs/heads/main.zip)
  and unpack it.

### The C compiler

| Your computer | What to do |
|---|---|
| Mac | Write `xcode-select --install` in the terminal, and click **Install**. |
| Windows | Install the [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/). Choose **Desktop development with C++** when it asks. |
| Linux | On Ubuntu or Debian: `sudo apt install build-essential libgl1-mesa-dev` |

## Install Movent

Open a terminal. On Windows, it is called **PowerShell**.

### Step 1: Get the files

```bash
git clone https://github.com/kengoon/movent.git
cd movent
```

- `git clone` copies Movent from the internet into the new folder `movent`.
- `cd movent` goes into that folder. All other commands are written there.

### Step 2: Make an environment

```bash
python -m venv .venv
```

This makes the folder `.venv`. Everything Movent needs goes in there, and nothing else on your computer
changes. If your computer doesn't know `python`, write `python3`.

Now turn it on. On a Mac or on Linux:

```bash
source .venv/bin/activate
```

On Windows:

```powershell
.venv\Scripts\activate
```

You see `(.venv)` at the start of the line. Turn it on again each time you open a new terminal.

### Step 3: Install what it needs

```bash
python -m pip install -r requirements.txt
```

This installs Kivy, which draws the window, and a few helpers.

```bash
python -m pip install --index-url https://kengoon.github.io/kivent/simple/ kivent-core
```

This installs KivEnt, the game engine. The long address is the
[place for its test builds](https://kengoon.github.io/kivent/), because KivEnt 3 isn't on PyPI yet.

### Step 4: Build the bones

```bash
python setup.py build_ext --inplace
```

This is what the C compiler is for. It takes a moment, and may show some warnings. They are okay.

### Step 5: Start it

```bash
python editor.py
```

She kicks, and then you see this:

![The start of Movent: two characters to choose from](start.webp)

Click **fighter_game**. That's it!

## With uv

[uv](https://docs.astral.sh/uv/) does the same, and is faster. In the folder `movent`:

```bash
uv venv --python 3.13
uv pip install -r requirements.txt
uv pip install --index-url https://kengoon.github.io/kivent/simple/ kivent-core
uv run --no-project python setup.py build_ext --inplace
uv run --no-project python editor.py
```

- `uv venv` makes the environment, and gets Python 3.13 if you don't have it.
- `uv pip install` installs the same things as above.
- `uv run --no-project` runs something in this environment. You don't have to turn it on.

## A real app on a Mac

If you have Xcode, Movent can become an app with its own icon:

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

```bash
git pull
python -m pip install -r requirements.txt
python setup.py build_ext --inplace
```

Your moves, settings and drafts stay.

Something doesn't work? Look at [Troubleshooting](../troubleshooting/).
