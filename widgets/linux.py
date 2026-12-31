"""The part that talks to Linux, for a window without its usual title bar. It
only needs Python itself. On other systems, everything here says False.

Kivy can't do all of it. It uses SDL for the window, and SDL uses X11. So this
asks SDL which window it is, and tells X11 to move it."""
import ctypes
import functools
import sys

X11 = 2             # SDL's number for it
MOVE = 8            # What _NET_WM_MOVERESIZE can do
RELEASE = 5         # A button of the mouse goes up
MESSAGE = 33
WATCHERS = 1 << 19 | 1 << 20    # Who manages the windows listens to these
Window = Atom = ctypes.c_ulong


class Info(ctypes.Structure):
    """What SDL knows about the window"""
    _fields_ = [('version', ctypes.c_uint8 * 3), ('system', ctypes.c_int),
                ('display', ctypes.c_void_p), ('window', Window),
                ('_', ctypes.c_char * 128)]


class Message(ctypes.Structure):
    _fields_ = [('type', ctypes.c_int), ('serial', ctypes.c_ulong),
                ('sent', ctypes.c_int), ('display', ctypes.c_void_p),
                ('window', Window), ('kind', Atom), ('format', ctypes.c_int),
                ('data', ctypes.c_long * 5), ('_', ctypes.c_long * 24)]


class Button(ctypes.Structure):
    _fields_ = [('type', ctypes.c_int), ('serial', ctypes.c_ulong),
                ('sent', ctypes.c_int), ('display', ctypes.c_void_p),
                ('window', Window), ('root', Window), ('below', Window),
                ('time', ctypes.c_ulong), ('x', ctypes.c_int),
                ('y', ctypes.c_int), ('x_root', ctypes.c_int),
                ('y_root', ctypes.c_int), ('state', ctypes.c_uint),
                ('button', ctypes.c_uint), ('same', ctypes.c_int),
                ('_', ctypes.c_long * 24)]


def careful(ask):
    """If something is missing, the answer is False, and nothing breaks"""
    @functools.wraps(ask)
    def careful_ask(*args):
        if not sys.platform.startswith('linux'):
            return False
        try:
            return ask(*args)
        except (OSError, AttributeError, LookupError):
            return False
    return careful_ask


@functools.lru_cache(1)
def libraries():
    """The SDL that Kivy has loaded already, and X11"""
    with open('/proc/self/maps') as file:
        sdl = next(line.split(None, 5)[5].strip() for line in file
                   if 'libSDL2-2' in line)
    sdl, x11 = ctypes.CDLL(sdl), ctypes.CDLL('libX11.so.6')
    sdl.SDL_GL_GetCurrentWindow.restype = ctypes.c_void_p
    sdl.SDL_GetWindowPosition.argtypes = [ctypes.c_void_p] * 3
    sdl.SDL_GetWindowWMInfo.argtypes = ctypes.c_void_p, ctypes.c_void_p
    x11.XDefaultRootWindow.argtypes = ctypes.c_void_p,
    x11.XDefaultRootWindow.restype = Window
    x11.XInternAtom.argtypes = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    x11.XInternAtom.restype = Atom
    x11.XGetWindowProperty.argtypes = (
        ctypes.c_void_p, Window, Atom, ctypes.c_long, ctypes.c_long,
        ctypes.c_int, Atom, *[ctypes.c_void_p] * 5)
    x11.XFree.argtypes = ctypes.c_void_p,
    x11.XFlush.argtypes = ctypes.c_void_p,
    x11.XUngrabPointer.argtypes = ctypes.c_void_p, ctypes.c_ulong
    x11.XSendEvent.argtypes = (ctypes.c_void_p, Window, ctypes.c_int,
                               ctypes.c_long, ctypes.c_void_p)
    return sdl, x11


def our_window():
    """X11, its display, and the number of our window"""
    sdl, x11 = libraries()
    info = Info()
    sdl.SDL_GetVersion(info.version)
    window = sdl.SDL_GL_GetCurrentWindow()
    if not window or not sdl.SDL_GetWindowWMInfo(
            window, ctypes.byref(info)) or info.system != X11:
        raise LookupError('This is not a window of X11')
    return x11, info.display, info.window


def words(x11, display, window, name):
    """A list that is written on a window"""
    kind, size, count, left = (Atom(), ctypes.c_int(), ctypes.c_ulong(),
                               ctypes.c_ulong())
    found = ctypes.POINTER(Atom)()
    x11.XGetWindowProperty(
        display, window, x11.XInternAtom(display, name, 0), 0, 4096, 0, 0,
        *(ctypes.byref(one) for one in (kind, size, count, left, found)))
    if not found:
        return []
    answer = found[:count.value] if size.value == 32 else []
    x11.XFree(found)
    return answer


@careful
def can_move():
    """Does this Linux move a window if the window asks for it? If not, it has
    to keep its usual title bar."""
    x11, display, _ = our_window()
    root = x11.XDefaultRootWindow(display)
    return x11.XInternAtom(display, b'_NET_WM_MOVERESIZE', 0) in words(
        x11, display, root, b'_NET_SUPPORTED')


@careful
def is_big():
    """If the window fills the screen"""
    x11, display, window = our_window()
    return x11.XInternAtom(
        display, b'_NET_WM_STATE_MAXIMIZED_VERT', 0) in words(
        x11, display, window, b'_NET_WM_STATE')


@careful
def drag(right, down):
    """From now on, the window follows the mouse until its button goes up. right
    and down: where in the window it went down, from the upper left corner."""
    sdl, _ = libraries()
    x11, display, window = our_window()
    root = x11.XDefaultRootWindow(display)
    x, y = ctypes.c_int(), ctypes.c_int()
    sdl.SDL_GetWindowPosition(sdl.SDL_GL_GetCurrentWindow(), ctypes.byref(x),
                              ctypes.byref(y))
    x, y = x.value + int(right), y.value + int(down)
    x11.XUngrabPointer(display, 0)      # The mouse was ours until now
    message = Message(
        type=MESSAGE, display=display, window=window, format=32,
        kind=x11.XInternAtom(display, b'_NET_WM_MOVERESIZE', 0),
        data=(x, y, MOVE, 1, 1))
    x11.XSendEvent(display, root, 0, WATCHERS, ctypes.byref(message))
    # We won't hear when the button goes up. Without this, the next click
    # would be lost.
    up = Button(type=RELEASE, display=display, window=window, root=root,
                x_root=x, y_root=y, state=1 << 8, button=1, same=1)
    x11.XSendEvent(display, window, 0, 0, ctypes.byref(up))
    x11.XFlush(display)
    return True
