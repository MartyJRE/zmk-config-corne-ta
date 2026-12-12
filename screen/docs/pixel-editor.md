# Pixel editor

![The Layout view with the central layout and the output box selected](editor-layout.png)

`tools/pixel_editor.html` is the editor for the screen. It has two views:

- **Layout** (the start view) places the boxes of a theme
  (`themes/<theme>.toml`): what shows where on the display. Add, delete,
  move and resize the boxes, and open the icons or the art of a box.
- **Pixels** draws a 1-bit image with animation frames: the art, the icons
  of the widgets and the font sheets.

It is one HTML file and it has no dependencies.

## Start the editor

Use one of these:

- **Online:** open <https://matthewwalk.github.io/nice-view-themes/>.
- **Download:** get `pixel-editor.html` from the
  [latest release](https://github.com/matthewwalk/nice-view-themes/releases/latest)
  and open it in a browser. It works offline.
- **In a clone of this repo:** run `make editor`. It serves the repo on this
  computer only and opens `tools/pixel_editor.html` in your browser. Stop it
  with Ctrl+C.

  ```sh
  make editor                    # serves on http://127.0.0.1:8000
  make editor EDITOR_PORT=8080   # use a different port
  ```

All three are the same editor. With `make editor`, Layout opens the layout
of the default theme at once. Otherwise, click **Open repo** and select the
`nice-view-themes` folder, or click **Edit an image** to draw without a repo.

In Chrome and Edge, Save writes back to the file that you opened. Other
browsers download the file.

## The window

- **Menu bar** (top left): **File**, **Edit** and **View**. Each item shows
  its key. A menu shows only the items of the current view.
- **Layout | Pixels** selects the view. L also changes the view.
- **Tool groups**: the buttons that you use most, in labeled groups. Layout
  has **Theme**, **Half** and **Box**. Pixels has **Draw**, **Frame** and **Zoom**.
- **Status** (top right): the pixel under the pointer, the selected box or
  frame, and the file.
- **Side panel** (right): the details of the view, and **Keys**, a short
  list of the keys. Click **Keys** to close or open the list.

## Layout

1. Run `make editor`. Layout opens the layout of the default theme. To
   save in place in Chrome or Edge, use **File > Open repo** (Cmd+O) and
   select the `nice-view-themes` folder. In other browsers, Open repo reads
   the folder, and Save downloads the theme file (`<theme>.toml`).
2. Select the theme in **Theme**, then click **Central** (C) or
   **Peripheral** (P). If the layout has changes that you did not save, the
   editor asks before it opens another theme.
3. Click a box, or its row in **Boxes**. **Selected box** shows its kind,
   its name, and `x y w h`.
4. Change the boxes:
   - **Move:** drag the box, or use the arrow keys.
   - **Resize:** drag an edge or a corner, or use Alt with the arrow keys,
     or type `w` and `h`. An art box keeps the size of its art.
   - **Add:** click **Add** (A). Select the kind and the widget (for the
     `art` widget, also its **File**), or the text and its font. The new box
     goes to the first free place. A widget gets its smallest size, an art
     box the size of its file, and a text the size of the text.
   - **Delete:** click **Delete** (Delete).
   - **Change what it shows:** select another widget or art **file** in the
     panel, or type another text. A text box also has a **font** (a folder of
     `fonts/`) and `align`. The font `default` is the LVGL default
     font of the firmware (see [The default font](#the-default-font)).
5. Click **File > Save layout** (Cmd+S).
6. Run `make assets`. Then look at `central.png` and `peripheral.png` in
   `docs/themes/<theme>/`, and build the firmware.

| Control | Key | What it does |
| --- | --- | --- |
| Drag | | Moves a box, in whole pixels. |
| Drag an edge or a corner | | Resizes the selected box. |
| Arrow keys | | Move the selected box 1 px. With Shift, 8 px. |
| Alt+Arrow keys | | Resize the selected box 1 px. With Shift, 8 px. |
| Add / Delete | A / Delete | Add a box, delete the selected box. |
| Edit art | Enter or double-click | Opens the first asset of the box in Pixels. |
| Tab / Shift+Tab | | Selects the next or previous box. Esc selects none. |
| Grid | G | Shows the pixel grid and the center lines, to align the boxes. Off when the editor opens. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | |

A box shows its part of `central.png` or `peripheral.png` of the theme
(in `docs/themes/<theme>/`), so it looks as on the display. These previews come from the layout at the last
`make assets`. A text box and an art box always show their font and art,
so a changed text shows at once. A widget box at the size of a box in the
last `make assets` shows that preview, also after you delete it and add it
again. A widget box at the size that **Add** gives it shows its part of
`widgets.png`, so a widget that the layout does not use yet also
shows when you add it. A widget box at a new size has a hatch until you
save and run `make assets`, because only the C of the widget can draw it
at that size.

A red box is off the screen, overlaps another box, is too small for the
icons of its widget, is not the size of its art, or has a text that is wider
than the box or that has a character with no glyph. The status bar, the
panel and the boxes list give the reason. Save is not possible while a box
is red, because `make assets` would stop.

Save writes a new line for each new or changed box and removes the line of
each deleted box. All other lines, and your comments, stay as they are. Keep
each box on one line: the editor reads the file one line at a time.

### Assets

**Assets of the box** in the side panel lists the asset files of the
selected box:

- an art box: its file, for example `art/eye.gif`
- a widget: the icons of its widget folder, for example the four output
  badges. The widgets of one folder (`wpm` and `wpm_chart`) share the list.
- a text box: the sheet of its font, for example
  `fonts/alkhemikal/sheet.png`

With no box selected, **Assets** lists all art files, then the icons of
all widgets. All themes share them. Each row shows the widget folder and
the file, the size of the file, an **Edit** button and the path:

- **Edit** opens the file in Pixels. A double-click on a box, or Enter,
  opens its first file. The side panel of Pixels shows the file, and
  **Back to layout** goes back. With **Open repo** in Chrome or Edge, Save
  writes back to the file.
- **Choose...** (an art box only) shows another PNG or GIF in the box, from
  any folder. A file in `art/` is used where it is. Files
  from other folders go through the [Shrink and crop](#shrink-and-crop)
  dialog, and the result shows **new**: Save layout writes it into
  `art/` (with no repo folder, it downloads the file). The
  box takes the size of the new file.
- **New art** (Edit menu, or the button at the end of the list) adds an art
  file. Its **Name** is part of a C name: a-z, 0-9 and `_`, from a letter.
  Two art files cannot have one name.
  - **From a file:** click **Choose...** and select a PNG or GIF from any
    folder, for example an animated GIF in your Downloads folder, or
    several PNGs that are the frames of one animation (`f1.png`,
    `f2.png`, ...). The name comes from the file name, without the frame
    number. Then the [Shrink and crop](#shrink-and-crop) dialog opens.
  - **Blank:** a blank image of the size that you give opens in Pixels.

  **Edit** opens a new file before you save the layout. Then add an art
  box for it with **Add**.

To change the icons of a widget, edit them in Pixels. A theme that needs
other icons uses another widget: a new widget folder with its C file and
its icons (see the README).

### Shrink and crop

The Shrink and crop dialog makes 1-bit frames for the display. It opens
when you import files from outside the repo, when you open an image that is
not ready for the display (**File > Open image**), and from **Edit > Shrink
and crop** in Pixels. The preview shows the result as the display shows it:

- **Shrink:** the px of the file for one px of the result. Drag the slider
  or type a value from 1 to 16. The shrink starts at the pixel size of the
  art, so that each art pixel becomes one display pixel: 2 for art drawn
  with 2 x 2 blocks, 2.25 for art with dots on a 2.25 px grid, and 1 for
  art that is ready. A larger shrink makes the result smaller.
- **Target:** the size that the result must fit, 68 x 160 px (the whole
  display) at first. Give the size of the box for the art, for example
  68 x 126 for the peripheral art. The editor keeps the last target in this
  browser.
- **Fit:** sets the smallest shrink at which the result fits the target.
- **Ink:** the % of a cell that must be lit for a lit pixel. A lower value
  keeps thin lines and single dots. A higher value keeps only solid shapes.
- **Border:** removes the rows and columns that no frame lights. It is on
  when the art is larger than the display. Art that fits keeps its border,
  because the border places the art in its box.
- **Crop:** drag to keep only part of the image. A drag can start outside
  the image, on the black around it: a drag from the left of the image to
  its right keeps the full width and crops only the top and the bottom.
  With Shift, the crop has the shape of the target, so **Fit** makes it
  fill the target: Shift+drag across the width that you want, then click
  Fit. Drag in the crop to move it: it stays in the image and keeps its
  size. The crop stays on the same part when you change the shrink.
  **Whole image** removes it.
- **Zoom:** - and + (or Cmd+wheel and pinch at the pointer, or the - and
  + keys) make the preview smaller or larger, and the stage scrolls.
  **Show all** (or 0) shows the whole image again. The zoom stays when
  you change the shrink, so each pixel keeps its size on the screen.
- **Frame:** shows another frame, so that you can crop for all frames.
- **Frame ms:** the duration of each frame, when you import several PNGs.
  A GIF keeps its own durations.

A pixel of any color is lit when the brightest of its red, green and blue
is 128 or more, so red art shows. Several files become one GIF, in the
order of their names (`f2` before `f10`). They must have the same size.
If the result is larger than the target, the dialog shows its size in red.
An art box for art that is larger than the display is red.

An image that you open with **File > Open image** and change in the dialog
has no file: **Save image** asks where to save it, so the original file
stays as it is.

An art box is the size of its art. A new **w** or **h** in the panel
opens the art in Pixels at the new canvas size. Save it there, and the box
takes the size.

**Save layout** writes the theme file and each new art file. The theme
file gets new lines only for the changed boxes, and your comments stay. The
new files go into `art/`, which all themes share.

To add a theme, copy a file of `themes/` to a new file and run
`make assets`. Then the new theme is in **Theme**.

A font sheet opens with its glyph grid: the lines of the cells, the
baseline of each cell in red, and the character of each cell at its top
left. The status bar shows the character under the pointer. Draw each glyph
from the left edge of its cell. G hides the grid.

After you save the art of an art box, Layout shows the new art at once. If
the art has a new size, its boxes take that size, and you must save the
layout. After you save a font sheet, the text boxes show the new glyphs at
once. The previews of the widgets change after `make assets`.

### The default font

The font `default` is the LVGL default font of the firmware, unscii 8. A
text box with this font uses `LV_FONT_DEFAULT`, so it adds no font data to
the firmware. The sheet in `fonts/default/` is only for the previews
and the editor: do not change it. The firmware build stops if the default
font of the firmware is not unscii 8: then add
`CONFIG_LV_FONT_DEFAULT_UNSCII_8=y` to the `.conf` of your keyboard.

`make assets` writes the widgets with their icons, the art files and the
fonts to the `editor.json` of each theme. Run it after you add a widget, an
icon, an art file or a font, so that the editor knows about it.

## Pixels

![Pixels with the frames of an art file](editor.png)

- **Canvas** (center): the selected frame. White is a lit pixel and black is
  the background, as on the display.
- **Preview** (right): the selected frame at 1x and 2x. The 1x preview is the
  real size on the display. Below it are Play and the duration of the
  selected frame.
- **Frame strip** (bottom): one thumbnail for each frame, with its number and
  its duration, for example `2: 40 ms`. Click a thumbnail to select the frame.

### Change the art of a theme

1. Run `make editor`. In Chrome or Edge, use **File > Open repo** (Cmd+O)
   and select the `nice-view-themes` folder, so that Save writes back.
2. Select the theme, click **Central** (C) or **Peripheral** (P), and
   double-click the art box. Pixels opens its file in `art/` at its size.
3. Select a frame and draw on it. See [Draw](#draw).
4. Set the duration of each frame in the **ms** field.
   See [Frames and timing](#frames-and-timing).
5. Click **Play** (Space) to see the animation in the preview.
6. Click **File > Save image** (Cmd+S). Other browsers download the file.
   Then you must move it to `art/`
   yourself.
7. Run `make assets`. Then look at the previews in `docs/themes/<theme>/`
   and build the firmware.

To use a new file name, use **File > Save image as** (Shift+Cmd+S) into
`art/`. Then select the art box in Layout, click
**Choose...**, select the file, and save the layout.

### Draw

| Control | Key | What it does |
| --- | --- | --- |
| Pen | B | Left drag sets pixels. |
| Eraser | E | Left drag clears pixels. |
| Right drag | | Uses the other tool, so you can draw and erase without a change of tool. |
| Select | S | Drag to select an area. Drag inside the area to move it. |
| Copy / Cut | Cmd+C / Cmd+X | Copies the selection, or all of the frame with no selection. Cut also clears it. In the **Edit** menu. |
| Paste | Cmd+V | Pastes the copy as a selection. An image that you copy in another app also pastes. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | In the **Edit** menu. |

With a selection:

- The arrow keys move it 1 px. Shift with an arrow key moves it 8 px.
- Cmd+A selects all of the frame. Esc ends the selection.
- Delete clears the pixels in the selection.

To center the art, press Cmd+A and move the art with the arrow keys.

A paste goes to the place of the copy. Move it with the arrow keys or a
drag, then press Esc. If the pasted image is larger than the canvas, the
editor asks to make the canvas larger. Copy also puts a PNG on the
clipboard of the system, so you can paste the pixels into another app.

### Frames and timing

| Control | Key | What it does |
| --- | --- | --- |
| + Copy | N | Adds a copy of the selected frame after it. The copy gets the same duration. |
| + Blank | | Adds an empty frame after the selected frame. |
| < / > | Shift+Left / Shift+Right | Moves the selected frame in the strip. |
| Delete | | Deletes the selected frame. The last frame stays. |
| Left / Right | | Selects the previous or next frame. |
| Onion skin | O | Shows the previous frame in blue under the selected frame. In the **View** menu. |
| ms | | The duration of the selected frame, from 10 to 65530 ms. |

Each frame stays on the display for its duration. A long duration makes a
pause, for example an eye that stays open between two blinks, and short
durations make a fast movement. To add a step to the
animation, select a frame, press N, and change the copy.

The onion skin of frame 1 is the last frame, so you can see where the loop
starts again.

### View

| Control | Key |
| --- | --- |
| Grid on or off | G |
| Zoom in / out | + / - |
| Fit the canvas to the window | 0 or **Fit** |
| Zoom at the cursor | Cmd+wheel or pinch |
| Pan | Scroll |

### Size and file format

**File > New image** asks for the width and height of a blank canvas.
**Edit > Canvas size** changes the size and keeps the pixels (from the top
left). **Edit > Shrink and crop** opens the
[Shrink and crop](#shrink-and-crop) dialog for all frames.
**Edit > Crop to selection** crops all frames to the selection. Undo gives
the old size back.

| Image | Size |
| --- | --- |
| Art | any size: its box in the layout takes the size of the art |
| Widget icons | the sizes that the widget needs. "Change the art, icons and font" in the README gives the rules of each widget, and `make assets` stops with the size that a box needs |

The file name sets the format:

- **GIF**: Open reads all frames and their durations. Save writes a 1-bit
  animated GIF that loops. GIF durations are in steps of 10 ms. Use a GIF for
  animated art.
- **PNG**: one frame at the size of the image. Use a PNG for still art and
  for the icons.

An image with more than one frame saves only as a GIF. Save as offers a
`.gif` name, and a download gets a `.gif` name. Save of an art PNG with
more frames asks to save a GIF with a name of its own (`<name>_2.gif`, so
that the C names stay different) and to show it in the boxes of the PNG.
Then save the layout. An icon is one PNG frame.
