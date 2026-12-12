# Screen

The nice!view status screen of this keyboard: a vendored copy of
[nice!view themes](https://github.com/matthewwalk/nice-view-themes)
(commit 2d48d44, MIT, see LICENSE) with one change and one theme of its own:

- `widgets/profiles*/`: the profile row shows as many profiles as the
  firmware has (3 here, see `cmake-args` in `../build.yaml`), not a fixed 5.
- `themes/martin.toml`: the theme this keyboard uses (`CONFIG_NICE_VIEW_THEMES_THEME`
  in `../config/corne.conf`).

## Change the right half's art

1. Put a PNG or an animated GIF in `art/` (1-bit black and white, up to
   68 px wide; the free area on the right half is 68 x 120 px, y 38 to 158).
2. In `themes/martin.toml`, point the `art` box's `file` at it and set its
   `w`, `h` (the image size) and `x`, `y`.
3. Run `make assets` here (needs [uv](https://docs.astral.sh/uv/)). It checks
   the layout, writes the C to `boards/shields/nice_view_themes/generated/`
   and previews to `docs/themes/martin/`.
4. Commit everything and push; GitHub Actions builds the firmware.

`make editor` opens the pixel editor in the browser for drawing art and
moving boxes. `README-upstream.md` is the module's full documentation.
