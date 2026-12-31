"""Linux: does the sound answer? On some computers it never does, for example in
a virtual machine. Kivy would wait for it forever, and Movent with it. So a small
second program tries it first. If it hangs, Movent starts without a sound."""
import importlib.util
import os
import pathlib
import subprocess
import sys
import time

SECONDS = 3
# Opens the loudspeaker in the same way as Kivy, and closes it again
TRY = '''
import ctypes, sys
sdl = ctypes.CDLL(sys.argv[1])
if sdl.SDL_Init(0x10) == 0:
    class Wanted(ctypes.Structure):
        _fields_ = [('rate', ctypes.c_int), ('format', ctypes.c_uint16),
                    ('channels', ctypes.c_uint8), ('silence', ctypes.c_uint8),
                    ('samples', ctypes.c_uint16), ('_', ctypes.c_uint16),
                    ('size', ctypes.c_uint32), ('call', ctypes.c_void_p),
                    ('data', ctypes.c_void_p)]
    wanted = Wanted(44100, 0x8010, 2, 0, 4096)
    sdl.SDL_CloseAudioDevice(
        sdl.SDL_OpenAudioDevice(None, 0, ctypes.byref(wanted), None, 0))
'''
asked = None    # The second program, and when it began


def library():
    """The SDL that came with Kivy, or else the one of the computer"""
    kivy = pathlib.Path(importlib.util.find_spec('kivy').origin).parent
    found = [str(file) for folder in kivy.parent.glob('[Kk]ivy.libs')
             for file in folder.glob('libSDL2-2*')]
    return (found or ['libSDL2-2.0.so.0'])[0]


def ask():
    """Starts to try it. The rest of Movent is loaded in the same time."""
    global asked
    if not sys.platform.startswith('linux') or 'SDL_AUDIODRIVER' in os.environ:
        return
    try:
        asked = subprocess.Popen(
            [sys.executable, '-c', TRY, library()], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ), time.monotonic()
    except OSError:
        asked = None


def wait():
    """Call this before the first sound is loaded. False if there is no answer:
    then SDL only pretends to play."""
    global asked
    if not asked:
        return os.environ.get('SDL_AUDIODRIVER') != 'dummy'
    program, began = asked
    asked = None
    try:
        program.wait(max(began + SECONDS - time.monotonic(), .01))
    except subprocess.TimeoutExpired:
        program.kill()
        program.wait()
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
        from kivy.logger import Logger
        Logger.warning('Movent: The sound of this computer does not answer, '
                       'so Movent starts without it')
        return False
    return True
