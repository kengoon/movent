title: Hits in your game
description: A complete example: she kicks, and the other one feels it.
---
![She kicks the other fighter](two_fighters.webp)

Movent writes [when a move hits](../the-hit/) into its file. Here is a small game that uses it. Put it into the folder of your
game with the name `main.py`, next to `assets`, `moves` and `kivent_skeleton`. The page
[Use it in your game](../in-your-game/) says what is in them.

```bash
python main.py
```

Press <kbd>K</kbd> to kick.

## The whole code

<< hits.py

## What is new here?

The first half is the same as in the tutorial [Play it in KivEnt](../../tutorials/play-it-in-kivent/), where every line is
explained. These parts are new:

### It looks for hits all the time

```yaml
update_callback: root.look_for_hits
```

KivEnt calls `look_for_hits` each time after it has moved the bones.

### It remembers the hits

```python
data = json.loads(file.read_text('utf-8'))
if 'hit' in data:
    self.hits[file.stem] = data['hit']
```

- `json.loads` reads the file of the move.
- If Movent has written a hit into it, we keep it. `file.stem` is the name of the move, such as `kick`.

### There are two of them

```python
self.other = skeletons.add_character(
    'fighter', (middle + 150, 100), 'stand', facing=-1, scale=2)
```

Both use the same bones and the same moves. `facing=-1` turns the second one around.

### A new kick can hit again

```python
self.has_hit = False
```

One kick hurts only once. So we remember if it has hit already, and forget it when a new kick starts.

### Does it hit now?

```python
now = self.ids.world.entities[self.lady].skeleton
hit = self.hits.get(now.move)
if hit is None or not hit['from'] <= now.time <= hit['to']:
    return
```

- `now` knows which move she plays, and for how long.
- `hit` is what Movent wrote for this move. For `stand`, there is nothing.
- The last two lines mean: if this move doesn't hit, or not at this moment, stop here.

### Does it reach the other one?

```python
found = self.ids.skeletons.touch(
    self.lady, [hit['with']], self.other, ['head', 'chest', 'belly'])
```

`touch` looks if her foot reaches the head, the chest or the belly of the other one.

### Yes!

```python
if found:
    self.has_hit = True
    print('Hit:', found[1], 'power', hit['power'])
    self.ids.skeletons.play(self.other, 'hit_head', then='stand')
```

- `found[1]` is the part that was reached, for example `belly`.
- `power` is how hard it was. In your own game, take that much away from the health.
- The other one plays `hit_head`, and stands up again.
