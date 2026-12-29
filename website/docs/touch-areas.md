title: Touch areas
description: Where the body can be touched.
---
In a game, a kick has to reach something. The touch areas are simple shapes on the body, like sausages. If the foot
reaches one of them, it is a hit.

![The touch area of the head gets smaller, and that of the chest moves](areas.mp4)

| Color | What it means |
|---|---|
| Blue | A touch area |
| Yellow | The one you have chosen |
| Red | The one that hits right now |

## See them

Turn on **Touch areas** on the left, below the moves. Now you drag the touch areas, and the dots of the fighter are away.
Turn it off, and the dots are back. For characters from Rigby2D, it is on from the start.

## Change one

1. Click a shape on the body, or its name in the list on the left. It gets yellow, with two dots.
2. Drag a dot to make it longer.
3. Drag its middle to move it.
4. **How thick** on the right makes it thicker or thinner.

## Make a new one

1. Click **+** next to **Touch areas**.
2. Write its name and the bone it is on, for example `ear head`.
3. Drag it to its place.

It moves together with its bone.

## Delete one

Click it, and then click the bin next to **Touch areas**, or press <kbd>Delete</kbd>. Undo brings it back.

If a move hits with it, Movent keeps it, and tells you which move that is.

!!! note
    Your game can use the names too, for example to find out if the head was hit. So look into your code before you
    delete one.

## They are the same in all moves

A head is a head, in a kick and in a walk. So if you change a touch area, it changes in every move.

## Save them

Click **Save**, and start your game again.

| Character | Where they are saved |
|---|---|
| The fighter of your own game | In the file with the bones, `assets/fighter.json`. Only the touch areas change there. The first time, a copy of the old file goes into `assets/backup`. |
| A character from Rigby2D | In a file next to the export, `fighter.extras.json` |

!!! warning
    Does a script of your own write `fighter.json`? Then it writes over your touch areas when you run it again. Put the
    new numbers into the script too.

## There are none

If your fighter has no touch areas yet, click **Make the first ones** on the right. They fit to most fighters. Then drag
them to their places.

## How big should they be?

A bit smaller than the picture. Players are angry when something hits them that didn't seem to touch them. A character
can have up to 24 touch areas.

If your character has the same names of bones as the example fighter, Movent makes the first touch areas for you.
