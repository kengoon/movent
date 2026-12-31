title: Troubleshooting
description: Something does not work? Look here.
---
## It doesn't start

### No module named 'kivent_core'

KivEnt isn't installed for this Python. Write the [line that installs Movent](../installation/#install-it-with-one-line) again. If you
made a place for Movent with `venv`, [turn it on](../installation/#it-says-externally-managed-environment) first.

### No matching distribution found for kivent-core

There is no KivEnt for your Python. Write `python --version`. You need 3.11, 3.12, 3.13 or 3.14.

### cannot import name 'skeleton' from 'kivent_skeleton'

The bones aren't built yet, or they were built for another Python. In your own copy of Movent, write this again:

```bash
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ -e ".[dev]"
```

### Movent and kivent-skeleton are mixed up

Both have a folder `kivent_skeleton`. If you installed or removed one after the other, files of the wrong one are there, or some are
missing. For example, your pictures don't change in the game. Remove both, and install only Movent:

```bash
python -m pip uninstall kivent-skeleton movent
python -m pip install --extra-index-url https://kengoon.github.io/kivent/simple/ https://github.com/kengoon/movent/archive/refs/heads/main.zip
```

Your characters and settings stay.

### error: command 'gcc' failed, or Microsoft Visual C++ 14.0 is required

The [C compiler](../installation/#the-c-compiler) is missing.

### Movent.app does nothing on my Mac

Have you moved the folder? Make the app again with `python app/make.py`. If that doesn't help, start `python editor.py` in the
terminal. There you see what is wrong.

### My computer says that it can't check the app

The app isn't signed. [Here](../installation/#is-it-safe) is why, and how you open it.

### The app doesn't start

Look into the newest file in the folder `.kivy/logs` in your home folder. The last lines say what is wrong.
[Send them to me](https://github.com/kengoon/movent/issues), please. On Linux, the app needs OpenGL: `sudo apt install libgl1 libegl1`.

### Movent hangs at the start on Linux

Then the sound of your computer doesn't answer. This happens in virtual machines. Take Movent 0.1.2 or newer: it waits 3 seconds, and
then reaches the sound in another way. Start an older version like this:

```bash
SDL_AUDIODRIVER=alsa ./Movent-Linux*.AppImage
```

Does it still hang? Write `dummy` instead of `alsa`. Then Movent starts without a sound.

### The sound is choppy

In a virtual machine, the sound sometimes comes too late. Close other programs, and it gets better.

### It says: No such file or directory: 'xclip'

That isn't an error of Movent. You only can't paste with the middle button of the mouse. To get it: `sudo apt install xclip`.

## In Movent

### I can't drag the dots

- Is it a character from Rigby2D? Then change its poses in Rigby2D.
- Is **Move the picture** on? Turn it off, and the dots work again.

### She doesn't jump

Turn off **Feet stay on their place**, and then drag the hips up.

### My change is gone when I play it

You changed one pose, and another one comes right after it. Look at the diamonds in the timeline. **Fewer poses** makes it easier.

### The video doesn't open

Movent needs [ffmpeg](../installation/#for-videos-ffmpeg) for videos. Start Movent again after you have installed it.

### I can't save a video

That needs [ffmpeg](../installation/#for-videos-ffmpeg) too. A GIF works without it.

### I don't hear the hit

- Is **Sound when it hits** on? It is on the right, under **The hit**.
- Is there a red part in the timeline? Without it, nothing hits.
- Is the other fighter there? If the move doesn't reach them, there is no sound.

### Some buttons are grey

You can't use them now. For example, **Paste** needs a pose that you have copied before.

## In the game

### I don't see my new move

- Did you click **Save**?
- Start the game again. It loads the moves only at the start.
- Does your game have a key for it? The example game gives every move a key by itself.

### There is no bone 'tail'

The move is for a character with a bone that this one doesn't have.

### The kick goes through the other one

- Did you say [when it hits](../the-hit/)? Movent only writes it down. [Your game has to use it](../hits-in-your-game/).
- Is the red part long enough?

## Nothing helps?

[Write an issue](https://github.com/kengoon/movent/issues). Please tell me:

1. Your computer, and the version of Python
2. What you did
3. The text in the terminal
