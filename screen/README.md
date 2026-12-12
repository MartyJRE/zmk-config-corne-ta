# Screen

The nice!view status screen of this keyboard: a vendored copy of
[nice!view themes](https://github.com/matthewwalk/nice-view-themes)
(commit 2d48d44, MIT, see LICENSE) with these changes:

- `widgets/profiles*/`: the profile row shows as many profiles as the
  firmware has (3 here, see `cmake-args` in `../build.yaml`), not a fixed 5.
- `widgets/runestone/`, `widgets/profiles_gems/`, `layer_big` in `widgets/layer/`
  and `keyname_lines` in `widgets/keyname/`: the widgets of the theme, with the
  fonts `tiny` and `alkhemikal_2x`.
- `widgets/art/`: an art box can show a gallery. It starts with a random scene
  and shows the next one after each wake from idle, and after
  `CONFIG_NICE_VIEW_THEMES_GALLERY_MINUTES` (10) of use. The frames are packed
  (`art_codec.h`), and the widget unpacks one at a time.
- `themes/martin.toml`: the theme this keyboard uses (`CONFIG_NICE_VIEW_THEMES_THEME`
  in `../config/corne.conf`).

## Change the right half's gallery

The scenes are functions in `tools/gen_scenes.py`, which draws them as GIFs.

1. Change or add a scene, then draw it and look at it:
   `uv run --locked tools/gen_scenes.py --preview /tmp/scenes.html balrog`
   (no name draws them all). Your own 1-bit PNG or GIF in `art/` works too, if
   it is 68 x 126 px like the others.
2. List its file in `gallery` in `themes/martin.toml`, in the order to show.
3. Run `make assets` here (needs [uv](https://docs.astral.sh/uv/) and a C
   compiler). It checks the layout, writes the C to
   `boards/shields/nice_view_themes/generated/` and previews to
   `docs/themes/martin/`.
4. Add a new scene to `WORLDS` in `tools/gen_scenes.py`: the pictures of the
   main README show the scenes in that order.
5. Commit everything and push; GitHub Actions builds the firmware. On `master`
   the Gallery workflow also redraws those pictures and replaces the video of
   the `gallery` release. `make gallery` and `make video` do the same here.

The player in the main README is the one part that no workflow can replace:
GitHub plays only videos that were dropped into a text box on its site. Drop
the new one into a new issue, without sending it, and put its link in the
README.

A scene takes about 3 KB of flash. The build log of `corne_right` shows how
much is left: the nice!nano bootloader writes only up to 0xEA000, so
`nice_view_themes.overlay` ends the code partition there. This needs bootloader
0.11.0, as on both halves: 0.5.0 stops at 0xAD000. `INFO_UF2.TXT` on the
bootloader drive shows the version.

The lion in `tools/scene_masks/` comes from
[Heraldic Lion Rampant - Red](https://commons.wikimedia.org/wiki/File:Heraldic_Lion_Rampant_-_Red.svg)
by Pbrks (CC0). The tengwar of `ring_verse.png` are set in
[Alcarin Tengwar](https://github.com/Tosche/Alcarin-Tengwar) by Toshi Omagari (SIL Open Font
License 1.1), from its sample text of the Ring-verse.

`make editor` opens the pixel editor in the browser for drawing art and
moving boxes. `README-upstream.md` is the module's full documentation.
