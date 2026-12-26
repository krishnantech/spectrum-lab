# Game time

A picture menu for the games in this folder: [Juice time](juice-time/) (counting), [Alphabet time](alphabet-time/) (letters) and [Word time](word-time/) (spelling).

**Play:** https://krishnantech.github.io/spectrum-lab/

## Install it

It then has its own icon, opens full screen and works without internet.

- **iPad / iPhone:** open the link in Safari → Share → **Add to Home Screen**.
- **Android:** open the link in Chrome → menu → **Install app**.

Open the new icon once while online, so it can save the games on the device. To check, press and hold the gear on the menu: it says whether the games work without internet, and which version is on the device.

Progress and settings are saved on the device. On iPad and iPhone the installed app keeps its own, separate from Safari's.

## Going back to the menu

While playing, press and **hold** the house in the top-left corner for 1 second, so a child doesn't leave by accident. On a game's start and finished screens, a tap is enough.

## How it's put together

| | |
|---|---|
| `index.html` | The menu |
| `<game>/index.html` | One game per folder, each a single file |
| `shared/` | The font, and the script that adds the home button and turns on offline support |
| `sw.js` | Offline support |
| `manifest.webmanifest`, `icons/` | Name and icon of the installed app |

**Publishing:** a push to `main` that changes this folder runs `.github/workflows/deploy-games.yml`. It builds the site with `scripts/build-games-site.sh`, which also writes the version and the list of files to save into `sw.js`, so there's nothing to update by hand.

**Updates on the device:** when it's online, opening the menu or a game downloads a new version in the background. The next game opened uses it.

**Adding a game:**

1. Put it in its own folder as `index.html`.
2. Copy the `manifest`, `apple-touch-icon` and `shell.css` lines from another game's `<head>`, and the `shell.js` line from the end of its `<body>`. The home button goes into the page's `<header>`, `#start` and `#fin`.
3. Add a tile to the menu, and the folder name to `GAMES` in `tests/shell.test.js`.

## Tests

```
cd games/tests
npm install
npx playwright install chromium
npm test
```

They check the menu, the home buttons on several screen sizes, playing without internet and updating. Word time has its own tests in `word-time/tests/`.

## Credits

Font: [Baloo 2](https://github.com/EkType/Baloo2), SIL Open Font License (`shared/baloo2-OFL.txt`).
