"""
Asks macOS for things that Kivy doesn't have: round corners, and a title bar
that you can see through. It talks to macOS with ctypes, which is a part of
Python, so nothing has to be installed.

Every function returns False if macOS says no, and on Windows and Linux.
"""
import ctypes
import sys

FULL_SCREEN, BEHIND_TITLE = 1 << 14, 1 << 15    # Parts of a window's style
TITLE_HIDDEN, NO_LINE, UNIFIED = 1, 1, 3
LEFT_DOWN, LEFT_DRAGGED = 1, 6
ALL_WINDOWS, NOW = 1, 2     # How a program comes to the front

Id, Text = ctypes.c_void_p, ctypes.c_char_p
Yes, Whole, Size = ctypes.c_bool, ctypes.c_long, ctypes.c_double


class Box(ctypes.Structure):
    _fields_ = [(name, Size) for name in ('x', 'y', 'width', 'height')]


class Point(ctypes.Structure):
    _fields_ = [('x', Size), ('y', Size)]


objc = None
if sys.platform == 'darwin':
    try:
        objc = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
        for name, gives, takes in (
                ('objc_getClass', Id, [Text]),
                ('sel_registerName', Id, [Text]),
                ('object_getClass', Id, [Id]),
                ('objc_allocateClassPair', Id, [Id, Text, ctypes.c_size_t]),
                ('objc_registerClassPair', None, [Id]),
                ('class_addMethod', Yes, [Id, Id, Id, Text]),
                ('class_respondsToSelector', Yes, [Id, Id])):
            function = getattr(objc, name)
            function.restype, function.argtypes = gives, takes
    except (OSError, AttributeError):
        objc = None


class No(Exception):
    """macOS doesn't know this"""


def tell(thing, message, *values, gives=None):
    """Sends a message to a thing of macOS. values are pairs: kind, value. It
    asks first if the thing knows the message, because macOS would end the
    whole program if it doesn't."""
    name = objc.sel_registerName(message.encode())
    if not thing or not objc.class_respondsToSelector(
            objc.object_getClass(thing), name):
        raise No(message)
    kinds, values = zip(*values) if values else ((), ())
    call = ctypes.CFUNCTYPE(gives, Id, Id, *kinds)(
        ctypes.cast(objc.objc_msgSend, Id).value)
    return call(thing, name, *values)


def kind(name):
    return objc.objc_getClass(name.encode())


def new_class(name, methods):
    """A class of our own, so that macOS can call our functions. methods: the
    function of every message, and the kinds of its values as macOS writes
    them."""
    new = objc.objc_allocateClassPair(kind('NSObject'), name.encode(), 0)
    if not new:
        raise No(name)
    for message, (function, kinds) in methods.items():
        objc.class_addMethod(
            new, objc.sel_registerName(message.encode()),
            ctypes.cast(function, Id), kinds.encode())
    objc.objc_registerClassPair(new)
    return new


def window():
    """The window of Kivy"""
    ours = kind('SDLWindow')
    windows = tell(tell(kind('NSApplication'), 'sharedApplication',
                        gives=Id), 'windows', gives=Id)
    for i in range(tell(windows, 'count', gives=Whole)):
        one = tell(windows, 'objectAtIndex:', (Whole, i), gives=Id)
        # Its class can get another name in full screen
        if ours and tell(one, 'isKindOfClass:', (Id, ours), gives=Yes):
            return one
    raise No('window')


def careful(function):
    """If something goes wrong, the answer is False, and not an error"""
    def run(*args, **kwargs):
        if objc is None:
            return False
        try:
            return function(*args, **kwargs)
        except (No, OSError, ValueError, ctypes.ArgumentError):
            return False
    run.__doc__ = function.__doc__
    return run


@careful
def round_corners(radius):
    """For a window without a title bar. 0 makes them square again."""
    one = window()
    view = tell(one, 'contentView', gives=Id)
    tell(view, 'setWantsLayer:', (Yes, True))
    layer = tell(view, 'layer', gives=Id)
    if radius:
        color = tell(kind('NSColor'), 'clearColor', gives=Id)
    else:
        color = tell(kind('NSColor'), 'windowBackgroundColor', gives=Id)
    tell(layer, 'setCornerRadius:', (Size, radius))
    tell(layer, 'setMasksToBounds:', (Yes, bool(radius)))
    tell(one, 'setBackgroundColor:', (Id, color))
    tell(one, 'setOpaque:', (Yes, not radius))
    tell(one, 'setHasShadow:', (Yes, True))
    tell(one, 'invalidateShadow')
    return True


@careful
def come_to_front():
    """While a program starts, SDL puts the Dock in front for a moment, and a
    new macOS doesn't always let the program come back. Then its window is
    behind the others. Don't ask before if it is in front: the program hears of
    the Dock too late, and would say yes."""
    tell(window(), 'orderFrontRegardless')
    return tell(
        tell(kind('NSRunningApplication'), 'currentApplication', gives=Id),
        'activateWithOptions:', (ctypes.c_ulong, ALL_WINDOWS | NOW), gives=Yes)


@careful
def is_full_screen():
    return bool(tell(window(), 'styleMask', gives=Whole) & FULL_SCREEN)


toolbar, begun = None, False


@careful
def modern_title_bar():
    """Our own drawing goes up behind the title bar, and only its three buttons
    are left. In full screen there is no title bar."""
    global toolbar, begun
    one = window()
    style = tell(one, 'styleMask', gives=Whole)
    if style & FULL_SCREEN:
        tell(one, 'setToolbar:', (Id, None))
        return True
    if toolbar is None:
        # An empty toolbar makes the title bar higher, and macOS puts the three
        # buttons into the middle of it
        toolbar = tell(tell(kind('NSToolbar'), 'alloc', gives=Id), 'init',
                       gives=Id)
    tell(one, 'setTitlebarAppearsTransparent:', (Yes, True))
    # macOS would move the window by itself here, even if you drag a button.
    # drag() does it only for the empty parts.
    tell(one, 'setMovable:', (Yes, False))
    tell(one, 'setTitleVisibility:', (Whole, TITLE_HIDDEN))
    tell(one, 'setToolbarStyle:', (Whole, UNIFIED))
    tell(one, 'setTitlebarSeparatorStyle:', (Whole, NO_LINE))
    if not style & BEHIND_TITLE:
        before = tell(one, 'frame', gives=Box)
        tell(one, 'setStyleMask:', (Whole, style | BEHIND_TITLE))
        if begun:
            # It comes back from full screen. The window would get shorter by
            # the usual title bar, every time.
            tell(one, 'setFrame:display:', (Box, before), (Yes, True))
    tell(one, 'setToolbar:', (Id, toolbar))
    begun = True
    return True


@careful
def usual_title_bar():
    """Back to the usual one, for example if only a part has worked"""
    one = window()
    style = tell(one, 'styleMask', gives=Whole)
    for message, *value in (
            ('setToolbar:', (Id, None)),
            ('setTitlebarAppearsTransparent:', (Yes, False)),
            ('setTitleVisibility:', (Whole, 0)),
            ('setMovable:', (Yes, True)),
            ('setStyleMask:', (Whole, style & ~BEHIND_TITLE))):
        try:
            tell(one, message, *value)
        except No:
            pass
    return True


@careful
def dark(on):
    """The edge of the window and its buttons fit to dark or light colors"""
    name = b'NSAppearanceNameDarkAqua' if on else b'NSAppearanceNameAqua'
    text = tell(kind('NSString'), 'stringWithUTF8String:', (Text, name),
                gives=Id)
    look = tell(kind('NSAppearance'), 'appearanceNamed:', (Id, text),
                gives=Id)
    tell(window(), 'setAppearance:', (Id, look))
    return True


@careful
def double_click_time():
    return tell(kind('NSEvent'), 'doubleClickInterval', gives=Size)


@careful
def own_icon():
    """In a real app, the Dock shows the icon of the app. Kivy has put a picture
    over it, and that one doesn't change with the look of the Mac. This takes
    it away. False if the program was started with Python."""
    bundle = tell(kind('NSBundle'), 'mainBundle', gives=Id)
    name = tell(bundle, 'bundleIdentifier', gives=Id)
    name = name and tell(name, 'UTF8String', gives=ctypes.c_char_p)
    # The Python from python.org is an app too, with an icon of its own
    if not name or name.startswith(b'org.python.'):
        return False
    tell(tell(kind('NSApplication'), 'sharedApplication', gives=Id),
         'setApplicationIconImage:', (Id, None))
    return True


def press(one):
    """A press of the left button, where the mouse is now"""
    place = tell(one, 'mouseLocationOutsideOfEventStream', gives=Point)
    now = tell(tell(kind('NSProcessInfo'), 'processInfo', gives=Id),
               'systemUptime', gives=Size)
    return tell(
        kind('NSEvent'), 'mouseEventWithType:location:modifierFlags:timestamp:'
        'windowNumber:context:eventNumber:clickCount:pressure:',
        (Whole, LEFT_DOWN), (Point, place), (Whole, 0), (Size, now),
        (Whole, tell(one, 'windowNumber', gives=Whole)), (Id, None),
        (Whole, 0), (Whole, 1), (ctypes.c_float, 1), gives=Id)


@careful
def drag():
    """The window follows the mouse until its button is released. Call it when
    the mouse moves with the button down."""
    if not tell(kind('NSEvent'), 'pressedMouseButtons', gives=Whole) & 1:
        return False        # It was so quick that it is over
    one = window()
    # macOS wants its own event, if it still has it
    event = tell(tell(kind('NSApplication'), 'sharedApplication', gives=Id),
                 'currentEvent', gives=Id)
    if not event or tell(event, 'type', gives=Whole) not in (
            LEFT_DOWN, LEFT_DRAGGED):
        event = press(one)
    tell(one, 'performWindowDragWithEvent:', (Id, event))
    return True


@careful
def zoom():
    """The same as a double-click on a usual title bar"""
    tell(window(), 'performZoom:', (Id, None))
    return True
