[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/mattwalk)

# nice!view themes

A ZMK custom status screen for the nice!view, with themes. A theme puts
widgets (live state, such as the battery, the WPM and the layer), text and
art (a PNG, or an animated GIF that plays) in boxes on each half of the
screen. You can change a theme or make a new one with no C code. It is
based on [nice-view-gem](https://github.com/M165437/nice-view-gem) by
Michael Schmidt-Voigt.

| Central | Peripheral |
| --- | --- |
| ![Central display, default theme](docs/themes/gem/central.png) | ![Peripheral display, default theme](docs/themes/gem/peripheral.png) |

The [theme gallery](docs/themes/README.md) shows each theme. See
[Themes](#themes).

## Usage

Add the module to your `config/west.yml`:

```yaml
manifest:
  remotes:
    - name: zmkfirmware
      url-base: https://github.com/zmkfirmware
    - name: matthewwalk
      url-base: https://github.com/matthewwalk
  projects:
    - name: zmk
      remote: zmkfirmware
      revision: main
      import: app/west.yml
    - name: nice-view-themes
      remote: matthewwalk
      revision: main
  self:
    path: config
```

Use the `nice_view_themes` shield in place of `nice_view` in your
`build.yaml`:

```yaml
include:
  - board: nice_nano//zmk
    shield: sofle_left nice_view_adapter nice_view_themes
  - board: nice_nano//zmk
    shield: sofle_right nice_view_adapter nice_view_themes
```

Enable the custom status screen in your `.conf` file:

```conf
CONFIG_ZMK_DISPLAY=y
CONFIG_ZMK_DISPLAY_STATUS_SCREEN_CUSTOM=y
```

## Configuration

| Option | Type | Description | Default |
| --- | --- | --- | --- |
| `CONFIG_NICE_VIEW_THEMES_THEME` | string | The theme of the screen: the name of a file in `themes/`, without `.toml`. See [Themes](#themes). | `"gem"` |
| `CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE` | bool | Use a fixed range for the WPM chart and gauge. Set to `n` for a range that follows the last 10 values. | y |
| `CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE_MAX` | int | The maximum of the fixed WPM range. | 100 |
| `CONFIG_NICE_VIEW_THEMES_ANIMATION` | bool | Play the art of the theme that is an animated GIF. Set to `n` to show only its first frame. | y |
| `CONFIG_NICE_VIEW_WIDGET_INVERTED` | bool | Invert the display colors. | n |

The shield sets `CONFIG_ZMK_DISPLAY_BLANK_ON_IDLE=n`, so the screen stays on.
Set it to `y` in your `.conf` to turn the screen off when the keyboard is idle.

## Themes

A theme is a complete look of the screen: a file `themes/<theme>.toml`
with the font of the widgets and the boxes of each half. The firmware has
the generated C of each theme, and `CONFIG_NICE_VIEW_THEMES_THEME` selects one.
Set it in your `.conf`:

```conf
CONFIG_NICE_VIEW_THEMES_THEME="<theme>"
```

The [theme gallery](docs/themes/README.md) shows the previews of each theme.

The build stops with the list of the themes if the option names no theme.
Both halves of a keyboard use the same `.conf`, so they show the same
theme.

To add a theme, copy a file of `themes/` to a new file (use a-z, 0-9 and
`_` in its name), change its `description` and its boxes, and run
`make assets`. The script writes the C to
`boards/shields/nice_view_themes/generated/`, the previews to
`docs/themes/<theme>/`, and the theme to the gallery. Commit all of them, and open a pull request to add
the theme to this repo.

## Customize the screen

The themes, the art and the generated C are in this repo, and your
zmk-config cannot change them. To customize the screen, fork this repo,
add or change a theme in the fork, run `make assets`, and commit the
result. Then set the `nice-view-themes` project in your `config/west.yml` to
your fork (`remote` and `revision`), and set `CONFIG_NICE_VIEW_THEMES_THEME`.

A theme file gives the font of the widgets and what shows where on each
half. Each line in `central` and `peripheral` is one box on the screen, in
portrait px (68 px wide and 160 px tall, as the previews show):

```toml
description = "One line about the theme, for the gallery."
font = "alkhemikal"

central = [
  { text = "SIG", x = 0, y = 0, w = 25, h = 16 },
  { widget = "output", x = 43, y = 0, w = 24, h = 15 },
  { widget = "wpm_chart", x = 0, y = 64, w = 68, h = 35 },
  # ...
]
peripheral = [
  # ...
  { widget = "art", file = "eye.gif", x = 0, y = 34, w = 68, h = 126 },
]
```

A box shows one of these:

- **widget**: live state, drawn by C code in a folder of
  `boards/shields/nice_view_themes/widgets/`.
- **art**: the `art` widget shows the image that `file` names, a file of
  `art/` at the top of the repo. A PNG is a still
  image, and an animated GIF plays. `w` and `h` are the size of the image.
- **text**: a fixed label. Add `font = "<folder>"` to use a font folder of
  `fonts/` (the default is the font of the theme), and `align = "center"`
  or `align = "right"` to align it in the box.

| Widget | Shows | Halves |
| --- | --- | --- |
| `output` | The USB or Bluetooth badge. On the peripheral, the link to the central. | both |
| `battery` | The battery level, with a bolt when it charges. | both |
| `keyname` | The name of the last key that you pressed. | central |
| `wpm_chart` | The WPM of the last 10 updates as a line on the grid. | central |
| `wpm` | The current WPM. | central |
| `wpm_gauge` | The current WPM as a needle on the gauge. | central |
| `profiles` | The 5 Bluetooth profiles, and which one is active. | central |
| `profiles_squares` | The 5 Bluetooth profiles as squares. The active profile is a filled square. | central |
| `profiles_skulls` | The 5 Bluetooth profiles as skulls in two rows. The active profile has crossed bones and the indicator above it. | central |
| `layer` | The name of the highest active layer, in lowercase. | central |
| `layer_upper` | The name of the highest active layer, in uppercase. | central |
| `art` | A PNG, or an animated GIF that plays. | both |

The peripheral half gets only its battery and its link to the central. A
central widget on the peripheral shows no data.

To move, add or remove something, change the theme file and run
`make assets`. The script stops with a message if a box is off the
screen, if two boxes overlap, or if a widget's icons do not fit in its box.
Then look at the previews in `docs/themes/<theme>/` and build the firmware. To add, move, resize or
delete the boxes with the mouse, use the Layout view of the
[pixel editor](#pixel-editor).

### Key names (`keyname`)

The `keyname` widget shows the name of the last key that you pressed, for
example `a`, `A`, `!`, `enter`, `vol+` or `g+c` (GUI and C). A prefix
gives each modifier:

| Prefix | Modifier |
| --- | --- |
| `c` | Control |
| `a` | Alt or Option |
| `s` | Shift, only when the shifted character is not shown |
| `g` | GUI (Command, Windows or Super) |

Names show in lowercase. Shift alone shows the uppercase letter or the
shifted symbol, for example `A` for Shift+A and `!`
for Shift+1.

### Add a widget

A widget is a draw function in a new folder of
`boards/shields/nice_view_themes/widgets/`, in a C file with the name of the
folder (`charge_bar/charge_bar.c`). It draws from the top left of its box
and stays inside `w` x `h`. `WIDGET_DEFINE` gives it a name for the theme
and the parts of the state that make it draw again:

```c
#include "widget.h"

static void draw_charge_bar(lv_obj_t *canvas, int32_t w, int32_t h,
                            const struct status_state *state) {
    lv_draw_rect_dsc_t rect_dsc;
    init_rect_dsc(&rect_dsc, LVGL_FOREGROUND);
    canvas_draw_rect(canvas, 0, 0, w * state->battery / 100, h, &rect_dsc);
}

WIDGET_DEFINE(charge_bar, draw_charge_bar, STATE_BATTERY, 0);
```

Then put `{ widget = "charge_bar", x = 0, y = 36, w = 68, h = 4 }` in a
theme. The last argument of `WIDGET_DEFINE` is a period in ms: if it is
more than 0, the widget also draws again at that interval, for an animation
that the code makes. `src/widget.h` lists the state parts, and `src/util.h`
has the drawing helpers and `struct status_state`. A widget for other state
needs a field in `struct status_state` and a listener in `src/screen.c`
that sets it.

The icons of a widget are 1-bit PNG files in the `assets/` folder of its
folder. After `make assets`, the C code uses each one by the name of the
folder and the file: `charge_bar/assets/plug.png` is `charge_bar_plug`, an
`lv_img_dsc_t`. Use a-z, 0-9 and `_` in the file names.

The previews show a widget that has no preview function as an outline of
its box. To show sample data, add a function to `PREVIEWS` in
`tools/gen_assets.py`.

## Change the art, icons and font

All themes share the images and the fonts:

- The art is in `art/`. An art
  box of a theme names its file with `file`. Two art files must not have
  the same name with other extensions (`eye.png` and `eye.gif`).
- The icons of a widget are in the `assets/` folder of its widget folder,
  for example `widgets/profiles/assets/active.png` and `inactive.png`. To
  change an icon, change its file and run `make assets`. The C code does
  not change. A theme that needs other icons uses another widget, for
  example `profiles_skulls` in place of `profiles`.
- The fonts are the folders of `fonts/`. A theme names the font of its
  widgets with `font`.

- The art is 1-bit, drawn as it looks on the display: white is a
  lit pixel and black is the background. Art with colors also works: a
  pixel is lit when the brightest of its red, green and blue is 128 or more,
  so a red pixel is lit and a dark gray pixel is not. A PNG gives a still image. An
  animated GIF plays in a loop, and each frame stays for its duration in the
  GIF. The preview shows the first frame. The theme gives its place, and
  its box has the size of the image.
- The two Bluetooth profile icons are 1-bit and must be the same size. Five
  of them with 3 px between them must fit in the width of the `profiles`
  box. The row stays centered in the box.
- The `profiles_skulls` widget uses the two skull icons and the indicator.
  Profiles 1, 3 and 5 are in the top row, and 2 and 4 in the bottom row.
  Neighbor columns overlap 1 px (in different rows), so two skulls in one
  row are 2 x (skull width - 1) px apart. The active skull is centered on
  the inactive skull, on the same bottom line, so its bones can go above
  and to the sides. The indicator is 1 px above the active skull. The
  group stays centered in the box. Draw the icons at even widths: the
  screen is 68 px wide, so only a group of even width is in the center.
- The two `profiles_squares` icons must be the same size. Five of them
  with 4 px between them must fit in the width of the box.
- The gauge icon (`widgets/wpm/assets/gauge.png`) is the area that the
  needle sweeps, and the widget centers it in its box. The pivot of the
  needle is below the middle column of the icon. The tip touches the top
  row when the needle points up, and the left and right edges at the ends
  of the scale. The needle starts 13 px from the pivot. Change the width of
  the icon to change the length of the needle. The generator stops if the
  needle goes off the icon.
- The charging bolt sits on the baseline of the font of the theme.
- The output icons are the full badge (24 x 15 px), and the widget centers
  them in its box. The other icons are 1-bit PNGs of the same kind.

To draw them, use the [pixel editor](#pixel-editor).

`tools/gen_assets.py` converts the fonts, icons and art to LVGL C in
`boards/shields/nice_view_themes/generated/`, and the layout of each theme to
`generated/<theme>/`. It also writes previews of both displays to
`docs/themes/<theme>/`, drawn with the same glyphs and icons. Run it after
you change a theme, a font, an icon or the art:

```sh
make assets  # the same as: uv run --locked tools/gen_assets.py
```

### Pixel editor

![The pixel editor with the frames of the eye art](docs/editor.png)

The 1-bit pixel editor runs in your browser. Use one of these:

- Open it online at <https://matthewwalk.github.io/nice-view-themes/>.
- Download `pixel-editor.html` from the
  [latest release](https://github.com/matthewwalk/nice-view-themes/releases/latest)
  and open it.
- In a clone of this repo, run `make editor`.

It opens on the Layout view: select a theme, add, move, resize and delete
the boxes of its layout, and open the icons or the art of a box. Its Pixels view has a pen,
an eraser, a selection that you can move, undo, zoom, animation frames with
onion skin, a duration for each frame, and a 1x preview that plays the
animation. It opens and saves PNG and animated GIF files. In Chrome and
Edge, Save writes back to the file that you opened. Other browsers download
the file.

See [docs/pixel-editor.md](docs/pixel-editor.md) for the steps to change the
art, the shortcuts and the file formats.

### Fonts

A theme names the font of its widgets with `font`, and each text box with
no `font` uses it too. A font is a folder in `fonts/` with a glyph sheet
(`sheet.png`) and a `font.toml`. To use another font for a text box, add
its folder and give the text box `font = "<folder>"`. The firmware gets
only the fonts that it uses. `font.toml` gives the cell size, the
baseline, the line metrics, the space width, the credit, and `chars`: the
characters of the cells in reading order. Draw each character from the
left edge of its cell. The rows above the baseline row are for the glyph,
the rows below it for descenders, and the space has no cell. In the pixel
editor, open the font from a text box: the sheet shows its cells, the
baseline and the character of each cell.
If a cell is empty, the screen draws its character from the LVGL default
font (unscii 8, an 8 px font, in the ZMK default config). To use another
default font, set one of the `CONFIG_LV_FONT_DEFAULT_*` options in your
keyboard's `.conf` and enable its font (for example
`CONFIG_LV_FONT_UNSCII_16=y` and `CONFIG_LV_FONT_DEFAULT_UNSCII_16=y`). The
text of a text box must be in its own font.

The font folder `default` is the LVGL default font, unscii 8. A text box
with `font = "default"` uses the font that the firmware has already, so it
adds no font data. Its sheet is only for the previews and the editor. The
firmware build stops if a text box uses `default` and the default font is
not unscii 8 (`CONFIG_LV_FONT_DEFAULT_UNSCII_8`), because the text would then
not look as the previews show.

## Credits

- [nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
  Schmidt-Voigt, MIT license. This module keeps its layout and most of its
  widgets.
- The `gem` theme: the crystal art (`art/crystal.gif`) by Trixelized, who
  lent it to nice-view-gem, and the WPM gauge, both from nice-view-gem.
- Pixel Operator font by Jayvee Enaguas,
  [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The glyphs
  in `fonts/pixel_operator_mono/sheet.png` come from the 16 px LVGL font in
  nice-view-gem.
- [Alkhemikal](https://www.dafont.com/alkhemikal.font) font by jeti,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The glyphs in
  `fonts/alkhemikal/sheet.png` come from it.
- [unscii](http://viznut.fi/unscii/) 8 font by Viznut, public domain. The
  glyphs in `fonts/default/sheet.png` come from the copy in LVGL.
