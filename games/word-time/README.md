# Word time

A gentle spelling game for young children who are starting to read. It follows [Juice time](../juice-time/) (counting) and [Alphabet time](../alphabet-time/) (letters). A picture appears with its word, the word is sounded out ("Cat… kuh, ah, tuh… Cat"), and the child spells it by dragging letter tiles into the blanks, from the first letter to the last.

Each word has three levels:

1. **Letters in place.** Each letter sits right under its own blank. Only the next letter can be picked up. It glows, and its blank pulses.
2. **Letters shuffled, with help.** The letters are mixed up, but the next letter still glows and is the only one that can be picked up.
3. **Letters shuffled, no help.** Any letter can be picked up and nothing glows. A letter that doesn't go in the next blank floats back and says its sound. A small **skip** arrow at the top moves straight on to the next word.

Then the next word starts at level 1.

It runs in any modern browser and is made for iPad / touch screens, **held sideways**. It's a single HTML file with no build step. The font and the home button come from `../shared/`, and the game still works without them.

## Why it's built this way

The game can't be lost, and nothing a child does is treated as a mistake:

- **Levels 1 and 2 are errorless.** Only the right letter can be picked up, so the word always comes out right. Other letters are greyed out. Touching one makes the right letter pulse again.
- **Letters only ever go into the next blank.** Dropping a letter anywhere over the word puts it in the next blank, so the child doesn't need to aim precisely. Dropping it anywhere else just floats it back.
- **Level 3 is still gentle.** A letter that doesn't belong in the next blank floats back and says its own sound ("tuh"). There's no buzzer, no red and no score. After 3 tries on the same blank, the right letter starts to glow, like in level 2. The child still places it themselves, because the game never fills a blank by itself.
- **Repeated letters are all fine.** In BANANA, any A works.
- **The way to go is shown.** The next blank always pulses. If the child pauses, a faint copy of the glowing letter glides into its blank.
- Each letter says its sound as it lands. The finished word is said, the letters hop, a cheer plays and a star fills in at the top (one star per level).

The visuals are calm: no flashing and no sudden loud sounds.

## Sideways only

The game is laid out for a device held sideways. Web pages can't lock the screen orientation on iPad or iPhone, so when the device is held upright, a **Turn me sideways** screen covers the game and everything pauses, including speech. Turning the device back carries on from the same spot.

## How to play

1. Hold the device sideways, open the page and tap the big **Play** button. Browsers, especially on iPad, keep sound off until the first tap.
2. Listen to the word being sounded out.
3. Drag the glowing letter up into the green blank, one letter after another.

Tap the speaker in the top-left corner to hear the word sounded out again. Tap the picture to hear the word.

**iPad tips:** make sure silent mode is off. For a full-screen app that works without internet, [install the menu](../README.md#install-it).

To go back to the menu, press and **hold** the house in the top-left corner for 1 second. On the start screen, a tap is enough.

## Grown-up settings

Press and **hold** the small gear in the top-right corner for 1 second. A quick tap from a child won't open it.

| Setting | What it does |
|---|---|
| Volume | Master volume for sounds and speech |
| Voice | Automatic, or any English voice on this device (plays a short sample) |
| Each letter says | **Its sound** ("kuh, ah, tuh", the default) or **its name** ("C, A, T") |
| Say the word first | Level 1 starts by sounding out the word. Levels 2 and 3 start by saying it |
| Play level 3 | Off: each word goes level 1, level 2, next word |
| Help in level 3 | After 3 tries on a blank, the right letter glows |
| Show the way | A faint letter glides to its blank when the child pauses |
| Tap also places a letter | Off = dragging only |
| Move on by itself | Off: a big **Next** button appears after each level, so the child (or you) decides when to go on |
| Go to word | Jump to any word (it starts at level 1) |
| Start again | Back to the first word, and clears the words-done count |

Settings and progress are saved only in that browser on that device (localStorage). Nothing is uploaded anywhere.

## The words

Words that sound out one letter at a time come first, then words with letter pairs, silent letters and longer words:

| | | | | | |
|---|---|---|---|---|---|
| Cat | Dog | Sun | Van | Nest | Egg |
| Fish | Moon | Tree | Kite | Leaf | Banana |
| Pizza | Apple | Grapes | House | Juice | Queen |
| Zebra | Orange | Rainbow | Umbrella | Watermelon | Xylophone |
| Yo-yo | Ice cream | | | | |

The pictures are the same ones as in Alphabet time.

### Sounds (phonics)

Each word in the `LIST` in `index.html` is split into its sounds, for example `'C:kuh A:ah T:tuh'`:

- Letters that make one sound together share it: `OO:oo` in MOON, so both O tiles say "oo". The same goes for `SH`, `EE`, `EA` and `PH`.
- An empty sound is a silent letter (`E:` in KITE). It clicks into place without speaking.
- `_` is a space and `-` a dash (ICE CREAM, YO-YO). They're already in place and are never dragged.

The sounds are spelled the way text-to-speech voices read them best ("kuh", "ah", "sss"). Voices differ between devices, so if one reads a sound oddly, change its spelling in `LIST`, or switch **Each letter says** to **Its name**.

## Speech

Speech uses the device's built-in text-to-speech, so the voice differs between devices. *Automatic* picks the most natural-sounding English voice on the device: a neural "Natural" voice in Microsoft Edge, a downloaded "Enhanced" or "Premium" voice on Apple devices, Google's voice in Chrome, otherwise a friendly female voice such as Samantha or Zira. Apple's novelty voices (Bubbles, Zarvox and so on) are never picked. In the grown-up settings, the most natural voices are marked ★, and a tip explains how to download a better voice when the device has none. Each kind of line has its own tone: instructions are calm, praise is a little brighter, letters and numbers are slow and clear. Letter names are spoken at the end of a sentence ("C."), because some voices read a lone "A" as the word "a". All other sounds (chimes, clicks, fanfare) are synthesized with the Web Audio API.

**On iPad / iPhone,** web pages can only use the device's built-in voices: Safari (and every other iOS browser, which all use Safari's engine) doesn't offer downloaded *Enhanced* or *Premium* voices to web pages, so downloading one doesn't change the game's voice. The settings tip is hidden there for that reason. On Windows, Microsoft Edge has natural voices built in.

## Run it locally / host it

- **Locally:** download `index.html` and open it in Chrome, Edge, Safari or Firefox. On a computer, make the window wider than it is tall.
- **Online:** https://krishnantech.github.io/spectrum-lab/word-time/, or from the [menu of all the games](../), which can be installed and works without internet. It's published automatically from `main`.

## Tests

`tests/play.test.js` is a browser test with [Playwright](https://playwright.dev). It opens the game in a real Chromium browser emulating an iPad and three phones, all held sideways, and plays it with drags like a child would. It checks:

- the levels, glowing letters and help after 3 tries
- the phonics order and the skip arrow
- progress being saved and the turn-sideways screen
- the grown-up settings
- that the longest words fit on the smallest phone

Speech is replaced by a stub that records what would be said, so no voices are needed.

```
cd games/word-time/tests
npm install
npx playwright install chromium
npm test
```

Screenshots of each step are saved in `tests/screenshots/`. They aren't committed. The test can't check how the device voices actually sound, so listen on a real device for that.

## Ideas / roadmap

- Lowercase letters
- Extra letters that aren't in the word, for a later level
- Load your own photos and words (family names, favourite toys)
- Record your own voice for the sounds

## Credits

All code, artwork (inline SVG) and synthesized sounds here are original. Font: [Baloo 2](https://fonts.google.com/specimen/Baloo+2) (SIL Open Font License), in `../shared/`.

## License

[MIT](LICENSE)
