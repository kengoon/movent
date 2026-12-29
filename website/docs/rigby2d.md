title: Characters from Rigby2D
description: Export your character, and open it in Movent.
---
[Rigby2D](https://rigby2d.com) is a free editor. You put your drawings on bones there, and animate them. Movent gets
such a character ready for KivEnt.

![A character from Rigby2D in Movent](rigby.webp)

## Who does what

| In Rigby2D | In Movent |
|---|---|
| Draw the character, and give it bones | Say when a move hits |
| Make and change the moves | Say where the body can be touched |
| Make the clothes | Send it to your game |

You can't change the poses in Movent. If you want another kick, change it in Rigby2D, and export again.

## Export it

1. In Rigby2D, choose **File > Export > JSON + atlas**.
2. Turn off **Rotation** and **Premultiplied alpha** in the settings of the atlas, and use **one** picture.
3. Save it into a folder of its own.

You get three files, for example:

| File | What is in it |
|---|---|
| `fighter.json` | The bones and the moves |
| `fighter.atlas` | Where every part is in the picture |
| `fighter.png` | The picture |

If something is wrong with them, Movent tells you what to change.

## Open it

Start Movent, click **My character is not in the list...**, and go into that folder. Next time, it is in the list.

To try it without Rigby2D, click **rigby2d_fighter**. It is an example in the same form.

## Export again

Leave Movent open, and export over the same files. Movent sees it, and shows the new character by itself. Your hits and
touch areas stay.

If a move or a bone is gone, Movent tells you, and keeps your settings. If you gave a move another name in Rigby2D,
choose again what it hits with.

## Clothes

![The same character with trousers](rigby_clothes.webp)

If the character has several skins in Rigby2D, choose one under **Clothes** on the right.

## Next

1. [Touch areas](../touch-areas/)
2. [The hit](../the-hit/)
3. [Send it to your game](../send-to-the-game/)
