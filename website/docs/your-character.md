title: Your own character
description: Three ways to get someone else into your game.
---
## Way 1: Rigby2D

This is the best way for your own drawings.

1. Draw the parts of the body: head, chest, upper arm, lower arm, hand and so on.
2. Put them on bones in [Rigby2D](https://rigby2d.com), and make the moves there.
3. Open the export in Movent, and [send the whole character](../send-to-the-game/#send-the-whole-character).

The tutorial [From Rigby2D to your game](../../tutorials/from-rigby2d-to-your-game/) shows it.

## Way 2: Paint the example fighter

Her parts are in one picture: `examples/fighter_game/assets/fighter.png`. Paint over it, but leave every part where it
is, and don't change the size. All her moves still work.

The easier way is the file that draws her, `examples/make_fighter.py`. For example, change `INK`, the color of her body:

```bash
python examples/make_fighter.py
```

!!! warning
    This writes all files in `examples/fighter_game` and `examples/rigby2d_fighter` again, and her moves too. Work with a copy of the
    folder `examples` if you have changed something there.

## Way 3: Write the files yourself

The files are simple. See [File formats](../file-formats/).

To make moves for a character of your own in Movent, it needs bones with these names. Each one of the lower list exists
twice, with `_front` and with `_back`:

- `hip`, `chest`, `head`
- `shoulder`, `upper_arm`, `lower_arm`, `hand`
- `pelvis`, `thigh`, `shin`, `foot`

So one is `hand_front`, and the other one is `hand_back`. More bones are okay, for example for the hair.
