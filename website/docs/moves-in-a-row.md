title: Several moves in a row
description: Jab, cross, kick. See if your moves fit together.
---
![Jab, cross and kick, one after the other, against another fighter](combo.gif)

One move can look great alone, and strange after another one. So look at them together, before you try it in your game.

## Play them

1. On the right, go to **Several moves in a row**, and turn on **Play them in a row**.
2. Next to **First** and **Then**, choose your moves. You can take up to four.
3. Press <kbd>Space</kbd>.

![Jab, cross and kick are chosen. All of them fit and hit](row.webp)

She goes over from one move to the next in the same way as in KivEnt. A move without an end, such as `walk`, is played once.

You can change the open move, and play the row again at once. You don't have to save first.

## Do they fit together?

Movent tells you below the list:

| What it says | What it means |
|---|---|
| **jab to cross: fits well.** | You can use them like this. |
| **jab to cross: the front foot slides 40 px.** | The foot stands somewhere else when the next move begins. Go to the last pose of the first move, and put the foot where the next move needs it. |
| **kick hits.** | It reaches the other fighter. |
| **kick misses by 12 px.** | 12 pixels are missing. |

The last two are only there if **Show another fighter** is on, under **Someone to hit**. The other fighter gets hit, and stands up
straight again.

## Go on right after the hit

In many fighting games, a fast player doesn't have to wait until a punch is over. Turn on **Go on right after the hit** to see that:
the next move begins where the red part of the timeline ends.

## Show it to others

Click the **strip of film** above the timeline. With **Play them in a row** on, the [GIF or the video](../gif-or-video/) shows the whole
row.

## In your game

The row is only for looking. Nothing of it is saved. In your game, you start the next move with `play`:

```python
skeletons.play(lady, 'jab', then='cross')
```

- `skeletons` is the skeleton system of your game, and `lady` is the number of your fighter.
- `'jab'` is what she does now.
- `then='cross'` is what she does when the jab is over.

To go on right after a hit, call `play` with the next move at that moment. She goes over to it smoothly from every pose.
