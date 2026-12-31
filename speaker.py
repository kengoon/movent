"""Linux: how can Movent reach the loudspeaker? Kivy asks PulseAudio first. On
some computers it never answers, for example in a virtual machine. Kivy would wait
for it forever, and Movent with it. So a small second program tries it first. If it
hangs, Movent takes the other way, ALSA. If that hangs too, there is no sound."""
import importlib.util
import os
import pathlib
import subprocess
import sys
import time

SECONDS = 3         # So long PulseAudio may need
SECONDS_ALSA = 2
# Bigger pieces of sound, or it is choppy in a virtual machine
ALSA = {'SDL_AUDIODRIVER': 'alsa', 'PIPEWIRE_LATENCY': '2048/48000'}
# Opens the loudspeaker in the same way as Kivy, and closes it again. It ends
# with 0 if that works.
TRY = '''
import ctypes, sys
sdl = ctypes.CDLL(sys.argv[1])
if sdl.SDL_Init(0x10):
    sys.exit(1)
class Wanted(ctypes.Structure):
    _fields_ = [('rate', ctypes.c_int), ('format', ctypes.c_uint16),
                ('channels', ctypes.c_uint8), ('silence', ctypes.c_uint8),
                ('samples', ctypes.c_uint16), ('_', ctypes.c_uint16),
                ('size', ctypes.c_uint32), ('call', ctypes.c_void_p),
                ('data', ctypes.c_void_p)]
wanted = Wanted(44100, 0x8010, 2, 0, 4096)
speaker = sdl.SDL_OpenAudioDevice(None, 0, ctypes.byref(wanted), None, 0)
sdl.SDL_CloseAudioDevice(speaker)
sys.exit(not speaker)
'''
asked = None    # The second program, and when it began


def library():
    """The SDL that came with Kivy, or else the one of the computer"""
    kivy = pathlib.Path(importlib.util.find_spec('kivy').origin).parent
    found = [str(file) for folder in kivy.parent.glob('[Kk]ivy.libs')
             for file in folder.glob('libSDL2-2*')]
    return (found or ['libSDL2-2.0.so.0'])[0]


def attempt(**more):
    """Starts the second program"""
    return subprocess.Popen(
        [sys.executable, '-c', TRY, library()], env={**os.environ, **more},
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)


def answer(program, seconds):
    """How it ended, or None if it hangs. Then it is stopped."""
    try:
        return program.wait(max(seconds, .01))
    except subprocess.TimeoutExpired:
        program.kill()
        program.wait()
        return None


def ask():
    """Starts to try it. The rest of Movent is loaded in the same time."""
    global asked
    # If you say yourself which way to take, Movent does that
    if not sys.platform.startswith('linux') or 'SDL_AUDIODRIVER' in os.environ:
        return
    try:
        asked = attempt(), time.monotonic()
    except OSError:
        asked = None


def wait():
    """Call this before the first sound is loaded. It chooses the way, and gives
    back the one that Kivy has to take, or '' for the normal one."""
    global asked
    if asked:
        program, began = asked
        asked = None
        if answer(program, began + SECONDS - time.monotonic()) is None:
            if answer(attempt(**ALSA), SECONDS_ALSA) == 0:
                os.environ.update(ALSA)
            else:
                os.environ['SDL_AUDIODRIVER'] = 'dummy'     # It only pretends
            from kivy.logger import Logger
            Logger.warning('Movent: PulseAudio does not answer. Movent takes '
                           'this instead: ' + os.environ['SDL_AUDIODRIVER'])
    return os.environ.get('SDL_AUDIODRIVER', '')
