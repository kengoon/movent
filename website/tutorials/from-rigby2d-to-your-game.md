title: From Rigby2D to your game
description: Bring in a whole new character, with all of its moves.
---
**What you will learn:** how a character from [Rigby2D](https://rigby2d.com) gets into a KivEnt game.

You don't need Rigby2D for this. Movent brings an example that looks like an export.

## Step 1: Export it

If you have your own character in Rigby2D:

1. Choose **File > Export > JSON + atlas**.
2. Turn off **Rotation** and **Premultiplied alpha** for the atlas.
3. Save it into a new folder.

If not, go to step 2. The example is there already.

## Step 2: Open it in Movent

Start Movent. Click **rigby2d_fighter**. For your own character, click **My character is not in the list...**, and go into its
folder.

![A character from Rigby2D](rigby.webp)

The button at the top right is different now. It is green, and says **Send to the game...**.

## Step 3: Watch the moves

Click the moves on the left, and press the **space bar**. The dots are gone, because these poses are made in Rigby2D.

Look on the right: is there something under **Not shown here**? Then the character uses something that Movent doesn't know yet.

## Step 4: Say when the kick hits

1. Click **kick**.
2. Click in the timeline where the leg is stretched out, at about **0.3**.
3. Next to **Hits with**, choose **Back foot**, and then **Very hard**.
4. Drag the ends of the red part if you like.

![The foot is red while it hits](rigby_areas.webp)

## Step 5: Look at the touch areas

The blue shapes are where the body can be touched.

1. Click the shape on the **head**. It gets yellow, with two dots.
2. Drag the dots until it fits the head.
3. Click **Save**.

## Step 6: Send the character

1. Click **Send to the game...**.
2. The first time, Movent asks for your game. Go into the folder `my_game` from the
   [last tutorial](../play-it-in-kivent/), and choose it.
3. Click **Whole character...**.
4. Write `ninja`, and click **Send**.

![Movent asks for the name](ask_send_all.webp)

## Step 7: Copy the lines

Movent shows the lines that load the character. Click **Copy the lines**.

![The lines](code_lines.webp)

## Step 8: Paste them into your game

Open `main.py` of your game. Put the first line where the other atlas is loaded:

```python
texture_manager.load_atlas('assets/fighter.atlas')
texture_manager.load_atlas('assets/ninja.atlas')
```

Put the others into `begin`, after the lines that load the fighter. They need eight spaces in front:

```python
        ninja = skeletons.load_skeleton(
            'ninja', 'assets/ninja.json')
        for file in pathlib.Path('moves/ninja').glob('*.json'):
            ninja.load_move(file)
```

- `load_skeleton` loads the bones, and calls them `'ninja'`.
- The loop loads all moves from the folder `moves/ninja`.

## Step 9: Put the ninja into the world

Below that, still in `begin`:

```python
        self.ninja = skeletons.add_character(
            'ninja', (Window.width / 2 + 260, 100), 'stand',
            facing=-1, scale=2)
```

- `'ninja'` is the name of the bones.
- `Window.width / 2 + 260` is on the right side of the lady.
- `facing=-1` lets the ninja look to the left, at her.

Start the game. Now there are two of them!

## Later

Have you changed the character in Rigby2D? Export it again over the same files, and send it again with the same name. Your hits and
touch areas are still there.
