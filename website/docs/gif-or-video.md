title: Save a move as a GIF or a video
description: Show your move to a friend, or on a website.
---
![Two fighters. One kicks the other to the head, again and again](saved_kick.gif)

Movent has made this GIF. You can make one of every move, in a few seconds.

## Make one

1. Open the move.
2. Click the **strip of film** above the timeline. It is at the very right.
3. Write a name for the file, or leave it like it is.
4. Click **GIF** or **Video**.

![Movent asks for the name, and if it should be a GIF or a video](ask_film.webp)

When it is ready, click **Show it**. The folder opens, and your file is in it.

## GIF or video?

| | GIF | Video |
|---|---|---|
| **Good for** | A chat, a README, a website | YouTube, TikTok, a website |
| **Plays by itself** | Yes, again and again | Mostly after a click |
| **Sound of the hit** | No, a GIF never has sound | Yes |
| **Pictures in a second** | 25 | 60, so it looks smoother |
| **Ending** | `.gif` | `.mp4` |
| **Needs [ffmpeg](../installation/#for-videos-ffmpeg)** | No | Yes |

A move is very short. So a video shows it several times, until it is at least 3 seconds long.

## What you see in it

- **The fighter**, with her clothes. Is the sword on? Then it is in the film too.
- **The other fighter**, if **Show another fighter** is on. You see how they get hit.
- **The colors you use now.** For a bright film, choose [Light](../colors-and-menus/) first.

The dots, the lines and the touch areas are not in it. **The photo or the video behind her is never in it**, because it can show
somebody who doesn't want to be on the internet.

A move that starts again at the end, like `walk`, stays in the middle. The end fits to the start, so it looks as if she walks
forever.

Is **Play them in a row** on? Then you see [all these moves](../moves-in-a-row/), one after the other.

## Where is it?

In your folder for films: **Movies** on a Mac, **Videos** on Windows and Linux. Do you want another one? Click
**Other folder...**. Movent remembers it.

Is there already a file with this name? Movent never writes over it. The new one is called `kick_2.gif`.

## Show it on your website

Put the file next to your page, and write one of these lines:

```html
<img src="kick.gif" alt="A fighter kicks">
<video src="kick.mp4" controls></video>
```

- The first line shows the GIF. `alt` is for people who can't see it.
- The second line shows the video. `controls` adds the button to play it.

The first line also works in a README on GitHub.
