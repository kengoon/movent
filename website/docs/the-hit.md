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
