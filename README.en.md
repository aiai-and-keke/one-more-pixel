# one-more-pixel (再多一笔)

> **This is free. If you paid for it, you were scammed. Ask the seller for your money back.**

Draw one more pixel, and it wears one more pixel.

![demo](docs/demo.gif)

A little orange pixel pet that stands on your Windows taskbar. Draw clothes for it in your browser, one square at a time, and it wears them as you draw. When your AI tools are working in the background, small helpers show up and work next to it. The source code is public and free to use, but not to sell: see [What you can and can't do](#what-you-can-and-cant-do).

The pet speaks Chinese. Every line it says is in `pet/lines.py`, so translating it means editing one file.

[中文](README.md)

## Get started

1. Install [Python](https://www.python.org/downloads/) 3.9 or later (Windows 10 / 11).
2. On the [project page](https://github.com/aiai-and-keke/one-more-pixel), choose Code → Download ZIP, then unzip it somewhere permanent.
3. Double-click `start.bat`.

It uses only the Python standard library. To close the pet, right-click it and choose 回窝 (the last item), then choose it again to confirm.

## Playing with it

Click it, rub it with the mouse, drag it, shake it up and down to toss it in the air, hold the button to hug it, scroll to resize it. Right-click for songs, dancing, fetch, outfits, weather, reminders and settings. It naps after five idle minutes and hides when something is full screen.

## The tailor shop

![tailor shop](docs/tailor.png)

Right-click → 换装扮 → 去裁缝铺 opens a drawing page served from your own computer. There are two layers, in front of the body and behind it, plus optional motions: flapping wings, a wagging tail, or a bobbing hat. If an outfit covers the hands and feet, the ones you drew move with the pet.

You can also write animated outfits in Python. See [加衣服.md](加衣服.md) (Chinese) and the examples in `wardrobe/`.

## Background helpers

| Helper | Appears when |
|---|---|
| Orange, hard hat and hammer | Claude Code starts a subagent |
| Blue, magnifying glass | a Gemini command-line program is running |
| Green, easel | Codex is running |
| Small gears | Claude Code runs a command in the background |

Claude Code needs hooks, which one command installs. It backs up your settings first and only adds entries:

```
python hooks/install.py            install, then start a new Claude Code session
python hooks/install.py remove     remove, and restore your settings file
```

The hooks record only the kind of work and the number of subagents and background commands. They never record conversations, commands or file names. They need a Claude Code version that supports `args` in hooks (tested on 2.1.352). If you move this folder, remove the hooks and install them again.

Codex and Gemini are detected by counting processes named `codex.exe`, `gemini.exe` and `agy.exe`. Command lines are never read, so a Gemini CLI installed through npm, which runs as `node.exe`, is not detected.

## Privacy

The pet goes online only if you enter a city in its settings. It then asks [Open-Meteo](https://open-meteo.com/) for the weather, sending the city name and coordinates rounded to one decimal place. Everything it stores is in the `data` folder.

## What you can and can't do

**You can:**

- Use it and change it for yourself.
- Draw clothes and give them to your friends.
- Share it for free. Keep the original author's name and [LICENSE.md](LICENSE.md) with it.

**You can't:**

- **Sell it.** That includes selling it alone or in a bundle, putting it inside something people pay for, or charging an "installation fee" or "download fee" for it.
- **Rename it and say you made it.**
- Use it to advertise something else.

The code, the pet's lines, and the clothes and songs we made are under the [PolyForm Noncommercial License 1.0.0](LICENSE.md), which allows noncommercial use only. This section is a plain-language summary. If it differs from the license, the license applies.

**The pet's look isn't ours.** It is based on the official creature in Claude Code. That character and the Claude and Claude Code trademarks belong to Anthropic. We have no right to license them to anyone, and this license does not cover them.

This is a fan project. It is not affiliated with, endorsed by or sponsored by Anthropic. Codex and Gemini are trademarks of their respective owners and are named here only to say which programs the pet recognizes.

Author: [aiai-and-keke](https://github.com/aiai-and-keke). Project: https://github.com/aiai-and-keke/one-more-pixel
