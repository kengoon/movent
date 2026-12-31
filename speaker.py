"""Linux: without this, Movent can hang before its first sound. While Kivy opens
the loudspeaker, no other part of Python can run. But PulseAudio works in a thread
of its own, and there SDL tells Kivy: "I found a loudspeaker!" Kivy can't listen,
so both wait for each other forever. We don't need this message, so SDL shouldn't
send it."""
import ctypes
import sys

FOUND, GONE = 0x1100, 0x1101    # SDL's numbers for the two messages
IGNORE = 0


def library():
    """The SDL that Kivy uses. It is loaded already, when there is a window."""
    with open('/proc/self/maps') as file:
        return next(line.split(None, 5)[5].strip() for line in file
                    if 'libSDL2-2' in line)


def prepare():
    """Call this after the window is there, and before the first sound"""
    if not sys.platform.startswith('linux'):
        return False
    try:
        sdl = ctypes.CDLL(library())
        for message in FOUND, GONE:
            sdl.SDL_EventState(message, IGNORE)
    except (OSError, AttributeError, StopIteration):
        from kivy.logger import Logger
        Logger.warning('Movent: SDL is not where it should be. If Movent '
                       'hangs now, start it with SDL_AUDIODRIVER=alsa')
        return False
    return True
