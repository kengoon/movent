title: The settings
description: Every setting on the right side.
---
![The settings](part_settings.webp)

The settings are in groups. Click the title of a group to fold it.

Numbers on a blue bar can be dragged to the left and to the right.

## This pose

| Setting | What it does |
|---|---|
| **Change all poses at once** | What you change now, changes in every pose. You can also [choose only some of them](../timeline/#change-several-poses-at-once). |
| **Turn the shoulders** | Turns her shoulders towards you or away from you. A punch looks strong when the shoulders turn with it. |
| **Turn the hips** | The same for her hips. Use it for kicks. |
| **Goes forward** | How fast she goes forward in the game, in pixels in one second. 0 means that she stays on her place. For a walk, it is about 200. |
| **Feet stay on their place** | Keeps her feet on the ground when you drag her hips. Turn it off for a jump. |
| **Swap front and back** | Only in this pose: her front leg and arm do what her back leg and arm did, and the other way round. |

## Pictures

Another picture in this pose, for example an open hand instead of a fist. Click the title to open it. It has
[a page of its own](../pictures-that-change/).

## The way to the next pose

How fast she goes from this pose to the next one. Both poses stay as they are. Only the way between them changes.

![First even, and then with Explode](ways.mp4)

| Choice | What it does | Good for |
|---|---|---|
| **Even** | The same speed all the way. A new move starts like this. | Walking, breathing |
| **Slow start** | Slow first, then faster | Lifting a leg, or falling |
| **Slow end** | Fast first, then slower | Coming back after a punch |
| **Explode** | Almost still, and then very fast | A kick or a punch |

It belongs to the pose where the way **begins**. For a kick, click the pose with the lifted knee, and not the one with the
stretched leg.

In the timeline, the way gets a blue line with its name on it:

![The timeline with the word Explode between two poses](part_ways.webp)

You can't choose anything on the last pose, because nothing comes after it. If the move starts again at the end, the last way
goes back to the first pose.

Your game doesn't have to know about this. Movent writes a few more poses into the file when you save.

## The hit

Which part of the body hits, and how hard. It has [a page of its own](../the-hit/).

## Someone to hit

Another fighter stands in front of her, so you see if the move reaches. The page [The hit](../the-hit/#does-it-reach) shows
how to use it.

![Another fighter, who is too far away](partner_far.webp)

| Setting | What it does |
|---|---|
| **Show another fighter** | Turns it on and off. |
| **How far away** | The distance between the two. You can also drag the other fighter with the mouse. |
| **Their move** | What the other fighter does, for example `stand`, `walk` or `block`. |
| **When hit** | The move that the other fighter plays when it hits. If you have a move whose name begins with `hit`, it takes that one. |
| **What counts** | Where a hit counts. **Head and body** leaves out the arms and legs. **Everywhere** takes all. Or choose only one, such as the head. |

It is only for looking. Nothing of it is saved into your move.

## Several moves in a row

Jab, cross, kick: see if they fit together. It has [a page of its own](../moves-in-a-row/) too.

## The whole move

| Setting | What it does |
|---|---|
| **Seconds** | How long the move is. If you write another number, the whole move gets faster or slower. |
| **Starts again at the end** | For moves without an end, such as walking or breathing. |
| **Fewer poses** | Takes away poses that you don't need. The move stays nearly the same, and is easier to change. |
| **Swap front and back** | A kick with the back leg becomes a kick with the front leg. |

### Swap front and back

![The kick with the back leg becomes a kick with the front leg](swap.mp4)

It swaps the arms and the legs in the whole move, and also what it hits with. Click it again, and everything is as before.

- **She still starts and ends the way she stands.** In your game, a kick comes after `stand`. If the other foot were in front
  at once, her legs would jump. So she takes a quick step first.
- **From the side, she looks nearly the same.** She is a black shadow, so look at the dots: blue is her front side, orange is
  her back side.
- **The sword stays in the front hand.** So you can't swap a move that hits with the sword.

## Show

These switches only change what you see. Your move stays the same.

| Setting | What it does |
|---|---|
| **The poses next to it** | Shows the pose before and the next one as light shadows. |
| **The sword in his hand** | Gives the fighter the sword, if there is one. If the move itself says that it is there or away, [that counts](../pictures-that-change/). |

## Clothes

Only for characters with clothes. Choose what the character wears while you look at it.

## The start of the video, Fit the picture

They appear when you put a [photo or a video](../photo-or-video/) behind her.

## Touch area

It appears when **Touch areas** is on, on the left. Then the settings of the pose are away. See [Touch areas](../touch-areas/).

## Not shown here

Only for characters from Rigby2D. It lists everything in the export that Movent
[doesn't know](../what-works/).
