title: Saving, undo and drafts
description: Where your work goes, and how to get it back.
---
## Save

Click **Save**, or press <kbd>Cmd</kbd> + <kbd>S</kbd> on a Mac, or <kbd>Ctrl</kbd> + <kbd>S</kbd>.

| Your character | Where it is saved |
|---|---|
| From your game | In the folder with the moves, for example `moves/jump_kick.json` |
| From Rigby2D | In a file next to the export, for example `fighter.extras.json`. The files of Rigby2D are never changed. |

Start your game again to see the move.

## Undo

<kbd>Cmd</kbd> or <kbd>Ctrl</kbd> + <kbd>Z</kbd> takes back the last thing you did. Add <kbd>Shift</kbd> to do it
again. You can go back as often as you like, until you open another move.

## The original is safe

The first time you save a move that was there before, Movent puts the original into `moves/backup`. When you delete a
move, a copy goes there too.

To get it back, copy the file from `moves/backup` to `moves`.

## If the computer stops

While you work, Movent keeps your changes every second, in its own folder `drafts`. If something goes wrong before
you save, open the character again. Movent asks if you want your work back:

- **Bring it back**, and then click **Save**.
- Or throw it away.

## If a file is broken

Movent says what is wrong, and stays open. Your other moves still work.
