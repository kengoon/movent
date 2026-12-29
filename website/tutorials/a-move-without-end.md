title: A move without an end
description: Let her step from one foot to the other, for as long as you like.
---
**What you will learn:** how to make a loop. That is a move that starts again at the end, such as a walk.

Fighters never stand still. They bounce a little. Let's do that.

## Step 1: Make a new move

Click **+**, write `bounce`, and click **OK**.

## Step 2: Let it start again

On the right, under **The whole move**, turn on **Starts again at the end**.

Now the end is always the same as the start. So you only have to make the middle.

## Step 3: Make the middle

1. **Feet stay on their place** has to be on.
2. Click on the time in the middle, for example **0.3**.
3. Drag the **big white dot at her hips** down, only a little.
4. Drag both **hands** down a little too. Nothing on a body moves alone.

The knees bend by themselves, because her feet stay on the ground.

## Step 4: Watch it

Press the **space bar**. She goes down and up, again and again, and you don't see where it starts.

- **Too fast?** Write a bigger number next to **Seconds**, for example `0.8`.
- **Too much?** Click the diamond in the middle, and drag her hips up a bit.

## Step 5: Look at a walk

Click **walk** on the left.

![The walk](move_walk.webp)

A walk is a loop too. It has two halves: first the one foot goes forward, and then the other one.

Look at **Goes forward** on the right. It says about 210. That is how many pixels she goes in one second. If this number is wrong,
the feet slide over the ground like on ice.

## Step 6: Save it

Click **Save**. In the example game, she does it once and then stands again, because the game plays `stand` after every
move. To do it all the time, call it without `then`:

```python
skeletons.play(lady, 'bounce')
```

## Remember

- In a loop, the first pose is also the last one.
- If the loop jerks, the last diamond is too close to the end. Drag it to the left.
