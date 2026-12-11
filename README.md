# PrismGlass

**A glass ("liquid glass") theme for KDE Plasma 6, with its own settings app.**

[Русская версия](README.ru.md)

<!-- Add your own desktop screenshot here: docs/screenshot.png -->

PrismGlass turns the panel, menus, popups, window title bars and Qt apps into frosted glass, and adds a sense of depth to your windows:

- **Glass everywhere:** panel, launcher, tray popups, tooltips, title bars and Qt apps (through Kvantum), with blur, grain, edge refraction and a soft highlight. Window, panel and menu transparency are set separately.
- **Flashlight shadows:** the active window sits closer to the light, so its shadow is wide and soft. Inactive windows rest against the wallpaper, so their shadows are short, dark and crisp. Menus and popups float above everything.
- **Depth layers:** every window below the active one is a little smaller, layer by layer, on each monitor. When you switch windows, they trade places in one smooth, synchronized animation, and the shadow grows with the window. Pick the animation style: even, smooth (speeds up and slows down), soft stop or springy.
- **Glass toolbars:** the toolbar and menu bar are glass, joined with the title bar; thin dark lines separate the toolbar, sidebars, splitters and menu sections.
- **Window buttons:** macOS-style traffic lights, glass circles, accent circles or Windows-like tiles, on the left or on the right. GTK, libadwaita and Telegram follow the same layout.
- **Light, dark or automatic mode**, 8 accent colors, glass folder icons in the accent color.
- **Panel controls:** screen edge, thickness, Dock-like length, floating, visibility and clock.
- **Settings app** in English and Russian, also built into System Settings → Appearance.

![Settings — Depth](docs/settings-depth.png)

## Requirements

- KDE Plasma 6 (tested on Plasma 6.8 with Wayland)
- Python 3 with PyQt6
- Kvantum (with its bundled KvMojave theme)
- [Better Blur DX](https://github.com/xarblu/kwin-effects-better-blur-dx): the blur behind the glass
- [KDE Rounded Corners](https://github.com/matinlotfali/KDE-Rounded-Corners): rounded window corners and outlines
- Optional: the **Mkos-Big-Sur** icon theme (KDE Store). Without it, Breeze icons are used.
- Optional, for the System Settings page: `cmake`, `ninja`, a C++ compiler, `extra-cmake-modules`, `kcmutils` and the Python development headers

On Arch / CachyOS / Manjaro:

```bash
sudo pacman -S --needed python-pyqt6 kvantum qt6-tools cmake ninja extra-cmake-modules kcmutils
yay -S kwin-effects-better-blur-dx kwin-effect-rounded-corners-git
```

On other distributions, install the same packages under their local names and build Better Blur DX and Rounded Corners from their GitHub pages.

## Install

```bash
git clone https://github.com/Dengazzz/prismglass.git
cd prismglass
./install.sh
```

Everything goes into your home folder; no root needed. The installer:

1. checks the dependencies;
2. copies PrismGlass to `~/.local/share/prismglass`;
3. adds **PrismGlass Settings** to the app launcher and the System Settings page;
4. generates the themes and applies them.

The panel restarts for a moment while the themes are applied. Log out and back in once afterwards, so window shadows animate smoothly.

Options:

- `--dark` or `--light` picks the starting mode (by default it follows your current color scheme).
- `--no-kcm` skips building the System Settings page.

## Use

Open **PrismGlass Settings** from the launcher, or go to **System Settings → Appearance → PrismGlass**. It has five tabs:

- **Glass:** transparency, frost, grain and refraction presets.
- **Windows:** decoration, button style and side, title, corners, shadow and edge.
- **Depth:** the flashlight, layer shrink, the number of layers, speed and dimming.
- **Color and Mode:** light, dark or automatic mode, the accent color and the interface language.
- **Panel:** position, size, visibility and clock.

Most changes apply right away. Changes to transparency, accent and mode need **Apply**, which rebuilds the theme.

## Uninstall

```bash
~/.local/share/prismglass/uninstall.sh
```

This switches back to Breeze and removes everything PrismGlass added. Your settings file `~/.config/prismglassrc` is kept.

## Notes

- Inactive windows are scaled down by a couple of pixels, so their text looks slightly softer than the active window's. Set **Depth → Window right below the active one is smaller by** to 0 to turn this off.
- KWin 6.8 switches SVG window decorations to its newer engine at every login, and that engine changes shadows instantly. A small autostart script (`prismglass-login.sh`) switches the decoration back to the engine that crossfades shadows.
- Qt apps that are already open pick up a new accent or transparency after they restart.

## License

GPL-3.0-or-later. The Kvantum themes are generated on your machine from Kvantum's KvMojave theme, which is also GPL-licensed.
