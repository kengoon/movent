title: Questions and answers
description: Short answers to what people ask first.
---
## Is it free?

Yes. The code is open, under the [MIT license](https://github.com/kengoon/movent/blob/main/LICENSE). You can also use it for games
that you sell. Your moves belong to you.

## Can I use the example fighter in my game?

Yes, under the same license.

## Do I need Rigby2D?

No. The example fighter doesn't need it, and you make her moves in Movent. You need Rigby2D if you want a character with your own
drawings.

## Can I use other rig editors?

Not yet. Movent only reads the export of Rigby2D. [Tell me](https://github.com/kengoon/movent/issues) which one you use.

## Can I use the moves without KivEnt?

The files are simple JSON, so another program can read them too. The player on this website does that with JavaScript. But there is
no ready-made player for other engines.

## Can she fight against somebody in Movent?

She can hit somebody. Turn on **Show another fighter**, and Movent tells you if the kick reaches, or how much is missing.
[Here is how](../the-hit/). A real fight, with two players, happens in your game.

## Why is every move a file of its own?

- You change one move, and all others stay as they are.
- Two people can work on two moves.
- Your game can load only what it needs.

## Does it need the internet?

Only to install it.

## Is there an app without Python?

Not yet. It is on the [roadmap](../../roadmap/).

## What does the name mean?

**Mov**e + Kiv**ent**.
