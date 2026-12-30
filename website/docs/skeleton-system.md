title: The skeleton system
description: All functions of the bones for KivEnt.
---
`SkeletonSystem` is a system of KivEnt. It moves the bones, and a renderer draws them.

## In your kv file

```yaml
SkeletonSystem:
    id: skeletons
    system_id: 'skeleton'
    gameworld: world
    zones: ['general']
    updateable: True
```

- `id` is how your Python code finds it: `self.ids.skeletons`.
- `system_id` is its name inside of KivEnt.
- `gameworld` is the world it belongs to.
- `zones` says which part of the memory it uses.
- `updateable` means that it runs all the time. That is already the default, so you can leave it out.

## Functions of the system

### load_skeleton(name, data)

Loads bones. `data` is the path of the file. It gives you a **Skeleton**, and you add the moves to it.

### load_rig(name, file)

Loads a whole character that you exported from Rigby2D: the bones, the pictures and all moves. The `.atlas` has to be next to
the file, with the same name. It gives you a **Skeleton** too.

### add_character(skeleton, position, move, facing=1, scale=1, zone='general')

Makes a new character, and gives you its number.

### play(entity_id, move, blend=0.15, rate=1, then=None, restart=False)

| Name | What it means |
|---|---|
| `entity_id` | The number of the character |
| `move` | The name of the move |
| `blend` | In how many seconds it goes over to the new move |
| `rate` | `1` is normal, `2` is twice as fast, and `-1` goes backwards |
| `then` | What it plays afterwards, for example `'stand'` |
| `restart` | `True` starts the move again, even if it is playing already |

### show(entity_id, name, visible=True)

Shows or hides parts, such as a hat. If a move [shows or hides the same part](../pictures-that-change/), the move counts until it is
over.

### touch(entity_id, areas, other_id, other_areas)

Looks if touch areas of one character reach those of another one. It also looks at the way between two pictures, so a fast
foot can't jump over a head.

It gives you `None`, or four things: the area, the area of the other one, and `x` and `y` of the place.

### hold(entity_id, x, y, angles)

Puts the character into one pose, for example one from a physics engine. The next `play` starts from there.

### jolt(entity_id, bone, speed)

Pushes a loose bone, for example the hair when something hits the head. `speed` is in degrees per second.

## Callbacks

| Name | When it is called |
|---|---|
| `move_end_callback` | When a move is over, with the number of the character and the name of the move |
| `update_callback` | After every update, with the time that has passed. Look for hits here. |

## One character

`world.entities[lady].skeleton` tells you what she is doing:

| Name | What it is |
|---|---|
| `move` | The name of the move |
| `time` | How long she has played it, in seconds |
| `ended` | `True` if the move is over |
| `rate` | How fast it plays. You can change it. |
| `facing` | `1` is right and `-1` is left. You can change it. |
| `scale` | How big she is. You can change it. |
| `point_on(bone, x, y)` | Where a point on a bone is, seen from her place. Good for something in her hand. |

## Functions of a Skeleton

| Function | What it does |
|---|---|
| `load_move(path, name=None)` | Loads a move from a file. Without `name`, it is the name of the file. |
| `add_move(name, data)` | Adds a move that your program has made |
| `moves` | All moves by their names |
| `moves['jab'].show_at(time)` | The pictures that the move shows or hides at this time |
