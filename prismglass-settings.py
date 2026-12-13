#!/usr/bin/env python3
"""PrismGlass Settings: glass, windows, depth, color & mode, panel.

Writes values to ~/.config/prismglassrc and applies them with
prismglass-apply.sh:
  quick — KWin effects (frost, grain, refraction, corners, shadow,
          window button layout, depth) — change right away;
  panel — the panel, right away;
  deco  — window decoration, within a second;
  full  — theme rebuild (transparency, title alignment, accent color,
          light/dark) — with “Apply”, the panel restarts for a second.
"""
import configparser
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox,
                             QDialogButtonBox, QFormLayout, QGroupBox,
                             QHBoxLayout, QLabel, QPushButton, QRadioButton,
                             QSlider, QTabWidget, QVBoxLayout, QWidget)

HERE = Path(__file__).resolve().parent
APPLY = HERE / "prismglass-apply.sh"
RC = Path.home() / ".config/prismglassrc"

sys.path.insert(0, str(HERE))
from prismglass_i18n import _  # noqa: E402
import prismglass_restart as restart  # noqa: E402

# keys whose change only shows in Qt apps after they restart (Kvantum)
KVANTUM_KEYS = {("Glass", "TransparencyWindows"), ("Glass", "TransparencyMenus"),
                ("Color", "Accent"), ("Color", "Mode")}


def rc_general(key, value=None):
    """Read ([General] key) or, with value, write it ("" deletes it)."""
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read(RC)
    if value is None:
        return cp.get("General", key, fallback="")
    if not cp.has_section("General"):
        cp.add_section("General")
    if value == "":
        cp.remove_option("General", key)
    else:
        cp.set("General", key, str(value))
    with open(RC, "w") as f:
        cp.write(f, space_around_delimiters=False)
    return value

# (group, key): (default, how to apply)
#   quick — KWin effects right away; panel — the panel right away;
#   deco — window decoration; full — rebuild with “Apply”
KEYS = {
    ("Glass", "TransparencyWindows"): (50, "full"),
    ("Glass", "TransparencyPanel"): (50, "full"),
    ("Glass", "TransparencyMenus"): (50, "full"),
    ("Glass", "Frost"): (13, "quick"),
    ("Glass", "Noise"): (9, "quick"),
    ("Glass", "Refraction"): (5, "quick"),
    ("Glass", "AppGlass"): (True, "quick"),
    ("Windows", "Decoration"): ("prismglass", "quick"),
    ("Windows", "ButtonsSide"): ("left", "quick"),
    ("Windows", "ShowMinimize"): (True, "quick"),
    ("Windows", "ShowMaximize"): (True, "quick"),
    ("Windows", "ButtonStyle"): ("traffic", "deco"),
    ("Windows", "ButtonSize"): ("medium", "deco"),
    ("Windows", "Corners"): (12, "quick"),
    ("Windows", "Shadow"): (100, "deco"),
    ("Windows", "Depth"): (60, "deco"),
    ("Windows", "ActiveLift"): (15, "deco"),
    ("Windows", "InactiveShadowSize"): (61, "deco"),
    ("Windows", "InactiveShadowStrength"): (124, "deco"),
    ("Windows", "DimInactive"): (0, "quick"),
    ("Windows", "InactiveShrink"): (2, "quick"),
    ("Windows", "DepthAnimation"): (250, "deco"),
    ("Windows", "DepthCurve"): ("linear", "quick"),
    ("Windows", "LayerStep"): (1, "quick"),
    ("Windows", "MaxLayers"): (5, "quick"),
    ("Windows", "MenuDepth"): (60, "full"),
    ("Windows", "Outline"): ("subtle", "quick"),
    ("Windows", "TitleAlign"): ("Center", "deco"),
    ("Color", "Accent"): ("blue", "full"),
    ("Color", "TintFolders"): (True, "full"),
    ("Color", "Mode"): ("keep", "full"),
    ("Panel", "Position"): ("right", "panel"),
    ("Panel", "Thickness"): (54, "panel"),
    ("Panel", "Floating"): (True, "panel"),
    ("Panel", "Length"): ("fit", "panel"),
    ("Panel", "Hiding"): ("dodgewindows", "panel"),
    ("Panel", "Opacity"): ("translucent", "panel"),
    ("Panel", "TrayScale"): (True, "panel"),
    ("Panel", "ClockDate"): (True, "panel"),
    ("Panel", "ClockSeconds"): (False, "panel"),
    ("General", "Language"): ("auto", "quick"),
}
G = lambda k: ("Glass", k)  # noqa: E731

def T3(t):
    return {G("TransparencyWindows"): t, G("TransparencyPanel"): t, G("TransparencyMenus"): t}


PRESETS = {
    "Transparent":      {**T3(75), G("Frost"): 8, G("Noise"): 4, G("Refraction"): 8},
    "Balanced": {**T3(50), G("Frost"): 13, G("Noise"): 9, G("Refraction"): 5},
    "Frosted":         {**T3(40), G("Frost"): 15, G("Noise"): 14, G("Refraction"): 3},
    "Solid":         {**T3(20), G("Frost"): 15, G("Noise"): 10, G("Refraction"): 0},
}

# name, swatch color (as in gen.py ACCENTS)
ACCENTS = [
    ("blue", _("Blue"), "#2f7bf5"), ("purple", _("Purple"), "#8c50e6"),
    ("pink", _("Pink"), "#e43e8c"), ("red", _("Red"), "#de343e"),
    ("orange", _("Orange"), "#ee7814"), ("yellow", _("Yellow"), "#d69e00"),
    ("green", _("Green"), "#24a04a"), ("graphite", _("Graphite"), "#707682"),
]


def own_decoration():
    """Name of the decoration chosen in System Settings, if it is not ours."""
    try:
        th = subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", "org.kde.kdecoration2",
                             "--key", "theme"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""
    if not th or "PrismGlass" in th or th == "Breeze":
        return ""
    return f" ({th.replace('__aurorae__svg__', '')})"


def current_mode():
    """Which mode Plasma uses now — for the initial value."""
    def kread(key):
        try:
            return subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "KDE",
                                   "--key", key], capture_output=True, text=True).stdout.strip()
        except OSError:
            return ""
    if kread("AutomaticLookAndFeel") == "true":
        return "auto"
    lnf = kread("LookAndFeelPackage")
    return "dark" if lnf.endswith(".dark") else "light" if lnf.endswith(".light") else "keep"


def current_panel():
    """Current panel settings from Plasma — so the window shows what is there."""
    # the monitor is not ours to set: KDE (Edit Mode) moves the panel between screens
    js = ("var p=panels()[0];"
          "print([p.location,p.height,p.floating,p.lengthMode,p.hiding,p.opacity].join('|'));")
    try:
        out = subprocess.run(["qdbus6", "org.kde.plasmashell", "/PlasmaShell",
                              "org.kde.PlasmaShell.evaluateScript", js],
                             capture_output=True, text=True, timeout=5).stdout.strip().split("|")
        loc, h, fl, ln, hid, op = out
        return {("Panel", "Position"): loc,
                ("Panel", "Thickness"): int(h), ("Panel", "Floating"): fl == "true",
                ("Panel", "Length"): "fit" if ln == "fit" else "fill",
                ("Panel", "Hiding"): hid, ("Panel", "Opacity"): op}
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}


def load():
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read(RC)
    out = {}
    live = current_panel()
    for (sec, k), (d, _q) in KEYS.items():
        raw = cp.get(sec, k, fallback=None)
        if raw is None and k.startswith("Transparency"):
            raw = cp.get("Glass", "Transparency", fallback=None)
        if (sec, k) in live:  # the panel may have been moved with the mouse — trust Plasma
            out[(sec, k)] = live[(sec, k)]
            continue
        if raw is None:
            out[(sec, k)] = d
        elif (sec, k) == ("Panel", "Hiding") and raw.strip() == "windowsbelow":
            out[(sec, k)] = "windowsgobelow"   # Plasma 5 name, Plasma 6 ignores it
        elif isinstance(d, bool):
            out[(sec, k)] = raw.strip().lower() == "true"
        elif isinstance(d, int):
            try:
                out[(sec, k)] = int(raw)
            except ValueError:
                out[(sec, k)] = d
        else:
            out[(sec, k)] = raw.strip()
    if out[("Color", "Mode")] == "keep":
        out[("Color", "Mode")] = current_mode()
    return out


def save(vals):
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read(RC)
    for (sec, k), v in vals.items():
        if not cp.has_section(sec):
            cp.add_section(sec)
        cp.set(sec, k, str(v).lower() if isinstance(v, bool) else str(v))
    with open(RC, "w") as f:
        cp.write(f, space_around_delimiters=False)


class Slider(QWidget):
    def __init__(self, lo, hi, left, right, fmt="{}"):
        super().__init__()
        self.fmt = fmt
        self.s = QSlider(Qt.Orientation.Horizontal)
        self.s.setRange(lo, hi)
        self.s.setPageStep(max(1, (hi - lo) // 10))
        self.val = QLabel()
        self.val.setMinimumWidth(44)
        self.val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        l1, l2 = QLabel(left), QLabel(right)
        for lab in (l1, l2):
            lab.setEnabled(False)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(l1)
        lay.addWidget(self.s, 1)
        lay.addWidget(l2)
        lay.addWidget(self.val)
        self.s.valueChanged.connect(lambda v: self.val.setText(self.fmt.format(v)))
        self.changed = self.s.valueChanged

    def value(self):
        return self.s.value()

    def setValue(self, v):
        self.s.setValue(v)
        self.val.setText(self.fmt.format(v))


class Swatches(QWidget):
    """A row of round accent color swatches."""

    def __init__(self):
        super().__init__()
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.btn = {}
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        for key, title, col in ACCENTS:
            b = QPushButton()
            b.setCheckable(True)
            b.setFixedSize(30, 30)
            b.setToolTip(title)
            b.setStyleSheet(
                f"QPushButton{{background:{col};border-radius:15px;border:2px solid rgba(255,255,255,.35);}}"
                f"QPushButton:hover{{border:2px solid rgba(255,255,255,.75);}}"
                f"QPushButton:checked{{border:3px solid white;}}")
            self.group.addButton(b)
            self.btn[key] = b
            lay.addWidget(b)
        lay.addStretch(1)
        self.name = QLabel()
        lay.addWidget(self.name)
        self.changed = self.group.buttonToggled
        self.group.buttonToggled.connect(lambda *_: self.name.setText(
            dict((k, t) for k, t, _c in ACCENTS).get(self.value(), "")))

    def value(self):
        for k, b in self.btn.items():
            if b.isChecked():
                return k
        return "blue"

    def setValue(self, v):
        self.btn.get(v, self.btn["blue"]).setChecked(True)


class Choice(QWidget):
    """Radio buttons in a row: [(value, label), ...]."""

    def __init__(self, items):
        super().__init__()
        self.group = QButtonGroup(self)
        self.btn = {}
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        for val, text in items:
            r = QRadioButton(text)
            self.group.addButton(r)
            self.btn[val] = r
            lay.addWidget(r)
        lay.addStretch(1)
        self.changed = self.group.buttonToggled

    def value(self):
        for k, b in self.btn.items():
            if b.isChecked():
                return k
        return next(iter(self.btn))

    def setValue(self, v):
        if v in self.btn:
            self.btn[v].setChecked(True)
        else:
            self.group.setExclusive(False)
            for b in self.btn.values():
                b.setChecked(False)
            self.group.setExclusive(True)


class Combo(QComboBox):
    def __init__(self, items):
        super().__init__()
        self.vals = [v for v, _t in items]
        for _v, t in items:
            self.addItem(t)
        self.changed = self.currentIndexChanged

    def value(self):
        return self.vals[self.currentIndex()]

    def setValue(self, v):
        if v in self.vals:
            self.setCurrentIndex(self.vals.index(v))


class Check(QCheckBox):
    def __init__(self, text):
        super().__init__(text)
        self.changed = self.toggled

    def value(self):
        return self.isChecked()

    def setValue(self, v):
        self.setChecked(bool(v))


def note(text):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setEnabled(False)
    return lab


class Win(QWidget):
    def __init__(self, parent=None, embedded=False):
        super().__init__(parent)
        self.embedded = embedded
        self.setWindowTitle(_("PrismGlass Settings"))
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-theme"))
        self.setMinimumWidth(600)
        self.proc = None
        self.pending_quick = False
        self.w = {}

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.addTab(self.tab_glass(), _("Glass"))
        tabs.addTab(self.tab_windows(), _("Windows"))
        tabs.addTab(self.tab_depth(), _("Depth"))
        tabs.addTab(self.tab_color(), _("Color and Mode"))
        tabs.addTab(self.tab_panel(), _("Panel"))
        root.addWidget(tabs, 1)
        self.tabs = tabs
        self.embedded = embedded
        try:
            tabs.setCurrentIndex(int(rc_general("LastTab") or 0))
        except ValueError:
            pass

        self.status = QLabel(" ")
        self.status.setWordWrap(True)
        root.addWidget(self.status)

        # offer to reopen Qt apps after a change they only see on start
        self.rbar = QWidget()
        rl = QHBoxLayout(self.rbar)
        rl.setContentsMargins(0, 0, 0, 0)
        self.r_text = QLabel()
        self.r_text.setWordWrap(True)
        self.r_go = QPushButton(_("Restart them"))
        self.r_no = QPushButton(_("Not now"))
        rl.addWidget(self.r_text, 1)
        rl.addWidget(self.r_go)
        rl.addWidget(self.r_no)
        self.r_go.clicked.connect(self.restart_apps)
        self.r_no.clicked.connect(self.rbar.hide)
        self.rbar.hide()
        root.addWidget(self.rbar)
        self.r_apps = []

        bb = QDialogButtonBox()
        self.b_def = bb.addButton(QDialogButtonBox.StandardButton.RestoreDefaults)
        self.b_apply = bb.addButton(QDialogButtonBox.StandardButton.Apply)
        self.b_close = bb.addButton(QDialogButtonBox.StandardButton.Close)
        self.b_def.setText(_("Defaults"))
        self.b_apply.setText(_("Apply"))
        self.b_close.setText(_("Close"))
        self.b_def.clicked.connect(self.defaults)
        self.b_apply.clicked.connect(self.apply_full)
        self.b_close.clicked.connect(self.close)
        if embedded:   # inside System Settings the host closes the page
            self.b_close.hide()
            root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(bb)

        self.applied = load()
        self.set_vals(self.applied)

        # live effect updates (debounced, not to poke KWin too often)
        self.timer = QTimer(self, singleShot=True, interval=350)
        self.timer.timeout.connect(self.apply_quick)
        self.ptimer = QTimer(self, singleShot=True, interval=500)
        self.ptimer.timeout.connect(self.apply_panel)
        self.dtimer = QTimer(self, singleShot=True, interval=700)
        self.dtimer.timeout.connect(lambda: self.run("deco", _("Done.")))
        for key, wid in self.w.items():
            how = KEYS[key][1]
            if how == "quick":
                wid.changed.connect(lambda *_: self.timer.start())
            elif how == "panel":
                wid.changed.connect(lambda *_: self.ptimer.start())
            elif how == "deco":
                wid.changed.connect(lambda *_: self.dtimer.start())
            else:
                wid.changed.connect(lambda *_: self.update_state())
        self.update_state()
        if rc_general("RestartPending"):
            rc_general("RestartPending", "")
            self.status.setText(_("Done: the theme was rebuilt."))
            QTimer.singleShot(400, self.offer_restart)

    # ---------- tabs ----------
    def add(self, form, key, wid, label=""):
        self.w[key] = wid
        form.addRow(label, wid)

    def tab_glass(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.addWidget(note(_("How much windows, the panel and menus let through what is beneath them, and how strongly it is blurred.")))
        pr = QHBoxLayout()
        for name, vals in PRESETS.items():
            b = QPushButton(_(name))
            b.clicked.connect(lambda _checked=False, v=vals: self.preset(v))
            pr.addWidget(b)
        box = QGroupBox(_("Presets"))
        box.setLayout(pr)
        root.addWidget(box)

        form = QFormLayout()
        self.add(form, G("TransparencyWindows"), Slider(0, 100, _("solid"), _("transparent"), "{}%"),
                 _("Window transparency:"))
        self.add(form, G("TransparencyPanel"), Slider(0, 100, _("solid"), _("transparent"), "{}%"),
                 _("Panel transparency:"))
        self.add(form, G("TransparencyMenus"), Slider(0, 100, _("solid"), _("transparent"), "{}%"),
                 _("Menu transparency:"))
        self.add(form, G("Frost"), Slider(1, 15, _("weak"), _("strong")), _("Frost (for everything):"))
        self.add(form, G("Noise"), Slider(0, 20, _("smooth"), _("grainy")), _("Grain:"))
        self.add(form, G("Refraction"), Slider(0, 30, _("none"), _("strong")), _("Edge refraction:"))
        self.add(form, G("AppGlass"), Check(_("Glass for Telegram, Discord and VS Code")))
        g = QGroupBox(_("Fine tuning"))
        g.setLayout(form)
        root.addWidget(g)
        root.addWidget(note(_("Window, panel and menu transparency are set separately and applied with “Apply”; Qt apps (Dolphin, Kate…) pick it up after they restart — the settings offer to reopen them. Frost, grain and refraction are shared by all glass: the KWin blur effect cannot use a different strength per window, so a window is made “more frosted” by lowering its transparency.")))
        root.addStretch(1)
        return page

    def tab_windows(self):
        page = QWidget()
        root = QVBoxLayout(page)
        form = QFormLayout()
        self.add(form, ("Windows", "Decoration"),
                 Combo([("prismglass", _("PrismGlass — matches the theme")),
                        ("breeze", _("Breeze — standard, uses the theme colors")),
                        ("own", _("Your own, chosen in System Settings") + own_decoration())]),
                 _("Window decoration:"))
        self.add(form, ("Windows", "ButtonStyle"),
                 Combo([("traffic", _("Colored circles, symbol on hover (macOS)")),
                        ("traffic_glyphs", _("Colored circles with symbols")),
                        ("glass", _("Glass circles, close turns red")),
                        ("accent", _("Circles in the accent color")),
                        ("tiles", _("Glass tiles (Windows-like)"))]),
                 _("Button style:"))
        self.add(form, ("Windows", "ButtonSize"),
                 Choice([("small", _("Small")), ("medium", _("Medium")), ("large", _("Large")),
                         ("xlarge", _("Extra large"))]), _("Button size:"))
        self.add(form, ("Windows", "ButtonsSide"),
                 Choice([("left", _("Left, like macOS")), ("right", _("Right, like Windows"))]),
                 _("Window buttons:"))
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        mn, mx = Check(_("Minimize")), Check(_("Maximize"))
        self.w[("Windows", "ShowMinimize")] = mn
        self.w[("Windows", "ShowMaximize")] = mx
        rl.addWidget(QLabel(_("Close,")))
        rl.addWidget(mn)
        rl.addWidget(mx)
        rl.addStretch(1)
        form.addRow(_("Which buttons:"), row)
        self.add(form, ("Windows", "TitleAlign"),
                 Combo([("Left", _("Left")), ("Center", _("Center")), ("Right", _("Right"))]),
                 _("Window title:"))
        self.add(form, ("Windows", "Corners"), Slider(0, 24, _("sharp"), _("round"), "{} px"),
                 _("Corner rounding:"))
        self.add(form, ("Windows", "Shadow"), Slider(0, 150, _("none"), _("deep"), "{}%"),
                 _("Window shadow:"))

        self.add(form, ("Windows", "Outline"),
                 Choice([("none", _("None")), ("subtle", _("Subtle highlight")), ("bright", _("Bright highlight"))]),
                 _("Window edge:"))
        g = QGroupBox(_("Windows"))
        g.setLayout(form)
        root.addWidget(g)
        root.addWidget(note(_("Everything on this tab applies by itself within a second, the panel is not restarted. The decoration can also be changed in System Settings: the theme notices it and does not override it. Breeze follows the theme colors and accent; third-party image decorations (Aurorae) do not, they have their own colors.")))
        root.addStretch(1)
        return page

    def tab_depth(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.addWidget(note(_("As if a flashlight shines on the windows from the screen. The active window is closer to the light — its shadow is wider, softer and lighter. Inactive windows rest against the wallpaper — their shadow is short, dark and crisp; they can also be dimmed. Menus and popups float above everything.")))
        form = QFormLayout()
        self.add(form, ("Windows", "Depth"), Slider(0, 100, _("flat"), _("deep", "depth"), "{}%"),
                 _("Overall depth:"))
        self.add(form, ("Windows", "ActiveLift"), Slider(0, 50, _("at the wall"), _("at the flashlight"), "{}%"),
                 _("Active window: closeness to light:"))
        self.add(form, ("Windows", "InactiveShadowSize"), Slider(10, 100, _("short"), _("like the active one"), "{}%"),
                 _("Inactive shadow: size:"))
        self.add(form, ("Windows", "InactiveShadowStrength"), Slider(10, 150, _("light"), _("dark, crisp"), "{}%"),
                 _("Inactive shadow: density:"))
        self.add(form, ("Windows", "InactiveShrink"), Slider(0, 6, _("same as active"), _("noticeably"), "{} px"),
                 _("Window right below the active one is smaller by:"))
        self.add(form, ("Windows", "LayerStep"), Slider(0, 4, _("all at one depth"), _("steep staircase"), "+{} px"),
                 _("Each further layer is smaller by another:"))
        self.add(form, ("Windows", "MaxLayers"), Slider(1, 10, "1", "10", "{}"),
                 _("Number of depth layers:"))
        self.add(form, ("Windows", "DepthAnimation"), Slider(0, 800, _("instant"), _("slow"), _("{} ms")),
                 _("Depth change speed:"))
        self.add(form, ("Windows", "DepthCurve"),
                 Combo([("linear", _("Even and quick")),
                        ("smooth", _("Smooth: speeds up and slows down")),
                        ("soft", _("Quick start, soft stop")),
                        ("spring", _("Springy: a slight overshoot"))]),
                 _("Animation style:"))
        self.add(form, ("Windows", "DimInactive"), Slider(0, 40, _("none"), _("strong"), "{}%"),
                 _("Dim inactive windows:"))
        g = QGroupBox(_("Active and inactive windows"))
        g.setLayout(form)
        root.addWidget(g)
        f2 = QFormLayout()
        self.add(f2, ("Windows", "MenuDepth"), Slider(0, 100, _("low"), _("high"), "{}%"),
                 _("Menus and popups:"))
        g2 = QGroupBox(_("Menus, tooltips and popups"))
        g2.setLayout(f2)
        root.addWidget(g2)
        root.addWidget(note(_("“Overall depth” moves the three sliders below it at once; they can be adjusted separately. Windows change within a second; menus with “Apply” (Qt apps see the new menu shadows after they restart).")))
        root.addStretch(1)
        # the overall slider drives three separate ones
        self.w[("Windows", "Depth")].changed.connect(self.depth_master)
        return page

    def depth_master(self, d):
        for key, val in ((("Windows", "ActiveLift"), round(25 * d / 100)),
                         (("Windows", "InactiveShadowSize"), round(100 - 65 * d / 100)),
                         (("Windows", "InactiveShadowStrength"), round(100 + 40 * d / 100))):
            self.w[key].setValue(val)

    def tab_color(self):
        page = QWidget()
        root = QVBoxLayout(page)
        form = QFormLayout()
        self.add(form, ("Color", "Mode"),
                 Choice([("light", _("Light")), ("dark", _("Dark")),
                         ("auto", _("Automatic"))]), _("Theme:"))
        self.add(form, ("Color", "Accent"), Swatches(), _("Accent color:"))
        self.add(form, ("Color", "TintFolders"), Check(_("Folders in the accent color")))
        g = QGroupBox(_("Color"))
        g.setLayout(form)
        root.addWidget(g)
        lf = QFormLayout()
        self.add(lf, ("General", "Language"),
                 Combo([("auto", _("As in the system")), ("en", "English"), ("ru", "Русский")]),
                 _("Language:"))
        lg = QGroupBox(_("Language"))
        lg.setLayout(lf)
        root.addWidget(lg)
        root.addWidget(note(_("The interface language changes the next time the settings are opened.")))
        root.addWidget(note(_("“Automatic” is light by day and dark at night, following the Plasma night color schedule. The accent colors selection, switches, sliders, links and window buttons on hover. Applied with “Apply”; open Qt apps get the new color after they restart.")))
        root.addStretch(1)
        return page

    def tab_panel(self):
        page = QWidget()
        root = QVBoxLayout(page)
        form = QFormLayout()
        self.add(form, ("Panel", "Position"),
                 Choice([("bottom", _("Bottom")), ("top", _("Top")), ("left", _("Left")),
                         ("right", _("Right"))]), _("Screen edge:"))
        self.add(form, ("Panel", "Thickness"), Slider(36, 80, _("thin"), _("thick"), "{} px"),
                 _("Thickness:"))
        self.add(form, ("Panel", "Length"),
                 Choice([("fit", _("Fit content, like a Dock")), ("fill", _("Full length"))]),
                 _("Length:"))
        self.add(form, ("Panel", "Hiding"),
                 Combo([("dodgewindows", _("Dodge windows")),
                        ("none", _("Always visible")),
                        ("autohide", _("Auto-hide")),
                        ("windowsgobelow", _("Windows can cover it"))]), _("Visibility:"))
        self.add(form, ("Panel", "Opacity"),
                 Combo([("translucent", _("Glass")), ("adaptive", _("Glass, denser with a maximized window")),
                        ("opaque", _("Opaque"))]), _("Background:"))
        self.add(form, ("Panel", "Floating"), Check(_("Floating, with a gap from the edge")))
        self.add(form, ("Panel", "TrayScale"), Check(_("Tray icons sized to the panel")))
        clock = QWidget()
        cl = QHBoxLayout(clock)
        cl.setContentsMargins(0, 0, 0, 0)
        d, sec = Check(_("Date")), Check(_("Seconds"))
        self.w[("Panel", "ClockDate")] = d
        self.w[("Panel", "ClockSeconds")] = sec
        cl.addWidget(d)
        cl.addWidget(sec)
        cl.addStretch(1)
        form.addRow(_("Clock:"), clock)
        g = QGroupBox(_("Panel"))
        g.setLayout(form)
        root.addWidget(g)
        root.addWidget(note(_("Everything on this tab changes right away, without restarting the panel.")))
        root.addStretch(1)
        return page

    # ---------- values ----------
    def vals(self):
        return {k: w.value() for k, w in self.w.items()}

    def set_vals(self, v):
        for k, val in v.items():
            if k in self.w:
                self.w[k].setValue(val)

    def preset(self, v):
        self.set_vals(v)
        self.timer.start()
        self.update_state()

    def defaults(self):
        d = {k: dv for k, (dv, _q) in KEYS.items() if k != ("Color", "Mode")}
        self.preset(d)

    def dirty_full(self):
        cur = self.vals()
        return [k for k, (_d, how) in KEYS.items()
                if how == "full" and cur.get(k) != self.applied.get(k)]

    def update_state(self):
        dirty = bool(self.dirty_full())
        self.b_apply.setEnabled(dirty and self.proc is None)
        if dirty and self.proc is None:
            self.status.setText(_("There are changes — press “Apply”."))

    # ---------- applying ----------
    def run(self, mode, done_text):
        if self.proc is not None:
            if mode in ("quick", "panel", "deco"):
                self.pending_quick = mode
            return
        cur = self.vals()
        # the decoration may have been changed in System Settings while this window
        # was open: if it was not touched here, take the value from the file
        dk = ("Windows", "Decoration")
        if cur[dk] == self.applied.get(dk):
            cp = configparser.ConfigParser()
            cp.optionxform = str
            cp.read(RC)
            disk = cp.get("Windows", "Decoration", fallback=cur[dk])
            cur[dk] = self.applied[dk] = disk
            self.w[dk].blockSignals(True)
            self.w[dk].setValue(disk)
            self.w[dk].blockSignals(False)
        if mode in ("quick", "panel", "deco"):
            # what needs a rebuild is left alone in quick mode
            to_save = {k: (self.applied[k] if KEYS[k][1] == "full" else cur[k]) for k in KEYS}
        else:
            to_save = cur
        self.kv_changed = mode == "full" and any(
            to_save.get(k) != self.applied.get(k) for k in KVANTUM_KEYS)
        save(to_save)
        self.saved = to_save
        self.proc = QProcess(self)
        self.proc.finished.connect(lambda code, _st: self.finished(code, mode, done_text))
        self.proc.start("bash", [str(APPLY), mode])
        self.b_apply.setEnabled(False)
        self.status.setText(_("Applying…") if mode == "quick" else
                            _("Rebuilding the theme, the panel will restart…"))

    def finished(self, code, mode, done_text):
        err = bytes(self.proc.readAllStandardError()).decode(errors="replace").strip()
        self.proc = None
        if code == 0:
            self.applied = dict(self.saved)
            self.status.setText(done_text)
            if mode == "full" and self.kv_changed:
                self.restart_self()
                return
        else:
            self.status.setText(_("Error: ") + (err.splitlines()[-1] if err else _("code {}").format(code)))
        if self.pending_quick:
            m, self.pending_quick = self.pending_quick, False
            self.run(m, _("Done."))
        self.update_state()

    # ---------- reopening Qt apps ----------
    def restart_self(self):
        """Reopen this window (or System Settings on this page) to show the new look."""
        rc_general("LastTab", self.tabs.currentIndex())
        rc_general("RestartPending", "true")
        if self.embedded:
            cmd = "sleep 1; exec systemsettings kcm_prismglass"
        else:
            cmd = f"sleep 0.5; exec '{sys.executable}' -I '{Path(__file__).resolve()}'"
        subprocess.Popen(["sh", "-c", cmd], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        QApplication.instance().quit()

    def offer_restart(self):
        self.r_apps = restart.kvantum_apps()
        if not self.r_apps:
            return
        self.r_text.setText(_("These open apps show the new look after they are reopened: {}.")
                            .format(restart.summary(self.r_apps)))
        self.r_go.setEnabled(True)
        self.rbar.show()

    def restart_apps(self):
        self.r_go.setEnabled(False)
        self.r_cmds = {pid: restart.command_of(pid) for pid, _n in self.r_apps}
        self.r_names = dict(self.r_apps)
        restart.close_windows(list(self.r_cmds))
        self.r_left = 60            # wait up to 30 s (unsaved files may ask first)
        self.r_done = []
        self.r_timer = QTimer(self, interval=500)
        self.r_timer.timeout.connect(self.restart_tick)
        self.r_timer.start()
        self.r_text.setText(_("Closing the apps…"))

    def restart_tick(self):
        for pid in list(self.r_cmds):
            if not restart.alive(pid):
                cmd = self.r_cmds.pop(pid)
                if cmd:
                    restart.relaunch(*cmd)
                    self.r_done.append((pid, self.r_names[pid]))
        self.r_left -= 1
        if self.r_cmds and self.r_left > 0:
            return
        self.r_timer.stop()
        self.rbar.hide()
        msg = _("Reopened: {}.").format(restart.summary(self.r_done)) if self.r_done else ""
        if self.r_cmds:
            still = [(p, self.r_names[p]) for p in self.r_cmds]
            msg += " " + _("Still open (not closed): {}.").format(restart.summary(still))
        self.status.setText(msg.strip())

    def apply_quick(self):
        self.run("quick", _("Done."))

    def apply_panel(self):
        self.run("panel", _("Done."))

    def apply_full(self):
        self.run("full", _("Done: the theme was rebuilt."))


def embed(parent_ptr):
    """Embed the settings in a System Settings page (called by kcm_prismglass)."""
    from PyQt6 import sip
    parent = sip.wrapinstance(parent_ptr, QWidget)
    w = Win(parent, embedded=True)   # owned by the C++ parent
    lay = parent.layout()
    if lay is not None:
        lay.addWidget(w)
    w.show()
    return None


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", "wayland;xcb")
    app = QApplication(sys.argv)
    app.setApplicationName("prismglass-settings")
    app.setDesktopFileName("prismglass-settings")
    w = Win()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
