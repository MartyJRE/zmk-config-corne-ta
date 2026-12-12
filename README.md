# Corne keymap

ZMK config for a Corne on nice!nano v2 with nice!view displays. Firmware is built by
GitHub Actions on every push; grab the `firmware` artifact from the latest run and flash
left, then right.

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
