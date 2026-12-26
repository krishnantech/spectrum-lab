# Alphabet time

A gentle alphabet-learning game for young children who like tracing on a screen. It is a companion to [Juice time](../juice-time/), which teaches counting. Each letter from A to Z has two steps:

1. **Trace it.** A big letter fills the screen with a dotted line down the middle. The child follows it with a finger and coloured ink fills in behind.
2. **Match it.** The letter the child just traced sits on the left. On the right are two pictures, one above the other, each with its name, for example **A**pple and **B**anana. The first letter of each name is a capital and in bold, so it can be matched by eye. Tapping the picture that starts with the letter moves on to the next letter.

It runs in any modern browser and is made for iPad / touch screens. It's a single HTML file with no build step. The font and the home button come from `../shared/`, and the game still works without them.

## Why it's built this way

The game can't be lost, and nothing a child does counts as a mistake:

- **Tracing only ever adds ink.** The ink stays on the letter's line, so the finished letter always looks neat. Going off the letter does nothing, with no buzzer and no rubbing out. Lifting the finger keeps the progress, and the next touch carries on from the green dot.
- **The way to go is shown.** A pulsing green dot marks where to start, with a number when the letter has more than one stroke, and an arrow points the way. If the child pauses, a soft dot glides along the line to show the way.
- **Touching the wrong place** makes the start dot pulse, as a hint.
- **The wrong picture is not "wrong".** Tapping it just says its name ("Banana."), the card fades back, and the right card gently pulses. There's no negative sound.
- **The right picture** gets a green tick, stars and a cheer: "Yes! Apple starts with A."
- Every finished stroke plays a chime, and the ink plays rising notes as it fills, so tracing itself feels rewarding.

Letters are traced in the usual teaching order and direction (for example, A: left slant down, right slant down, then the bar across). The visuals are calm: no flashing and no sudden loud sounds.

## How to play

1. Open the page and tap the big **Play** button. Browsers, especially on iPad, keep sound off until the first tap.
2. Trace the letter, starting at the green dot.
3. Tap the picture that starts with that letter.

Tap the speaker in the top-left corner to hear the instruction again. Tap the big letter on the picture screen to hear the letter. The strip at the top shows which letters are done.

**iPad tips:** make sure silent mode is off. For a full-screen app that works without internet, [install the menu](../README.md#install-it).

To go back to the menu, press and **hold** the house in the top-left corner for 1 second. On the start screen, a tap is enough.

## Grown-up settings

Press and **hold** the small gear in the top-right corner for 1 second. A quick tap from a child won't open it.

| Setting | What it does |
|---|---|
| Volume | Master volume for sounds and speech |
| Voice | Automatic, or any English voice on this device |
| Say the instructions | "Trace the letter A", "Which one starts with A?" |
| Follow the stroke order | On: one stroke at a time, in order and direction, with a numbered dot and arrow. Off: any stroke, in either direction |
| Show the way | A dot glides along the line when the child pauses |
| Tracing help | How close the finger must stay to the line: Extra easy, Easy (default) or Neat |
| Move on by itself | Off: a big **Next** button appears after each step, so the child (or you) decides when to go on |
| Go to letter | Jump to any letter |
| Start again from A | Clears the progress strip |

Settings and progress are saved only in that browser on that device (localStorage). Nothing is uploaded anywhere.

## The pictures

| | | | | | |
|---|---|---|---|---|---|
| A Apple | B Banana | C Cat | D Dog | E Egg | F Fish |
| G Grapes | H House | I Ice cream | J Juice | K Kite | L Leaf |
| M Moon | N Nest | O Orange | P Pizza | Q Queen | R Rainbow |
| S Sun | T Tree | U Umbrella | V Van | W Watermelon | X Xylophone |
| Y Yo-yo | Z Zebra | | | | |

The other picture on each match screen is taken at random from another letter, so it always starts with a different letter. The pictures and words live in the `WORDS` list in `index.html`, and the letter shapes in `STROKES`, if you want to change them.

## Speech

Speech uses the device's built-in text-to-speech, so the voice differs between devices. *Automatic* picks the most natural-sounding English voice on the device: a neural "Natural" voice in Microsoft Edge, a downloaded "Enhanced" or "Premium" voice on Apple devices, Google's voice in Chrome, otherwise a friendly female voice such as Samantha or Zira. Apple's novelty voices (Bubbles, Zarvox and so on) are never picked. In the grown-up settings, the most natural voices are marked ★, and a tip explains how to download a better voice when the device has none. Each kind of line has its own tone: instructions are calm, praise is a little brighter, letters and numbers are slow and clear. Letters are always spoken at the end of a sentence ("Which one starts with A?"), because some voices read a lone "A" in the middle of a sentence as the word "a".

**On iPad / iPhone,** web pages can only use the device's built-in voices: Safari (and every other iOS browser, which all use Safari's engine) doesn't offer downloaded *Enhanced* or *Premium* voices to web pages, so downloading one doesn't change the game's voice. The settings tip is hidden there for that reason. On Windows, Microsoft Edge has natural voices built in.

## Run it locally / host it

- **Locally:** download `index.html` and open it in Chrome, Edge, Safari or Firefox.
- **Online:** https://krishnantech.github.io/spectrum-lab/alphabet-time/, or from the [menu of all the games](../), which can be installed and works without internet. It's published automatically from `main`.

## Ideas / roadmap

- Lowercase letters, and matching uppercase to lowercase
- Letter sounds (phonics) as well as letter names
- More than one picture per letter, chosen at random
- Load your own photos (for example family names or favourite toys)

## Credits

All code, artwork (inline SVG) and synthesized sounds here are original. Font: [Baloo 2](https://fonts.google.com/specimen/Baloo+2) (SIL Open Font License), in `../shared/`.

## License

[MIT](LICENSE)
