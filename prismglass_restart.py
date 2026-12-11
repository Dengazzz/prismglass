"""PrismGlass: restart open Qt apps so Kvantum re-reads the theme.

Kvantum reads transparency and colors only when an app starts, so open
Qt apps (Dolphin, Kate…) keep the old look until they are reopened.
Windows are closed politely through KWin (as with the close button, so apps
save their state and may ask about unsaved files) and started again with
the same command line. An app that stays open (the user cancelled) is left
alone.
"""
import os
import re
import secrets
import subprocess
import tempfile
import time

KWIN = ["qdbus6", "org.kde.KWin"]


def _kwin_script(code):
    """Run a one-off KWin script; return the journal lines it printed."""
    tag = "PG" + secrets.token_hex(4)
    code = code.replace("@TAG@", tag)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(code)
        path = f.name
    name = "prismglass_" + tag
    since = time.time() - 1
    try:
        sid = subprocess.run(KWIN + ["/Scripting", "org.kde.kwin.Scripting.loadScript", path, name],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        subprocess.run(KWIN + [f"/Scripting/Script{sid}", "org.kde.kwin.Script.run"],
                       capture_output=True, timeout=5)
        subprocess.run(KWIN + ["/Scripting", "org.kde.kwin.Scripting.unloadScript", name],
                       capture_output=True, timeout=5)
        time.sleep(0.3)
        out = subprocess.run(["journalctl", "--user", "-o", "cat", "--since", f"@{since:.0f}"],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    finally:
        os.unlink(path)
    return [ln.split(tag, 1)[1].strip() for ln in out.splitlines() if tag in ln]


def _uses_kvantum(pid):
    try:
        with open(f"/proc/{pid}/maps") as f:
            return "libkvantum" in f.read()
    except OSError:
        return False


def _nice(res_class):
    n = res_class.split(".")[-1] or res_class
    return n[:1].upper() + n[1:]


def kvantum_apps(exclude_pid=None):
    """Open apps drawn by Kvantum: [(pid, name)], one entry per process."""
    lines = _kwin_script("""
var ws = workspace.windowList();
for (var i = 0; i < ws.length; i++) { var w = ws[i];
  if (w.normalWindow && !w.skipTaskbar) print("@TAG@ " + w.pid + " " + w.resourceClass); }
""")
    seen, apps = set(), []
    for ln in lines:
        m = re.match(r"(\d+) (\S+)", ln)
        if not m:
            continue
        pid = int(m.group(1))
        if pid in seen or pid == exclude_pid or pid == os.getpid():
            continue
        seen.add(pid)
        if _uses_kvantum(pid):
            apps.append((pid, _nice(m.group(2))))
    return apps


def summary(apps):
    """'Dolphin (2), Kate'"""
    count = {}
    for _pid, n in apps:
        count[n] = count.get(n, 0) + 1
    return ", ".join(f"{n} ({c})" if c > 1 else n for n, c in count.items())


def command_of(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            argv = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
        cwd = os.readlink(f"/proc/{pid}/cwd")
    except OSError:
        return None
    return argv, cwd


def close_windows(pids):
    """Ask KWin to close every window of these processes (like the close button)."""
    lst = ",".join(str(p) for p in pids)
    _kwin_script(f"""
var pids = [{lst}];
var ws = workspace.windowList();
for (var i = 0; i < ws.length; i++) {{ var w = ws[i];
  if (pids.indexOf(w.pid) >= 0 && w.normalWindow) w.closeWindow(); }}
print("@TAG@ done");
""")


def alive(pid):
    return os.path.exists(f"/proc/{pid}")


def relaunch(argv, cwd):
    subprocess.Popen(argv, cwd=cwd if os.path.isdir(cwd) else None,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
