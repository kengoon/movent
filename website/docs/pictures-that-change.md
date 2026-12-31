title: Pictures that change
description: A fist opens, or a sword appears, in the middle of a move.
---
Every part of the fighter is a picture: a head, a foot, a fist. A pose can show another picture there. In the move `block` of the
example, her fists become open hands:

![She blocks with open hands. On the right are the choices for each hand](pictures.webp)

## Choose a picture

1. Click on a pose in the timeline.
2. On the right, click the title **Pictures**.
3. Next to **Front hand**, choose **Open**.

She has the open hand **from this pose to the next one**. The next pose has its own choice, so you can close the hand again there.

Do you want it in the whole move? Turn on **Change all poses at once** first.

| Choice | What it means |
|---|---|
| **Usual** | The picture she always has |
| **Open**, or another name | This picture instead |
| **Is there**, **Is away** | For things she can have or not, such as the sword or the hat. **Usual** means that your game decides. |

## Add your own picture

You draw the picture in any drawing program. Then:

1. Next to **A new one for**, choose what it replaces, for example **Hand**.
2. Click **Choose a picture...**, and open your file.
3. Write what it shows. One word is enough, for example `claw`.

Now you can choose it for both hands, in every move.

!!! tip "How to draw it"
    - Save it as **PNG with a transparent background**.
    - Draw it **lying down**: the arm comes from the left, and the fingers point to the right.
    - Draw it as big as the usual one. You find that in `assets/fighter.png`.

Is it not quite in its place? While you see it, there are three bars:

| Bar | What it does |
|---|---|
| **How long** | Makes it bigger or smaller |
| **Along the bone** | Moves it towards the fingers, or back to the arm |
| **To the side** | Moves it to one side or the other |

They change the picture in all moves, and on both sides.

**Delete this picture...** takes it away again. Movent says first which moves show it. They get the usual one back.

## What happens to your files?

Movent puts the picture into `assets/fighter.png`, and writes its place into `fighter.atlas` and `fighter.json`. That happens at once,
and not only when you click **Save**. The files from before are in the folder `assets/backup`.

## In your game

You don't have to do anything. The move shows the pictures by itself, and when another move begins, everything is as before.

!!! note "You need the bones from Movent"
    Use the bones that come with Movent. Did you copy the folder `kivent_skeleton` into your game before? Delete it there. Older ones, and
    the package `kivent-skeleton` in the test builds of KivEnt, play the
    move too, but without the other pictures.

## Characters from Rigby2D

You change their pictures in Rigby2D. Movent shows it, and if you [send the character to your game](../send-to-the-game/), it works
there too.
