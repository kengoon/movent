title: A jump kick from nothing
description: Make your first own move with one new pose.
---
**What you will learn:** how to make a new move, how to jump, and how to save it.

This is what you will make:

![She jumps and kicks](jump_kick.mp4)

## Step 1: Make a new move

1. Open **fighter_game**.
2. Click **+** next to **Moves** on the left.
3. Write `jump_kick`, and click **OK**.

![Movent asks for a name](ask_new.webp)

There are only two diamonds in the timeline now: one at the start and one at the end. In both, she just stands.

## Step 2: Go to the middle

Click on **0.3** at the top of the timeline. The blue line goes there.

![The blue line is at 0.3 seconds](jump_1.webp)

At this moment, she will be high in the air.

## Step 3: Let her jump

1. On the right, turn off **Feet stay on their place**. If it is on, her feet stick to the ground.
2. Drag the **big white dot at her hips** up, and a bit to the right.

![She is in the air now](jump_2.webp)

Look at the timeline: there is a **new diamond**. Movent made a pose, because you changed something.

The light shadows are the poses before and after this one. So you see how high she jumps.

## Step 4: Let her kick

1. Drag the **orange dot at her back foot** far to the right, about as high as her hips. The knee gets straight by itself.
2. Drag the smaller **orange dot at her toes** a bit back and up, so the toes point up. A martial artist hits with the
   heel or the ball of the foot.
3. Drag the **blue dot at her front foot** a bit up, under her body.
4. Drag the **white dot at her neck** a bit to the left. She leans back, and that keeps her in balance.

![She kicks in the air](jump_3.webp)

## Step 5: Watch it

Press the **space bar**. She jumps, kicks and lands!

- **Too slow?** Drag the last diamond a bit to the left.
- **She doesn't kick high enough?** Click the diamond in the middle, and drag the foot higher.

## Step 6: Say when it hits

1. Click the diamond in the middle.
2. Next to **Hits with**, choose **Back foot**.
3. Click **Very hard**.

![The red part in the timeline](jump_4.webp)

The red part in the timeline is the time when it hurts.

## Step 7: Save it

Click **Save** at the top right. Now there is a new file: `jump_kick.json`, in the folder `moves` of `fighter_game`.

## Step 8: See it in a game

```bash
python $HOME/Movent/fighter_game/main.py
```

A list of keys is at the top left. Find **jump_kick**, and press its key.

You made that!

## If something is different

- **Her feet stay on the ground:** *Feet stay on their place* is still on. Take the last step back, turn it off, and drag the
  hips again.
- **There is no new diamond:** the blue line was on the first or on the last diamond. Then you changed that one. Take it back,
  and click on 0.3 first.
