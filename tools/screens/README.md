# Pictures of the examples

VS Code with the script, and the COMPAS Desktop window that the script opened. Linux only.

```bash
python tools/screens/capture.py                    # all examples
python tools/screens/capture.py 16 18              # some of them
python tools/screens/capture.py --layout wide 16   # not the upright picture for phones
```

- Needs `code` (VS Code) and `Xvfb`, and in the environment `compas_nest`, `compas_desktop`, `pillow`, `python-xlib` and
  `websocket-client`. If Xvfb is not on the path: `XVFB=/path/to/Xvfb`.
- Everything runs on a display of its own, with settings and extensions in `temp/screens` (or `SCREENS_STATE`). Your VS Code
  is not touched. The first run downloads the Python extension.
- The scripts run in `/tmp/compas_nest_examples`, so that no private path is in a picture.
- Editor settings, window sizes and waiting times are at the top of `capture.py`. If a picture fails, `failed.png` in the
  settings folder shows what was on the display.

## For a film

`--keep` leaves VS Code and the viewer open after the picture and prints the display, for example `:99`:

```bash
python tools/screens/capture.py --layout wide --keep 16
ffmpeg -f x11grab -framerate 60 -video_size 3680x1920 -i :99 take.mkv
```

To record the typing and the start as well, use the classes from a script of your own: `Screen("wide", 24)` opens the
display, `Code(screen, "16_first_nest.py")` opens VS Code, `code.send("Input.insertText", text=...)` types, `code.enter()`
starts, `screen.close_sidebar()` gives the viewer the whole window. `capture()` shows the order.
