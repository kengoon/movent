# Widgets

Widgets for tools that look like Rigby2D or Blender. They only need Kivy. There are no pictures:
everything is drawn with lines and boxes.

**To use them in another project, copy this folder into it.** Nothing else is needed.

The font is [Inter](https://rsms.me/inter/). It is in the folder `fonts`, together with its license. To use another one, change
`FONT` and the two files in `theme.py`. For your own labels, write `font_name: 'Inter'`.

See all of them:

```bash
python -m widgets
```

Use them in kv after this line in your program:

```python
import widgets
```

| Widget | What it is | The important properties |
|---|---|---|
| `FlatButton` | A button | `text`, `icon`, `kind`: `normal`, `primary`, `good`, `quiet` |
| `IconToggle` | A button that stays down | the same, and `active` |
| `SwitchRow` | A text with a switch | `text`, `active` |
| `Choice` | A few options next to each other | `options`, `value` |
| `Select` | A list that opens | `options`, `value` |
| `ColorsButton` | A list with: like my computer, light, dark | |
| `ValueBar` | A number that you drag | `text`, `value`, `min`, `max`, `step`, `unit` |
| `TextField` | One line of text | `value` |
| `ItemList` | A list that scrolls | `items`, `value`, `icon` |
| `Section` | A group that folds | `title`, `opened`, `shown` |
| `Card` | A big button with a text | `title`, `text`, `note`, `icon`, `badge` |
| `Bar` | A panel in one color | `line`: a thin line on one side; `tone` |
| `TitleBar` | The bar at the top. On a Mac and on Linux it is also the title bar of the window | |
| `Caption` | One line of text | `text`, `tone`: the name of a color in the theme |
| `Words` | A text with several lines | `text`, `tone` |
| `Dialog` | A small window that asks something | `title`, `text` |
| `FileDialog` | Chooses a file or a folder | `endings`, `path` |
| `Timeline` | Time with keys | `time`, `length`, `keys`, `links`, `chosen`, `span` |
| `Splash` | A small window without a title bar, while a program starts | `title`, `text`, `seconds` |
| `Viewport` | A field with a grid to draw in | `zoom`, `origin` |

An example:

```yaml
ValueBar:
    text: 'Speed'
    min: 0
    max: 200
    on_change: app.speed = args[1]
```

- `text` is written on the bar.
- `min` and `max` are the smallest and the biggest number.
- `on_change` is called when somebody drags it. `args[1]` is the new number. If your program sets
  `value`, `on_change` is **not** called.

Every widget with `on_change` works like this. Buttons have `on_release`, as in Kivy. Buttons,
switches, bars and lists can also have a `tip`: a text that appears when the mouse stays above them.

- **Colors and sizes** are all in `theme.py`. Change them there. Every color has two values: dark
  and light.
- **Light or dark:** `theme.choose('system')` looks like the computer, and changes together with it.
  It works on macOS, Windows and Linux. `theme.choose('light')` and `theme.choose('dark')` always
  stay the same. Everything on the screen changes at once. In kv, get the colors with
  `#:import theme widgets.base.theme`.
- **A modern title bar on a Mac and on Linux:** put a `TitleBar` at the top of your program. On a Mac, the
  red, yellow and green buttons sit on top of it. On Linux, it draws the three buttons itself, on
  the right. You can drag the window by its empty parts, and double-click
  zooms. Turn it on when your program has started:

  ```python
  from widgets import frame

  class MyApp(App):
      def on_start(self):
          frame.begin()
  ```

  - `frame` is the frame of the window.
  - `begin` asks the computer to hide the usual title bar. If it says no, and on Windows, you keep the usual title bar, and `TitleBar` is a bar without a gap on the left.
  - If you use `open_window` after a splash screen, it does this for you.
  - `mac.py` is the part that talks to macOS, and `linux.py` the one that talks to Linux. They
    only need Python itself.
- **A menu bar on a Mac:** the menus at the top of the screen. On Windows and Linux nothing happens.

  ```python
  from widgets import HELP, LINE, Item, menu_bar

  class MyApp(App):
      def on_start(self):
          menu_bar('My program', {
              'File': [
                  Item('Open...', self.ask),
                  LINE,
                  Item('Save', self.save, key='s', when=self.can_save)],
              HELP: [Item('How does it work?', self.help)]})
  ```

  - `menu_bar` makes the menus. First comes the name of your program, then every menu and its items.
  - `Item` is one line: what you read, and the function it calls.
  - `LINE` is a thin line between two groups.
  - `key='s'` shows Cmd S in the menu. Your program still has to listen to the key itself, like on
    Windows and Linux.
  - `when` is a function. If it returns `False`, the item is grey.
  - `HELP` is the Help menu. It is always the last one.
- **A splash screen:** `Splash` in `splash.py` tells you the lines you need. `splash.py` of
  Movent is an example with a picture that moves. `sounds = {.5: 'boom.wav'}` in your class plays
  this file after half a second, and `volume` is how loud it is, from 0 to 1.
- **Icons** are in `icons.py`. Each one is a few lines on a field of 24 x 24, so you can add your own.
- **Your own widget:** make a class from `Drawn`, and draw it in `draw` with `box`, `write` and
  `draw_icon`. Write in `redraw_on` which properties change how it looks.
