title: File formats
description: What is in every file.
---
All files are JSON. You can open them in every text editor.

- Lengths are in pixels.
- Angles are in degrees. More means against the clock.
- Times are in seconds.

## A move

`moves/jab.json`, a bit shorter:

```json
{
  "loop": false,
  "hit": {"from": 0.12, "to": 0.22, "with": "hand_front", "power": 0.35},
  "poses": [
    {"time": 0, "x": 0, "y": 158, "angles": {"hip": -5, "chest": -4}},
    {"time": 0.07, "x": -3, "y": 156, "angles": {"hip": -5, "chest": -4}}
  ]
}
```

| Name | What it means |
|---|---|
| `loop` | `true` if it starts again at the end |
| `length` | Only for loops: after how many seconds it starts again |
| `start` | Only for loops: where it begins when it follows another move |
| `travel` | How many pixels it goes forward in one second. It can also be in a pose. |
| `hit` | See [The hit](../the-hit/#what-is-saved). KivEnt doesn't need it. |
| `poses` | All poses, in the order of their time. The first one is at 0. |

In a pose, `x` and `y` are the place of the first bone, the hips. `angles` says how far each bone is turned away from its
normal place. If a bone isn't there, it isn't turned.

A pose can also have `show`. From this pose to the next one, it shows or hides parts by their names:

```json
"show": {"hand_front": false, "open_hand_front": true}
```

Parts that aren't in it stay as your game has them. See [Pictures that change](../pictures-that-change/).

Two names are only for Movent. Your game can ignore them:

| Name | What it means |
|---|---|
| `way` | How she goes to the next pose: `slow_start`, `slow_end` or `explode` |
| `between` | `true` for a pose that Movent has made because of a `way`. Movent hides it, and makes it again when you save. So don't change it by hand. |

## The bones

`assets/fighter.json` has three lists: `bones`, `parts` and `areas`.

```json
{"name": "chest", "parent": "hip", "x": 27, "y": 0, "angle": 0,
 "follow": 7.5, "calm": 0.8}
```

| Name | What it means |
|---|---|
| `name` | The name of the bone |
| `parent` | The bone it hangs on. That one has to come first in the list. |
| `x`, `y`, `angle` | Its place, seen from the parent |
| `follow` | Makes it loose, so it swings behind. `3` is very loose, and `9` is stiff. Leave it out for a bone that doesn't swing. |
| `calm` | How fast it gets quiet: from `0`, which swings for a long time, to `1`, which doesn't swing back |

## The parts

The pictures on the bones. The first one in the list is at the back.

```json
{"bone": "sword", "image": "sword", "x": 45.5, "y": 0,
 "width": 125, "height": 18, "hidden": true}
```

| Name | What it means |
|---|---|
| `bone` | The bone it is on |
| `image` | Its name in the atlas |
| `x`, `y` | The middle of the picture, seen from the bone |
| `width`, `height` | How big it is in the game |
| `name` | A name for `show`, for example `trousers`. Several parts can have the same one. Without it, the name of the bone is used. |
| `hidden` | `true` if you can't see it at the start |
| `instead` | Only for Movent: the name of the part that this one can replace |

## Touch areas

```json
{"name": "head", "bone": "head", "start": 10, "end": 34, "radius": 15}
```

It is a line on the bone from `start` to `end`, and `radius` makes it thick. If it is not in the middle of the bone,
`y` says how far it is to the side.

You don't have to write this. [Drag them in Movent](../touch-areas/).

## The atlas

This is the format of Kivy. For each part, there are four numbers: left, bottom, width and height in the picture.

```json
{"fighter.png": {"hat": [4, 286, 81, 222]}}
```

## Hits and touch areas for Rigby2D

`fighter.extras.json` lies next to the export. Movent writes it, and only Movent needs it.
