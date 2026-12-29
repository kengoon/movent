title: Touch areas
description: Where the body can be touched.
---
In a game, a kick has to reach something. The touch areas are simple shapes on the body, like sausages. If the foot
reaches one of them, it is a hit.

![A character with colored touch areas. The head is yellow, because it is chosen](rigby_areas.webp)

| Color | What it means |
|---|---|
| Blue | A touch area |
| Yellow | The one you have chosen |
| Red | The one that hits right now |

!!! note
    You can place them only for characters from Rigby2D. For the fighter of your own game, Movent shows them, and you
    change the numbers in [its file](../file-formats/#touch-areas). A way to drag them is on the
    [roadmap](../../roadmap/).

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

Click it, and then click the bin next to **Touch areas**. Undo brings it back.

## How big should they be?

A bit smaller than the picture. Players are angry when something hits them that didn't seem to touch them. A character
can have up to 24 touch areas.

If your character has the same names of bones as the example fighter, Movent makes the first touch areas for you.
