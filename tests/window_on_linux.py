"""Tries the window without its usual title bar on a real Linux desktop. A
robot moves the mouse, and looks at what happens to the window.

    sudo apt install xvfb openbox metacity xdotool x11-utils
    xvfb-run -a -s '-screen 0 1280x900x24' python tests/window_on_linux.py openbox

With a number behind the name, it only tries the first drag, so many times.
Without the name of a window manager, it uses the one that runs already. Then
don't touch your mouse for half a minute. With MOVENT_PICTURES=folder, it saves
what it sees."""
import os
import pathlib
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
PICTURES = os.environ.get('MOVENT_PICTURES')
PROGRAM = '''
import os, sys
sys.path.insert(0, sys.argv[1])
from kivy.config import Config
for name, value in (('borderless', 1), ('minimum_width', 1),
                    ('minimum_height', 1), ('width', 560), ('height', 320)):
    Config.set('graphics', name, value)
Config.set('input', 'mouse', 'mouse,disable_multitouch')
from kivy.app import App
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.clock import Clock
from widgets import frame, linux, open_window

drag = linux.drag

def tell(*place):
    print('drag', place, drag(*place), flush=True)
linux.drag = tell

ROOT = """
BoxLayout:
    orientation: 'vertical'
    TitleBar:
        FlatButton:
            text: 'Save'
            on_release: print('saved', flush=True)
        Caption:
            text: 'Movent'
    Widget:
"""

class Test(App):
    no = True

    def build(self):
        Window.bind(on_request_close=self.closing)
        return Builder.load_string(ROOT)

    def on_start(self):
        open_window(700, 400, (300, 200))
        Clock.schedule_once(self.ready, 1.5)

    def ready(self, _):
        print('own', frame.own, flush=True)
        frame.bind(big=lambda _, big: print('big', big, flush=True))

    def closing(self, *_, **__):
        print('asked', flush=True)
        self.no, no = False, self.no
        return no       # The first time, the program says no

Test().run()
print('ended', flush=True)
'''


def run(*command):
    return subprocess.run(command, capture_output=True, text=True,
                          check=True).stdout


class Robot:
    def __init__(self):
        self.log = open('window.txt', 'w')
        program = pathlib.Path(tempfile.mkdtemp()) / 'program.py'
        program.write_text(PROGRAM)     # Kivy wants a file
        self.program = subprocess.Popen(
            [sys.executable, str(program), str(HERE.parent)],
            stdout=self.log, stderr=subprocess.STDOUT,
            env={**os.environ, 'KIVY_NO_ARGS': '1', 'KIVY_NO_FILELOG': '1'})
        self.wrong = []

    def said(self):
        return pathlib.Path('window.txt').read_text().splitlines()

    def until(self, what, ask, seconds=10):
        """Waits until it is true, and writes it down if it never is"""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if ask():
                print('yes:', what, flush=True)
                return True
            if self.program.poll() is not None:
                break       # Nothing can change any more
            time.sleep(.1)
        print('NO: ', what, self.place(), flush=True)
        self.wrong.append(what)
        return False

    def find(self):
        # Not run(): there may be none yet, and that is no error
        found = subprocess.run(
            ['xdotool', 'search', '--onlyvisible', '--pid',
             str(self.program.pid)], capture_output=True, text=True).stdout
        self.window = found.split()[-1] if found.split() else ''
        return self.window

    def place(self):
        """x, y, width and height"""
        if not self.window:
            return 0, 0, 0, 0
        lines = dict(line.split('=') for line in run(
            'xdotool', 'getwindowgeometry', '--shell', self.window).split())
        return tuple(int(lines[name]) for name in ('X', 'Y', 'WIDTH', 'HEIGHT'))

    def go(self, x, y):
        run('xdotool', 'mousemove', str(x), str(y))
        time.sleep(.15)

    def click(self, x, y, times=1):
        self.go(x, y)
        run('xdotool', 'click', '--repeat', str(times), '--delay', '120', '1')

    def pull(self, x, y, right, down):
        self.go(x, y)
        run('xdotool', 'mousedown', '1')
        for part in range(1, 11):
            self.go(x + right * part // 10, y + down * part // 10)
        run('xdotool', 'mouseup', '1')
        time.sleep(.3)

    def picture(self, name):
        if PICTURES:
            pathlib.Path(PICTURES).mkdir(parents=True, exist_ok=True)
            run('import', '-window', 'root', f'{PICTURES}/{name}.png')

    def buttons(self):
        """Minimize, zoom and close, from the right"""
        x, y, width, _ = self.place()
        return [(x + width - 23 - 32 * i, y + 22) for i in (2, 1, 0)]


def again(manager, times):
    """Is the first drag after a start always as good?"""
    wrong = 0
    for _ in range(times):
        robot = Robot()
        robot.window = ''
        if robot.until('it is there', lambda: 'own True' in robot.said(), 40):
            robot.find()
            x, y, *_ = robot.place()
            robot.pull(x + 350, y + 22, 100, 50)
            robot.until('the first drag moves it', lambda: abs(
                robot.place()[0] - x - 100) < 15 and abs(
                robot.place()[1] - y - 50) < 15, 2)
        if robot.wrong:
            wrong += 1
            print('\n'.join(robot.said()[-6:]))
        robot.program.kill()
        robot.program.wait()
    print(f'{manager}: {wrong} of {times} went wrong')
    return bool(wrong)


def main(manager, times=0):
    if manager:
        subprocess.Popen([manager], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        time.sleep(2)
    if times:
        return again(manager, times)
    robot = Robot()
    robot.window = ''
    name = manager or 'desktop'
    if not robot.until('the bar is the title bar',
                       lambda: 'own True' in robot.said(), 40):
        print('\n'.join(robot.said()[-30:]))
        return 1
    robot.find()
    x, y, width, height = robot.place()
    borders = run('xprop', '-id', robot.window, '_NET_FRAME_EXTENTS')
    print(borders.strip(), (x, y, width, height))
    robot.picture(name + '_window')

    for i, (right, down) in enumerate([(120, 90), (-90, -60)] * 2 + [(80, 50)]):
        x, y, *_ = robot.place()
        robot.pull(x + 350, y + 22, right, down)
        robot.until(f'dragging the bar moves it, {i + 1}', lambda: abs(
            robot.place()[0] - x - right) < 15 and abs(
            robot.place()[1] - y - down) < 15, 2)
    robot.until('and it keeps its size',
                lambda: robot.place()[2:] == (width, height))
    x, y, *_ = robot.place()
    robot.click(x + 30, y + 22)
    robot.until('the first click after it is not lost',
                lambda: 'saved' in robot.said())

    robot.pull(x + width - 2, y + height - 2, 80, 60)
    robot.until('pulling a corner changes the size', lambda: abs(
        robot.place()[2] - width - 80) < 15 and abs(
        robot.place()[3] - height - 60) < 15)

    before = robot.place()
    robot.click(before[0] + 350, before[1] + 22, 2)
    robot.until('a double-click makes it big',
                lambda: robot.place()[2] > 1200 and robot.said()[-1] ==
                'big True')
    robot.picture(name + '_big')
    robot.click(*robot.buttons()[1])
    robot.until('its button makes it small again',
                lambda: robot.place()[2:] == before[2:] and
                robot.said()[-1] == 'big False')

    robot.click(*robot.buttons()[0])
    robot.until('minimize hides it', lambda: 'IsViewable' not in run(
        'xwininfo', '-id', robot.window))
    run('xdotool', 'windowmap', robot.window)
    run('xdotool', 'windowactivate', robot.window)
    robot.until('it comes back', lambda: 'IsViewable' in run(
        'xwininfo', '-id', robot.window))
    time.sleep(1)

    robot.click(*robot.buttons()[2])
    robot.until('close asks the program first',
                lambda: robot.said().count('asked') == 1)
    time.sleep(1)
    robot.until('and the program may say no',
                lambda: robot.program.poll() is None)
    robot.click(*robot.buttons()[2])
    robot.until('then it closes', lambda: robot.program.poll() is not None)
    if robot.wrong:
        print('\n'.join(robot.said()[-30:]))
    if robot.program.poll() is None:
        robot.program.kill()
    return bool(robot.wrong)


if __name__ == '__main__':
    name, times, *_ = *sys.argv[1:], '', 0
    sys.exit(main(name, int(times or 0)))
