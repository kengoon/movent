title: Quick start
description: Change your first pose, and see it in a game.
---
You need Movent on your computer. If it isn't there yet, [install it](../installation/) first.

## 1. Open the fighter

Start Movent. With the app, click its icon. With Python, write this in the folder of Movent:

```bash
python editor.py
```

Click **fighter_game**.

## 2. Watch a kick

Click **kick** on the left, and press the space bar. Press it again to stop.

## 3. Change it

1. Click on a diamond in the timeline. A diamond is a pose.
2. Drag one of the dots on her body, for example a hand.
3. Press the space bar. The kick looks different now.

You don't like it? Press <kbd>Cmd</kbd> + <kbd>Z</kbd> on a Mac, or <kbd>Ctrl</kbd> + <kbd>Z</kbd>.

![The fighter with her dots](part_stage.webp)

## 4. Save it

Click **Save** at the top right. The first time, Movent puts the original into the folder
`moves/backup`, so nothing is lost.

## 5. See it in a game

In the terminal:

```bash
python examples/fighter_game/main.py
```

A small game opens. The keys are written at the top left. Press the one for **kick**.

![The example game](game.webp)

Now make a move of your own: [A jump kick from nothing](../../tutorials/jump-kick/).
