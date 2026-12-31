"""A small window without a title bar, while a program starts."""
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty

from . import mac
from .base import Drawn, write
from .theme import theme
from .titlebar import frame


class Splash(Drawn):
    """
    Shows a **title**, a **text** and a line that grows for some **seconds**.
    Then it calls on_done. A click or a key ends it early. Make your own class,
    and draw a picture in **draw_art**. **since** helps things to appear slowly.

    The window needs these lines before Kivy makes it:

        Config.set('graphics', 'borderless', 1)
        Config.set('graphics', 'minimum_width', 1)     # Or Kivy warns
        Config.set('graphics', 'minimum_height', 1)
        Config.set('graphics', 'width', 560)
        Config.set('graphics', 'height', 320)

    and **open_window** in on_done, to get the real window.

    **sounds** says which sound file begins at which second. They follow the
    time of the picture, so they fit even if the start of the program is slow.
    """
    sounds = {}
    volume = NumericProperty(.7)
    EARLY = .02     # A sound needs a moment until you hear it
    title = StringProperty()
    text = StringProperty()
    seconds = NumericProperty(1.8)
    time = NumericProperty(0)
    redraw_on = 'title', 'text', 'time'
    __events__ = 'on_done',

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.waiting = self.load_sounds()
        self.playing = []
        self.clock = Clock.schedule_interval(self.tick, 0)
        if Window.borderless:
            mac.round_corners(14)       # Only on a Mac
            mac.come_to_front()
        Window.bind(on_key_down=self.skip)

    def load_sounds(self):
        """(second, sound), the first one first. Without a loudspeaker, or if a
        file is gone, the program starts without a sound."""
        found = []
        for second, file in sorted(self.sounds.items()):
            try:
                sound = SoundLoader.load(str(file))
            except Exception:
                sound = None
            if sound:
                sound.volume = self.volume
                found.append((second, sound))
        return found

    def tick(self, dt):
        # The first pictures of a program can be slow
        self.time = min(self.time + min(dt, .04), self.seconds)
        # macOS says no at first. Later you may have gone to another program.
        if Window.borderless and self.time < .3:
            mac.come_to_front()
        while self.waiting and self.time >= self.waiting[0][0] - self.EARLY:
            sound = self.waiting.pop(0)[1]
            sound.play()
            self.playing.append(sound)
        if self.time >= self.seconds:
            self.finish()       # The last sound may go on

    def skip(self, *_):
        """A click or a key. In the first moment it was meant for the window
        that was there before."""
        if self.time > .4 and self.clock:
            for sound in self.playing:
                sound.stop()
            self.finish()
        return True

    def finish(self):
        if self.clock:
            self.clock.cancel()
            self.clock = None
            Window.unbind(on_key_down=self.skip)
            self.dispatch('on_done')

    def on_touch_down(self, touch):
        return self.skip()

    def on_done(self):
        pass

    def since(self, start, long):
        """From 0 to 1: how much of something is over that begins at start and
        takes so long. Fast first, and slow at its end."""
        part = min(max((self.time - start) / long, 0), 1)
        return 1 - (1 - part) ** 3

    def draw_art(self):
        """Draw your picture here"""

    def draw_words(self, ink=None, muted=None):
        """The title and the text slide in from the left"""
        for text, color, up, size, bold, start in (
                (self.title, ink or theme.TEXT, 14, 30, True, .05),
                (self.text, muted or theme.MUTED, -20, 13, False, .2)):
            part = self.since(start, .5)
            write(text, self.x + dp(36) - dp(26) * (1 - part),
                  self.center_y + dp(up), size, theme.faded(color, part),
                  bold=bold)

    def draw(self):
        Color(*theme.BACK)
        Rectangle(pos=self.pos, size=self.size)
        self.draw_art()
        self.draw_words()
        for color, part in (theme.LINE, 1), (
                theme.ACCENT, self.time / self.seconds):
            Color(*color)
            Rectangle(pos=self.pos, size=(self.width * part, dp(3)))
        # At the end it goes into the color of the real window
        left = self.seconds - self.time
        if left < .16:
            Color(*theme.faded(theme.BACK, 1 - left / .16))
            Rectangle(pos=self.pos, size=self.size)


def open_window(width, height, least=None, modern=True):
    """Makes the small window a usual one, with a title bar. Its middle stays
    where it was. least: the smallest size it can have. modern: on a Mac
    and on Linux, the TitleBar of your program becomes the title bar."""
    old_width, old_height = Window.system_size
    left, top = Window.left, Window.top
    Window.hide()
    mac.round_corners(0)
    Window.borderless = False
    Window.system_size = width, height

    def place(_):
        Window.left = max(left + (old_width - width) // 2, 0)
        Window.top = max(top + (old_height - height) // 2, 0)
        if least:
            Window.minimum_width, Window.minimum_height = least
        if modern:
            frame.begin()
        Window.show()
        Window.raise_window()
    # Kivy changes the window in the next picture
    Clock.schedule_once(place, .05)
