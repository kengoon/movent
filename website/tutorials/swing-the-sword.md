title: Swing the sword
description: Give her the sword, and make a cut with it.
---
**What you will learn:** how to use the sword, and how to say that it hits.

![She cuts with the sword](move_slash.webp)

## Step 1: Give her the sword

1. Open **fighter_game**, and click **slash** on the left.
2. Is the sword not there? Turn on **The sword in his hand** on the right, under **Show**.
3. Press the **space bar**, and watch it.

## Step 2: Copy the move

You don't have to begin with nothing. Click the button with the **two sheets** next to **Moves**, write `high_cut`, and click
**OK**.

Now you have two moves. The first one stays as it is.

## Step 3: Turn the blade

There is a **blue dot on the blade**.

1. Click the diamond where she lifts the sword.
2. Drag the dot on the blade up and back, until the sword points behind her.

The hand stays, and only the sword turns.

## Step 4: Cut

1. Click the next diamond.
2. Drag her **front hand** forward and down.
3. Drag the **dot on the blade** forward, so the sword points to the other fighter.

## Step 5: The sword hits

1. Go to the moment of the cut.
2. Next to **Hits with**, look if it says **Sword**. If not, choose it.
3. Turn on **Touch areas** on the left, and press the space bar. The blade gets red while it hits.

## Step 6: Save it, and try it

Click **Save**, and start the example game:

```bash
python $HOME/Movent/fighter_game/main.py
```

Press the key for **high_cut**.

She cuts, but where is the sword? The example game takes it out only for `slash`. Open `main.py` in the folder `fighter_game`, and find
this line:

```python
self.fighter, 'sword', name == 'slash')
```

`name == 'slash'` means: show the sword only if the move is `slash`. Change it:

```python
self.fighter, 'sword', name in ('slash', 'high_cut'))
```

`name in (...)` means: show it if the move is one of these. Start the game again. Now she has it.
