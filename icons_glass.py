"""PrismGlass: custom glass icons (folders, trash, drives, launcher).

Loaded by gen.py (build_icons) and placed into the overlay icon theme
PrismGlass-{Dark,Light}-Icons under places/scalable.
"""

# Glyphs on a 64×64 grid, white over the folder front (center ~32,40)
GLYPHS = {
    "home": '<path d="M32 29 L22 37.5 V48 H28.5 V41.5 H35.5 V48 H42 V37.5 Z"/>',
    "desktop": ('<rect x="21" y="31" width="22" height="14" rx="2"/>'
                '<rect x="28" y="46.5" width="8" height="2.2" rx="1.1"/>'),
    "documents": ('<path d="M25 28 H35 L40 33 V50 H25 Z"/>'
                  '<path d="M28 37 H37 M28 41 H37 M28 45 H34" style="fill:none;stroke:#3a7fe0;'
                  'stroke-width:1.6;stroke-linecap:round;opacity:.55"/>'),
    "downloads": ('<path d="M29.6 27 H34.4 V37.5 H39.5 L32 46 L24.5 37.5 H29.6 Z"/>'
                  '<rect x="23" y="48" width="18" height="2.6" rx="1.3"/>'),
    "music": ('<path d="M28 31.5 L41 28.5 V44 A3.8 3.4 0 1 1 38.4 40.8 V33.2 L30.6 35 V47.5 '
              'A3.8 3.4 0 1 1 28 44.3 Z"/>'),
    "pictures": ('<rect x="21.5" y="29" width="21" height="18" rx="2.5" style="fill:none;stroke:#fff;'
                 'stroke-width:2.2"/><path d="M23.5 45 L29.5 37.5 L33.5 42 L36 39.5 L40.5 45 Z"/>'
                 '<circle cx="37" cy="34" r="2.2"/>'),
    "videos": ('<rect x="21" y="30" width="22" height="16" rx="3"/>'
               '<path d="M29.5 34 L36.5 38 L29.5 42 Z" style="fill:#3a7fe0;opacity:.8"/>'),
    "network": ('<circle cx="32" cy="38.5" r="10" style="fill:none;stroke:#fff;stroke-width:2.2"/>'
                '<ellipse cx="32" cy="38.5" rx="4.2" ry="10" style="fill:none;stroke:#fff;stroke-width:2"/>'
                '<path d="M22.5 38.5 H41.5" style="fill:none;stroke:#fff;stroke-width:2"/>'),
    "cloud": '<path d="M26 46 A5.5 5.5 0 0 1 26.5 35 A7.5 7.5 0 0 1 40.5 34.5 A5.8 5.8 0 0 1 39 46 Z"/>',
}

ICON_NAMES = {
    None: ("folder", "inode-directory", "folder-blue", "folder-open", "folder-blue-open"),
    "home": ("user-home", "folder-home", "folder-blue-home", "go-home-folder"),
    "desktop": ("user-desktop", "folder-desktop", "folder-blue-desktop"),
    "documents": ("folder-documents", "folder-blue-documents", "folder-text"),
    "downloads": ("folder-download", "folder-downloads", "folder-blue-download"),
    "music": ("folder-music", "folder-sound", "folder-blue-music"),
    "pictures": ("folder-pictures", "folder-images", "folder-image", "folder-blue-pictures"),
    "videos": ("folder-videos", "folder-video", "folder-blue-videos"),
    "network": ("folder-network", "folder-remote", "network-workgroup", "folder-publicshare"),
    "cloud": ("folder-cloud", "folder-onedrive", "folder-gdrive", "folder-dropbox"),
}

SVG_HEAD = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'


FOLDER_BASE = [(47, 123, 245)]   # folder color (theme accent), set by build_glass_icons


def _mix(c, t, k):
    return "#%02x%02x%02x" % tuple(int(a + (b - a) * k) for a, b in zip(c, t))


def glass_folder(glyph=None):
    """Glass folder: back wall, translucent front with a highlight
    along the top edge, a soft shadow and a white glyph. Color: FOLDER_BASE."""
    g = GLYPHS.get(glyph, "")
    b = FOLDER_BASE[0]
    W, K = (255, 255, 255), (0, 0, 0)
    pal = {"#4f9bf2": _mix(b, W, .18), "#2a6fd6": _mix(b, K, .12), "#a9dcff": _mix(b, W, .62),
           "#6db8fb": _mix(b, W, .36), "#3d8ef0": _mix(b, W, .08), "#3a7fe0": _mix(b, K, .05)}
    g = g.replace("#3a7fe0", pal["#3a7fe0"])
    return (SVG_HEAD + """
<defs>
 <linearGradient id="back" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#4f9bf2"/><stop offset="1" stop-color="#2a6fd6"/></linearGradient>
 <linearGradient id="front" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#a9dcff" stop-opacity=".96"/>
  <stop offset=".45" stop-color="#6db8fb" stop-opacity=".92"/>
  <stop offset="1" stop-color="#3d8ef0" stop-opacity=".95"/></linearGradient>
 <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
 <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".3" stop-color="#fff" stop-opacity=".25"/>
  <stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>
 <radialGradient id="shadow" cx="32" cy="57.5" r="26" gradientTransform="matrix(1 0 0 .16 0 48.3)" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#000" stop-opacity=".35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
</defs>
<ellipse cx="32" cy="57.5" rx="27" ry="4.2" fill="url(#shadow)"/>
<path d="M8 15.5 A4.5 4.5 0 0 1 12.5 11 H24 A4 4 0 0 1 27 12.4 L30 15.5 H51.5 A4.5 4.5 0 0 1 56 20 V50 H8 Z" fill="url(#back)"/>
<path d="M12 17.5 H52 V26 H12 Z" fill="#fff" fill-opacity=".85"/>
<rect x="6" y="21.5" width="52" height="34" rx="5" fill="url(#front)"/>
<rect x="6" y="21.5" width="52" height="15" rx="5" fill="url(#sheen)"/>
<rect x="6.5" y="22" width="51" height="33" rx="4.5" fill="none" stroke="url(#rim)" stroke-width="1"/>
<g fill="#fff" fill-opacity=".93">""" + g + "</g>\n</svg>\n").replace(
        "#4f9bf2", pal["#4f9bf2"]).replace("#2a6fd6", pal["#2a6fd6"]).replace(
        "#a9dcff", pal["#a9dcff"]).replace("#6db8fb", pal["#6db8fb"]).replace("#3d8ef0", pal["#3d8ef0"])


def glass_trash(full=False):
    paper = ('<path d="M24 17 L30 9 L37 13 L41 8 L44 17 Z" fill="#fff" fill-opacity=".9"/>'
             '<path d="M22 18 L27 12 L33 15 Z" fill="#d9ecff"/>') if full else ""
    return (SVG_HEAD + """
<defs>
 <linearGradient id="b" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#eef6ff" stop-opacity=".95"/><stop offset="1" stop-color="#a6c9ee" stop-opacity=".95"/></linearGradient>
 <linearGradient id="r" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#c9dcf2"/><stop offset="1" stop-color="#5f8fc6"/></linearGradient>
 <radialGradient id="s" cx="32" cy="59" r="20" gradientTransform="matrix(1 0 0 .18 0 48.4)" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#000" stop-opacity=".35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
</defs>
<ellipse cx="32" cy="59" rx="20" ry="3.5" fill="url(#s)"/>
""" + paper + """
<path d="M15 18 H49 L46 55 A4 4 0 0 1 42 58.5 H22 A4 4 0 0 1 18 55 Z" fill="url(#b)" stroke="url(#r)" stroke-width="1.2"/>
<path d="M25 24 L26 52 M32 24 V52 M39 24 L38 52" stroke="#5a8cc8" stroke-opacity=".75" stroke-width="2.2" stroke-linecap="round"/>
<rect x="12.5" y="15" width="39" height="5" rx="2.5" fill="#f4f9ff" stroke="#6f9bd0" stroke-width="1"/>
</svg>
""")


def glass_drive(removable=False):
    dot = "#f5b83d" if removable else "#3cc86b"
    return (SVG_HEAD + """
<defs>
 <linearGradient id="b" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#f4f7fb"/><stop offset="1" stop-color="#aeb8c6"/></linearGradient>
 <linearGradient id="h" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<rect x="7" y="22" width="50" height="24" rx="6" fill="url(#b)" stroke="#8793a3" stroke-width="1"/>
<rect x="8" y="23" width="48" height="10" rx="5" fill="url(#h)"/>
<rect x="13" y="38" width="28" height="2.4" rx="1.2" fill="#7e8a9a" fill-opacity=".6"/>
<circle cx="49" cy="39" r="2.4" fill=\"""" + dot + """\"/>
</svg>
""")


def glass_prism():
    """Launcher icon: a glass prism splitting a ray into a rainbow."""
    return (SVG_HEAD + """
<defs>
 <linearGradient id="p" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#ffffff" stop-opacity=".95"/><stop offset=".5" stop-color="#cfe6ff" stop-opacity=".75"/>
  <stop offset="1" stop-color="#7fb4f5" stop-opacity=".85"/></linearGradient>
 <linearGradient id="ray" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ff5f6d"/><stop offset=".25" stop-color="#ffb347"/><stop offset=".5" stop-color="#4cd964"/>
  <stop offset=".75" stop-color="#4c8dff"/><stop offset="1" stop-color="#b06bff"/></linearGradient>
</defs>
<path d="M2 36 L24 31" stroke="#fff" stroke-opacity=".9" stroke-width="2.4" stroke-linecap="round"/>
<path d="M40 30 L62 22 L62 44 L41 37 Z" fill="url(#ray)" fill-opacity=".9"/>
<path d="M32 8 L54 50 H10 Z" fill="url(#p)" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>
<path d="M32 8 L38 50" stroke="#fff" stroke-opacity=".7" stroke-width="1.4"/>
</svg>
""")


def build_glass_icons(root, tint=None):
    """Write the icons to root/places/scalable; return (directory, context)."""
    if tint:
        FOLDER_BASE[0] = tuple(tint)
    d = root / "places/scalable"
    d.mkdir(parents=True, exist_ok=True)
    for glyph, names in ICON_NAMES.items():
        body = glass_folder(glyph)
        for n in names:
            (d / f"{n}.svg").write_text(body)
    for n in ("user-trash", "trash-empty"):
        (d / f"{n}.svg").write_text(glass_trash(False))
    for n in ("user-trash-full", "trash-full"):
        (d / f"{n}.svg").write_text(glass_trash(True))
    for n in ("drive-harddisk", "drive-harddisk-root", "drive-harddisk-system", "drive-partition"):
        (d / f"{n}.svg").write_text(glass_drive(False))
    for n in ("drive-removable-media", "drive-removable-media-usb", "media-flash"):
        (d / f"{n}.svg").write_text(glass_drive(True))
    for n in ("start-here", "start-here-kde", "start-here-kde-plasma"):
        (d / f"{n}.svg").write_text(glass_prism())
    return ("places/scalable", "Places")
