"""Take the pictures of the examples: VS Code with the script, and the viewer it opened.

    python tools/screens/capture.py             # all examples
    python tools/screens/capture.py 16 18       # some of them
    python tools/screens/capture.py --keep 16   # leave the display running, see README.md

Everything is real: VS Code runs the script in its terminal, and the script opens COMPAS Desktop. Both run on a
display of their own, with their own settings and extensions. See README.md for what has to be installed.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import websocket
from PIL import Image
from PIL import ImageGrab
from Xlib import XK
from Xlib import X
from Xlib import display
from Xlib.error import CatchError
from Xlib.error import ConnectionClosedError
from Xlib.error import XError
from Xlib.ext import xtest

ROOT = Path(__file__).parents[2]
WORK = Path(
    "/tmp/compas_nest_examples"
)  # seen in the pictures, so it holds nothing but the examples
STATE = Path(
    os.environ.get("SCREENS_STATE", ROOT / "temp" / "screens")
)  # settings, extensions, logs
IMAGES = ROOT / "docs" / "images"
SCALE = 2  # pixels per point
PORT = 9333
WAIT = {
    "03": 40,
    "04": 900,
}  # seconds until the picture, where the viewer shows a running solve; 04 needs its end
LINE = 21  # height of a line of code
BARS = 258  # height of VS Code without the lines of code, when the terminal has five lines


def places(layout: str, lines: int) -> tuple:
    """Size of the display in points, and the places of VS Code and the viewer: x, y, width, height."""
    code = BARS + LINE * lines  # VS Code is at least as high as the script, no line is hidden

    if layout == "wide":
        height = max(960, code)
        return (1840, height), (0, 0, 800, height), (800, 0, 1040, height)

    # upright, for phones
    return (760, code + 600), (0, 0, 760, code), (0, code, 760, 600)


SETTINGS = {
    "breadcrumbs.enabled": False,
    "chat.agent.enabled": False,
    "chat.commandCenter.enabled": False,
    "chat.disableAIFeatures": True,
    "editor.fontFamily": "'DejaVu Sans Mono'",
    "editor.fontSize": 15,
    "editor.lineHeight": LINE,
    "editor.lightbulb.enabled": "off",
    "editor.minimap.enabled": False,
    "editor.occurrencesHighlight": "off",
    "editor.renderFinalNewline": "off",
    "editor.renderLineHighlight": "none",
    "editor.rulers": [],
    "editor.scrollBeyondLastLine": True,
    "editor.stickyScroll.enabled": False,
    "extensions.autoCheckUpdates": False,
    "extensions.autoUpdate": False,
    "extensions.ignoreRecommendations": True,
    "git.enabled": False,
    "python.analysis.typeCheckingMode": "off",
    "python.defaultInterpreterPath": str(WORK / ".venv/bin/python"),
    "python.experiments.enabled": False,
    "python.showStartPage": False,
    "python.terminal.activateEnvironment": False,
    "security.workspace.trust.enabled": False,
    "telemetry.telemetryLevel": "off",
    "terminal.integrated.defaultProfile.linux": "sh",
    "terminal.integrated.fontFamily": "'DejaVu Sans Mono'",
    "terminal.integrated.fontSize": 14,
    "terminal.integrated.profiles.linux": {
        "sh": {"path": "/bin/bash", "args": ["--noprofile", "--norc"]}
    },
    "terminal.integrated.shellIntegration.enabled": False,
    "terminal.integrated.stickyScroll.enabled": False,
    "terminal.integrated.initialHint": False,
    "update.mode": "none",
    "update.showReleaseNotes": False,
    "window.commandCenter": False,
    "window.menuBarVisibility": "hidden",
    "window.restoreWindows": "none",
    "window.title": "${activeEditorShort}",
    "workbench.activityBar.location": "hidden",
    "workbench.colorTheme": "Default Light Modern",
    "workbench.layoutControl.enabled": False,
    "workbench.secondarySideBar.defaultVisibility": "hidden",
    "workbench.startupEditor": "none",
    "workbench.tips.enabled": False,
}


# middle and height of the bar above the terminal, and the lower end of the terminal
PANEL = """(() => { const panel = document.querySelector('.part.panel').getBoundingClientRect();
    const bars = [...document.querySelectorAll('.monaco-sash.horizontal')].map(bar => bar.getBoundingClientRect());
    const bar = bars.sort((a, b) => Math.abs(a.y - panel.y) - Math.abs(b.y - panel.y))[0];
    return [bar.x + bar.width / 2, bar.y + bar.height / 2, panel.bottom] })()"""


class Screen:
    """A private display. New windows get their place at once, the viewer beside VS Code."""

    def __init__(self, layout: str, lines: int) -> None:
        (width, height), self.editor, self.viewer = places(layout, lines)
        read, write = os.pipe()
        size = "{}x{}x24".format(width * SCALE, height * SCALE)
        command = [
            os.environ.get("XVFB", "Xvfb"),
            "-displayfd",
            str(write),
            "-screen",
            "0",
            size,
            "-ac",
            "-nolisten",
            "tcp",
        ]
        self.server = subprocess.Popen(command, pass_fds=[write], stderr=subprocess.DEVNULL)
        os.close(write)
        self.name = ":" + os.read(read, 16).decode().strip()
        self.display = display.Display(self.name)
        self.root = self.display.screen().root
        self.root.change_attributes(
            event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask
        )
        self.display.sync()
        self.mouse = display.Display(self.name)  # the other connection waits for events
        self.shown = threading.Event()
        threading.Thread(target=self._place, daemon=True).start()

    def _place(self) -> None:
        while True:
            try:
                event = self.display.next_event()
            except ConnectionClosedError:
                return

            if event.type in (X.MapRequest, X.ConfigureRequest):
                try:
                    self._place_one(event)
                except XError:  # the window is gone already
                    pass

    def _place_one(self, event) -> None:
        window, ignore = event.window, CatchError()
        name = " ".join(window.get_wm_class() or ()).lower()
        main = window.get_wm_transient_for() is None

        if main:
            x, y, w, h = (SCALE * v for v in (self.editor if "code" in name else self.viewer))
            window.configure(x=x, y=y, width=w, height=h, border_width=0, onerror=ignore)
        elif event.type == X.ConfigureRequest:
            window.configure(
                x=event.x, y=event.y, width=event.width, height=event.height, onerror=ignore
            )

        if event.type == X.MapRequest:
            window.map(onerror=ignore)
            window.set_input_focus(X.RevertToParent, X.CurrentTime, onerror=ignore)

            if main and "code" not in name:
                self.shown.set()

        self.display.sync()

    def click(self, x: float, y: float) -> None:
        """Click at a place in the viewer, in points."""
        x, y = (int(SCALE * v) for v in (x + self.viewer[0], y + self.viewer[1]))

        for kind, detail in ((X.MotionNotify, 0), (X.ButtonPress, 1), (X.ButtonRelease, 1)):
            xtest.fake_input(self.mouse, kind, detail, x=x, y=y)
            self.mouse.sync()
            time.sleep(0.2)

    def press(self, key: int) -> None:
        for kind in (X.KeyPress, X.KeyRelease):
            xtest.fake_input(self.mouse, kind, self.mouse.keysym_to_keycode(key))
            self.mouse.sync()

        time.sleep(0.3)

    def close_sidebar(self) -> None:
        """View > Toggle Right Sidebar, the last entry but one, gives the layout the whole window."""
        self.click(266, 10)
        time.sleep(1)
        self.press(XK.XK_Up)
        self.press(XK.XK_Up)
        self.press(XK.XK_Return)

    def picture(self) -> Image.Image:
        return ImageGrab.grab(xdisplay=self.name).convert("RGB")

    def close(self) -> None:
        self.server.terminate()
        self.server.wait()


class Code:
    """VS Code, driven through its own debugging port."""

    def __init__(self, screen: Screen, script: str) -> None:
        user = STATE / "data" / "User"
        user.mkdir(parents=True, exist_ok=True)
        (user / "settings.json").write_text(json.dumps(SETTINGS, indent=4))
        shutil.rmtree(STATE / "data" / "User" / "workspaceStorage", ignore_errors=True)
        keep = ("PATH", "PYTHONPATH", "LANG", "XDG_RUNTIME_DIR", "OMP_NUM_THREADS", "NFP_THREADS")
        env = {name: os.environ[name] for name in keep if name in os.environ}
        env["PATH"] = "{}:{}".format(WORK / ".venv/bin", env["PATH"])
        env |= {
            "DISPLAY": screen.name,
            "HOME": str(STATE / "home"),
            "PS1": "$ ",
            "QT_SCALE_FACTOR": str(SCALE),
            "QT_QPA_PLATFORM": "xcb",
        }
        env |= {
            "PYTHONWARNINGS": "ignore",
            "BASH_SILENCE_DEPRECATION_WARNING": "1",
            "VSCODE_CLI": "1",
        }
        (STATE / "home").mkdir(exist_ok=True)
        command = [
            shutil.which("code") or "code",
            "--wait",
            "--new-window",
            *self.folders(),
            "--disable-gpu",
            "--ozone-platform=x11",
        ]
        command += [
            "--force-device-scale-factor={}".format(SCALE),
            "--remote-debugging-port={}".format(PORT),
            "--password-store=basic",
        ]
        command += [str(WORK / "examples"), str(WORK / "examples" / script)]
        log = open(STATE / "code.log", "w")
        self.process = subprocess.Popen(
            command, env=env, stdout=log, stderr=log, start_new_session=True
        )
        self.count = 0
        self.socket = websocket.create_connection(
            self._address(), suppress_origin=True, timeout=120
        )

    @staticmethod
    def folders() -> list[str]:
        return [
            "--user-data-dir",
            str(STATE / "data"),
            "--extensions-dir",
            str(STATE / "extensions"),
        ]

    @classmethod
    def install(cls) -> None:
        if not list((STATE / "extensions").glob("ms-python.python-*")):
            subprocess.run(
                ["code", *cls.folders(), "--install-extension", "ms-python.python"], check=True
            )

    def _address(self) -> str:
        for _ in range(240):
            time.sleep(0.5)

            try:
                with urllib.request.urlopen("http://127.0.0.1:{}/json".format(PORT)) as answer:
                    for page in json.load(answer):
                        if page["type"] == "page" and "workbench.html" in page["url"]:
                            return page["webSocketDebuggerUrl"]
            except OSError:
                pass

        raise RuntimeError("VS Code did not start, see {}".format(STATE / "code.log"))

    def send(self, method: str, **params) -> dict:
        self.count += 1
        self.socket.send(json.dumps({"id": self.count, "method": method, "params": params}))

        while True:
            answer = json.loads(self.socket.recv())

            if answer.get("id") == self.count:
                return answer.get("result", {})

    def ask(self, expression: str):
        return self.send("Runtime.evaluate", expression=expression, returnByValue=True)[
            "result"
        ].get("value")

    def wait(self, expression: str, seconds: float = 90) -> None:
        end = time.monotonic() + seconds

        while not self.ask(expression):
            if time.monotonic() > end:
                raise RuntimeError("VS Code: waited in vain for " + expression)

            time.sleep(0.3)

    def key(self, key: str, code: str, number: int, modifiers: int = 0) -> None:
        for kind in ("rawKeyDown", "keyUp"):
            self.send(
                "Input.dispatchKeyEvent",
                type=kind,
                key=key,
                code=code,
                windowsVirtualKeyCode=number,
                modifiers=modifiers,
            )

    def command(self, name: str) -> None:
        """Run a command of the command palette."""
        self.key("F1", "F1", 112)
        self.wait("!!document.querySelector('.quick-input-widget input')")
        time.sleep(0.4)
        self.send("Input.insertText", text=name)
        time.sleep(1.0)
        self.enter()
        time.sleep(0.6)

    def enter(self) -> None:
        self.send(
            "Input.dispatchKeyEvent",
            type="keyDown",
            key="Enter",
            code="Enter",
            windowsVirtualKeyCode=13,
            text="\r",
        )
        self.send(
            "Input.dispatchKeyEvent",
            type="keyUp",
            key="Enter",
            code="Enter",
            windowsVirtualKeyCode=13,
        )

    def terminal_height(self, height: int) -> None:
        """Drag the upper edge of the terminal."""
        x, y, bottom = self.ask(PANEL)
        self.send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        self.send(
            "Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", clickCount=1
        )

        for to in (y + 5, bottom - height):
            self.send(
                "Input.dispatchMouseEvent", type="mouseMoved", x=x, y=to, button="left", buttons=1
            )

        self.send(
            "Input.dispatchMouseEvent",
            type="mouseReleased",
            x=x,
            y=bottom - height,
            button="left",
            clickCount=1,
        )
        self.send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=bottom - 5)

    def close(self) -> None:
        self.socket.close()
        os.killpg(self.process.pid, signal.SIGTERM)
        self.process.wait()


def prepare() -> None:
    """Copy the examples to a neutral folder."""
    shutil.rmtree(WORK, ignore_errors=True)

    for folder in ("examples", "data"):
        shutil.copytree(
            ROOT / folder,
            WORK / folder,
            ignore=shutil.ignore_patterns("__pycache__", "output", ".*"),
        )

    (WORK / ".venv").symlink_to(sys.prefix)


def overview(drawing: Image.Image) -> Image.Image:
    """The drawing in the one size of the overview page: its middle, or all of it with a white margin if it is high."""
    width, height = drawing.size
    rest = (height - 904 * SCALE) // 2

    if rest > 120 * SCALE:  # less would cut through the axes
        ends = [
            (0, 0, width, rest),
            (120 * SCALE, height - rest, width, height),
        ]  # the axes do not count

        if all(
            min(low for low, _ in drawing.convert("RGB").crop(end).getextrema()) > 250
            for end in ends
        ):
            drawing = drawing.crop((0, rest, width, height - rest))

    drawing.thumbnail((640, 556), Image.Resampling.LANCZOS)
    small = Image.new("RGB", (640, 556), "white")
    small.paste(drawing, ((640 - drawing.width) // 2, (556 - drawing.height) // 2))

    return small


def save(screen: Screen, target: Path, layout: str) -> None:
    picture = screen.picture()
    picture.quantize(256, dither=Image.Dither.NONE).save(target, optimize=True)

    if layout == "wide":  # the drawing alone, for the overview page
        x, y, w, h = screen.viewer
        small = overview(
            picture.crop((SCALE * x, SCALE * (y + 56), SCALE * (x + w), SCALE * (y + h)))
        )
        small.quantize(64, dither=Image.Dither.NONE).save(
            target.with_name(target.stem + "_small.png"), optimize=True
        )


def capture(script: Path, layout: str, keep: bool) -> None:
    prepare()
    text = script.read_text().splitlines()
    screen = Screen(layout, len(text))
    code = None

    try:
        code = Code(screen, script.name)
        code.wait("document.querySelector('.statusbar').textContent.includes('.venv')")
        time.sleep(3)
        code.command("View: Close Primary Side Bar")
        code.command("Terminal: Create New Terminal")
        code.wait("!!document.querySelector('.terminal-wrapper.active .xterm')")
        code.terminal_height(150)
        time.sleep(2)
        code.send("Input.insertText", text="python " + script.name)
        code.enter()

        if not screen.shown.wait(180):
            raise RuntimeError("the script opened no viewer")

        time.sleep(2)
        screen.close_sidebar()
        time.sleep(WAIT.get(script.name[:2], 3))
        code.command("Notifications: Clear All Notifications")
        time.sleep(1)
        target = IMAGES / "{}{}.png".format(script.stem, "" if layout == "wide" else "_tall")
        save(screen, target, layout)
        print("wrote", target.relative_to(ROOT), flush=True)

        if keep:
            print("still open on display {}, Ctrl-C ends it".format(screen.name), flush=True)

        while keep:
            time.sleep(1)
    except Exception:
        screen.picture().save(STATE / "failed.png")
        raise
    finally:
        if code:
            code.close()

        screen.close()


if __name__ == "__main__":
    kinds = ["wide", "tall"]
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("numbers", nargs="*", help="numbers of the examples, all by default")
    parser.add_argument("--layout", choices=kinds, help="only this layout")
    parser.add_argument(
        "--keep", action="store_true", help="leave the display running after the picture"
    )
    options = parser.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    Code.install()

    for path in sorted((ROOT / "examples").glob("*.py")):
        if not options.numbers or path.name[:2] in options.numbers:
            for kind in [options.layout] if options.layout else kinds:
                capture(path, kind, options.keep)
