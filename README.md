# Corne keymap

ZMK config for a Corne on nice!nano v2 with nice!view displays. Firmware is built by
GitHub Actions on every push; grab the `firmware` artifact from the latest run and flash
left, then right. Press reset once after flashing.

<p align="center"><img src="screen/docs/gallery/screens.gif" width="504" alt="The left screen with a runestone, the battery, the layer, the last key and three gems; the right screen with animated scenes"></p>

The left screen shows the connection as a runestone, the battery, the layer, the last key and
the Bluetooth profiles as gems. The right one plays a [gallery of 62 scenes](#the-gallery).

All scenes with music (sound on). A workflow keeps
[this video](https://github.com/MartyJRE/zmk-config-corne-ta/releases/download/gallery/corne-fantasy-screens.mp4)
up to date:

https://github.com/user-attachments/assets/94325252-a32f-4624-952b-e38eaa7ec11c

## Keymap

The picture below is generated from `config/corne.keymap` by
[keymap-drawer](https://github.com/caksoylar/keymap-drawer) on every push that touches
the keymap, so it is always current.

![Keymap](keymap-drawer/corne.svg)

## Layout notes

- Holds: `Q W R T A S Z X C V B` send Cmd + letter, `/` sends Cmd + `/`, `N` holds Cmd, `D F G H J K` send brackets; the outer left home key is Esc on tap, Ctrl on hold.
- Thumbs: Numbers / Space (Cmd) / Backspace and Tab (Cmd) / Enter (Alt) / Symbols.
  Holding Numbers and Symbols together gives the System layer. Space + Enter together gives the Macro layer: tap for one key, hold for several.
- Combos: `J`+`K` Escape, `F`+`J` Caps Word, `I`+`O` Delete, `C`+`V` underscore, Space+Enter Macro layer.
- The Macro layer drives IntelliJ refactorings through the Meh (Ctrl+Alt+Shift) chords, and tmux through
  `Ctrl+B` sequences (pane arrows sit where the Numbers arrows are, `G` toggles claudia).

## The gallery

The right screen starts with a random scene. It shows the next one after each pause of a minute
and every 10 minutes of use. The scenes are 1-bit pixel art, 68 x 126 px, drawn by
[`gen_scenes.py`](screen/tools/gen_scenes.py); [`screen/README.md`](screen/README.md) says how to
add one.

### Middle-earth: the Elder Days

![16 scenes, from the Ainulindale to the shards of Narsil](screen/docs/gallery/elder-days.gif)

### Middle-earth: the Third Age

![25 scenes, from Bag End to the coronation of Elessar](screen/docs/gallery/third-age.gif)

### Westeros

![The Wall, a weirwood, Dragonstone, Harrenhal, the Iron Throne, King's Landing and the banners of eight houses](screen/docs/gallery/westeros.gif)

### Dune and The Witcher

![Arrakis, two sandworms, the God Emperor, the wolf medallion, Kaer Morhen and Cintra](screen/docs/gallery/dune-and-the-witcher.gif)

The firmware of the right half needs nice!nano bootloader 0.11.0 once it is larger than 540 KB:
older versions silently drop the rest. `INFO_UF2.TXT` on the bootloader drive shows the version.
