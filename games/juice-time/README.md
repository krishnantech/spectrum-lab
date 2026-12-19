# Juice time

A gentle counting game for young children who are still learning numbers. Drag apples into a blender until you reach the number on the recipe card. The lid closes, each apple is counted aloud, the blender whirs and a cheer plays.

It runs in any modern browser and is designed for iPad / touch screens. It's a single HTML file with no build step and no dependencies.

**Play it:** `https://<your-username>.github.io/juice-time/` (after GitHub Pages is enabled; see below)

## Why it's built this way

The game can't be lost, and a child can't make a mistake. Success comes only from reaching the target exactly:

- The recipe card shows the number and the fruit (for example **3 🍎 apples**) and reads it aloud.
- An apple dropped anywhere other than the jar floats back to the basket. No penalty.
- When the jar holds the right number of apples, the leftover apples grey out and can't be added. Over-filling is impossible.
- There's no "blend" button to press too early. The lid closes by itself, then each apple lights up and is counted out loud ("1", "2", "3").
- After the count, the blender runs and the apples turn into smooth juice, then a cheer plays. The juice count in the top-right corner goes up by one.
- A big **Next** button starts the next level.

Levels go 1, 2, 3… up to a chosen maximum, then mix randomly within that range. The visuals are calm: no flashing and no sudden loud sounds.

## How to play

1. Open the page and tap the big **Play** button. Browsers, especially on iPad, keep sound off until the first tap.
2. Drag apples from the basket into the blender.
3. Watch, listen, then tap **Next**.

Tap the recipe card at any time to hear the instruction again.

**iPad tips:** make sure silent mode is off. For a full-screen, app-like experience, use Safari → Share → **Add to Home Screen**.

## Grown-up settings

Press and **hold** the small gear in the top-right corner for 1 second. A quick tap from a child won't open it.

| Setting | What it does |
|---|---|
| Volume | Master volume for sounds and speech |
| Highest number | Levels go up to this (1–10), then mix |
| Say the recipe | Reads "Put in 3 apples" at the start of each level |
| Voice | Automatic, or any English voice on this device (plays "1, 2, 3" to preview) |
| Tap also adds a fruit | Off = dragging only |
| Blender sound / Cheer sound | Replace the built-in sounds with your own audio file (for example a recording of your real blender) |
| Start again from 1 | Resets the level and the juice count |

Settings, progress and custom sounds are saved only in that browser on that device (localStorage / IndexedDB). Nothing is uploaded anywhere.

## Sounds

- **Blender:** synthesized live with the Web Audio API (motor hum, noise and spin-up / spin-down). It has a low rumble for computer speakers plus a mid-range motor whine and hiss, because phone speakers can't play bass.
- **Counting and cheer:** the device's built-in text-to-speech. The cheer uses a high pitch, so it sounds cartoonish rather than like real children.
- **The voice differs between devices.** Browsers can only use voices installed on the device. *Automatic* picks a female English voice where it recognises one (Samantha on Apple, Google US English in Chrome, Aria / Jenny / Zira on Windows), otherwise the device default. Choose a specific one under **Voice** in the grown-up settings.
- For the most familiar experience, load your own recordings in the grown-up settings.

## Run it locally / host it

- **Locally:** download `index.html` and open it in Chrome, Edge, Safari or Firefox on a computer.
- **GitHub Pages:** repo **Settings → Pages → Deploy from a branch → `main` / root**. The game is then available at `https://<your-username>.github.io/<repo-name>/`.

## Ideas / roadmap

- More fruits, each with its own juice colour, as later levels
- Recipes with two kinds of fruit
- Optional running count on the recipe card

## Credits and disclaimer

Inspired by the "Moose Juice" activity in *Moose Math*. This project is **not affiliated with, endorsed by, or connected to** Duck Duck Moose or Khan Academy. All code, artwork (inline SVG) and synthesized sounds here are original. Font: [Baloo 2](https://fonts.google.com/specimen/Baloo+2) (SIL Open Font License), loaded from Google Fonts.

## License

[MIT](LICENSE)
