title: The hit
description: Say what hits, when it hits, and how hard.
---
Your game has to know when a kick hurts. At the start of the kick, the foot is on the ground, so it shouldn't
hurt anybody. It hurts only for a short time, when the leg is stretched out.

## Set it

1. Click in the timeline where the leg or the arm is stretched out.
2. Go to **The hit** on the right. Next to **Hits with**, choose the front hand, the back hand, the front foot, the
   back foot or the sword.
3. Choose how hard it is: **Light**, **Hard** or **Very hard**.

![The timeline with a red part](part_timeline.webp)

A red part appears in the timeline. It hits during this time. Drag its two ends to make it longer or shorter.

To take the hit away, choose **Nothing**.

## How long should it be?

About a tenth of a second is good. The jab of the example fighter hits from 0.12 to 0.22 seconds.

- **Too short:** the hit feels unfair, because the foot goes through the other one.
- **Too long:** it still hurts when the leg is coming back.

## Does it reach?

Turn on **Show another fighter** under **Someone to hit**. Now somebody stands in front of her, and the line at the top gives
you the answer:

![Too far away. Then the other fighter is dragged closer, and the kick hits](partner.mp4)

| The line at the top | What it means |
|---|---|
| **Hits the chest after 0.28 s** | It hits. The red ring shows where the foot is at that moment. |
| **Misses the chest by 34 px** | 34 pixels are missing. The yellow ring shows where the foot was the closest. |

Drag the other fighter closer or further away with the mouse. You can also change her pose, and the answer changes while you drag.
Press <kbd>Space</kbd>, and you see the other fighter getting hit.

It is the same calculation as in KivEnt. So if it hits here, it also hits in your game at the same distance. The distance is from
the middle of one fighter to the middle of the other one. If your game shows the fighters twice as big, it is twice as far there.

### It says belly, but I kick to the head

On its way up, the foot comes past the belly. If the red part has already begun, that is a hit. Drag the left end of the red
part a bit to the right.

## The sound

Press <kbd>Space</kbd>. When the move hits, you hear it. So you notice at once if the hit comes too early or too late.

- A hand or a foot sounds like a deep punch, and the sword sounds like metal.
- **Light** is quiet, and **Very hard** is loud.
- Is the other fighter there? Then you hear it only if the move reaches them. No sound means that it misses.

You don't want it? Turn off **Sound when it hits** under **The hit**. Movent remembers it.

The sound is only in Movent, and in [a video that you save](../gif-or-video/). Your game plays its own sounds.

## What is saved

Movent writes this into the file of the move:

```json
"hit": {
  "from": 0.26,
  "to": 0.39,
  "with": "foot_back",
  "power": 1
}
```

- `from` and `to` are the seconds of the red part.
- `with` is the touch area that hits. Here, it is the back foot.
- `power` is how hard it is: `0.35` is light, `0.75` is hard and `1` is very hard.

KivEnt doesn't use it by itself. Your game reads it, and decides what happens. The page
[Hits in your game](../hits-in-your-game/) has a complete example.
