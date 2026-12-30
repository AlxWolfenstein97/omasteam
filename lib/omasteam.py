"""OmaSteam: Adwaita for Steam, in the Omarchy theme's colors, through Millennium.

Adwaita for Steam ships Catppuccin Mocha and Latte color themes. OmaSteam takes
the one that matches the theme's mode and swaps each Catppuccin color for the
same role in the Omarchy theme, as OmaWeb's role mapping gives it. Steam's own
web pages (store, community, support) get OmaWeb's reader, with the same
settings OmaWeb uses in the browser.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import roles  # noqa: E402  (the family's color recipe; an exact copy of OmaWeb's)

HERE = Path(__file__).resolve().parent.parent
THEME_ID = "omasteam"

# Adwaita for Steam, at the commit OmaSteam was checked against.
ADWAITA_REPO = "https://github.com/tkashkin/Adwaita-for-Steam"
# Bump when place_theme changes skin.json, so installed copies rebuild.
SKIN_REV = 2
ADWAITA_COMMIT = "8af0dd93048dca6609e7a05ff9cd8083531be9c4"

# The pages OmaWeb's reader paints inside Steam. Millennium puts a theme's
# scripts only into Valve's own sites, and keeps them off checkout.
VALVE_SITES = [
    "https://store.steampowered.com/",
    "https://steamcommunity.com/",
    "https://help.steampowered.com/",
    "https://partner.steamgames.com/",
]


def home() -> Path:
    return Path.home()


def steam_root() -> Path:
    return Path(os.environ.get("OMASTEAM_STEAM_DIR") or home() / ".local/share/Steam")


def theme_dir() -> Path:
    return steam_root() / "millennium/themes" / THEME_ID


def millennium_config() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or home() / ".config")
    return base / "millennium/config.json"


def cache_dir() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or home() / ".cache")
    return base / "omasteam"


def state_dir() -> Path:
    base = Path(os.environ.get("XDG_STATE_HOME") or home() / ".local/state")
    return base / "omarchy/omasteam"


def omaweb_lib() -> Path:
    return Path(os.environ.get("OMASTEAM_OMAWEB_LIB")
                or home() / ".config/omarchy/plugins/io.github.alxwolfenstein97.omaweb/lib")


def _omaweb():
    """OmaWeb's library, for the reader on Steam's web pages; None without it."""
    lib = omaweb_lib()
    if not (lib / "omaweb/reader.py").is_file():
        return None
    if str(lib) not in sys.path:
        sys.path.insert(0, str(lib))
    return lib


def current_colors() -> Path:
    return Path(os.environ.get("OMASTEAM_COLORS")
                or home() / ".local/state/omarchy/current/theme/colors.toml")


def pinned() -> str:
    """The theme Steam is pinned to, or "auto" to follow the desktop."""
    try:
        return (state_dir() / "theme").read_text().strip() or "auto"
    except OSError:
        return "auto"


def theme_colors() -> tuple[Path, str]:
    """The colors.toml to paint with, and its name. A pin that no longer
    exists follows the desktop."""
    name = pinned()
    if name != "auto":
        found = roles.find_theme(name)
        if found:
            return found / "colors.toml", name
    return current_colors(), "auto"


def theme_roles() -> tuple[dict[str, str], str]:
    colors, _ = roles.read_colors(theme_colors()[0])
    mode = roles.theme_mode(colors)
    return roles.roles_for(colors, mode), mode


# --------------------------------------------------------------------------- upstream

def adwaita() -> Path:
    """Adwaita for Steam at the pinned commit, fetched once into the cache.
    git checks the commit, so what's built is what was tested."""
    dest = cache_dir() / f"adwaita-{ADWAITA_COMMIT[:12]}"
    if (dest / "skin.json").is_file():
        return dest
    cache_dir().mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="adwaita-", dir=cache_dir()))
    try:
        git = ["git", "-C", str(tmp), "-c", "advice.detachedHead=false"]
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        subprocess.run([*git, "fetch", "-q", "--depth", "1", ADWAITA_REPO, ADWAITA_COMMIT], check=True, timeout=300)
        subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)
        got = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        if got != ADWAITA_COMMIT:
            raise SystemExit(f"omasteam: Adwaita came back as {got}, not {ADWAITA_COMMIT}")
        shutil.rmtree(tmp / ".git")
        for old in cache_dir().glob("adwaita-*"):
            if old != tmp:
                shutil.rmtree(old, ignore_errors=True)
        tmp.rename(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dest


# --------------------------------------------------------------------------- build

def colors_css(theme: dict[str, str], mode: str, upstream: Path) -> str:
    """Adwaita's Catppuccin color theme with each color on the Omarchy theme's
    role. The accent goes on the theme's accent (OmaWeb's mauve slot)."""
    flavor = "latte" if mode == "light" else "mocha"
    inverse = {v: k for k, v in roles.CATPPUCCIN[flavor].items()}
    css = (upstream / f"adwaita/colorthemes/catppuccin-{flavor}/catppuccin-{flavor}.css").read_text()
    out = []
    for line in css.splitlines():
        if "--adw-accent-bg-" in line:
            line = re.sub(r"#[0-9a-fA-F]{6}", theme["mauve"], line)
        else:
            line = re.sub(r"#[0-9a-fA-F]{6}\b",
                          lambda m: theme[inverse[m.group(0).lower()]] if m.group(0).lower() in inverse else m.group(0),
                          line)
        out.append(line)
    head = f"/* Adwaita colors from the Omarchy theme, read through Catppuccin {flavor.title()} */"
    return head + "\n" + "\n".join(out) + "\n" + (HERE / "theme/fixes.css").read_text()


def reader_export(dest: Path, theme: dict[str, str], mode: str) -> bool:
    """OmaWeb's reader for Valve's pages, in Steam's colors: the patched Dark
    Reader and, per site, what OmaWeb would tell the browser. False without
    OmaWeb (the pages then keep Valve's colors)."""
    if not _omaweb():
        return False
    from omaweb import fixes, host, reader  # noqa: PLC0415
    try:
        script, _ = reader.packed_script()
        idx = host.Index()
        idx.load()
    except (OSError, ValueError):
        return False
    # Steam's own colors, which a pin can set apart from OmaWeb's.
    idx.roles_css = fixes.roles_css(theme, mode, idx.engines["modes"] == "site", None)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "darkreader.js").write_bytes(script)
    sites = {url: idx.reader_for(url) for url in VALVE_SITES}
    settings = reader.theme({"theme": {"roles": theme, "mode": mode}})
    (dest / "reader.json").write_text(json.dumps({"theme": settings, "sites": sites}))
    return True


def write_whole(path: Path, text: str) -> None:
    """Replace another app's file in one step, so a crash can't leave half of
    it. Links and permissions stay."""
    path = path.resolve()
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, path.stat().st_mode & 0o7777 if path.exists() else 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def theme_is_ours() -> bool:
    """Whether the theme folder is one OmaSteam made."""
    dest = theme_dir()
    if (dest / "omarchy/upstream").is_file():
        return True
    try:
        return json.loads((dest / "skin.json").read_text())["name"].startswith("OmaSteam")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def place_theme(upstream: Path) -> None:
    """The Millennium theme folder: Adwaita for Steam plus OmaSteam's color
    theme ("Omarchy", the default) and scripts."""
    dest = theme_dir()
    marker = dest / "omarchy/upstream"
    built = f"{ADWAITA_COMMIT} skin {SKIN_REV}"
    if not (marker.is_file() and marker.read_text().strip() == built):
        if dest.exists() and not theme_is_ours():
            raise SystemExit(f"omasteam: {dest} isn't OmaSteam's; move it away first")
        # Made next to it and swapped in whole, never half a theme.
        final, dest = dest, dest.with_name(f".{THEME_ID}.new")
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(upstream, dest, ignore=shutil.ignore_patterns(".git", "screenshots", "scripts"))
        skin = json.loads((dest / "skin.json").read_text())
        skin["name"] = "OmaSteam (Adwaita)"
        skin["description"] = "Adwaita for Steam in your Omarchy theme's colors"
        skin.pop("github", None)
        ct = skin["Conditions"]["Color theme"]
        ct["values"] = {"Omarchy": {"TargetCss": {"affects": [".*"], "src": "omarchy/colors.css"},
                                    "TargetJs": {"affects": [".*"], "src": "omarchy/live.js"}},
                        **{k: v for k, v in ct["values"].items() if k != "Omarchy"}}
        ct["default"] = "Omarchy"
        # "System" takes Steam's system accent, black on Linux: the theme's wins.
        skin["Conditions"]["Accent color"]["default"] = "Theme default"
        (dest / "skin.json").write_text(json.dumps(skin, indent=4))
        (dest / "omarchy").mkdir(exist_ok=True)
        (dest / "omarchy/upstream").write_text(built + "\n")
        if final.exists():
            shutil.rmtree(final)
        dest.rename(final)
        dest = final
    for name in ("live.js", "web.js"):
        shutil.copy(HERE / "theme" / name, dest / "omarchy" / name)


def is_off() -> bool:
    """`omasteam off` holds through theme switches and updates, until `omasteam on`."""
    return (state_dir() / "off").is_file()


def version() -> str:
    return json.loads((HERE / "manifest.json").read_text())["version"]


def refresh() -> str:
    """At the shell's start: after an update, build once with the new version."""
    try:
        built = (state_dir() / "built").read_text().strip()
    except OSError:
        built = ""
    if is_off() or built == version() or not theme_is_ours():
        return ""
    return sync()


def sync(*, fetch: bool = True) -> str:
    """Build for the theme. Open Steam windows repaint by themselves."""
    if is_off():
        return "omasteam: off, so nothing was built; omasteam on turns it on"
    theme, mode = theme_roles()
    if not fetch and not (cache_dir() / f"adwaita-{ADWAITA_COMMIT[:12]}/skin.json").is_file():
        return "omasteam: Adwaita isn't fetched yet; run omasteam sync"
    upstream = adwaita()
    place_theme(upstream)
    out = theme_dir() / "omarchy"
    css = colors_css(theme, mode, upstream)
    (out / "colors.css").write_text(css)
    web = reader_export(out / "web", theme, mode)
    if not web:
        shutil.rmtree(out / "web", ignore_errors=True)
    digest = hashlib.sha1(css.encode())
    if web:
        digest.update((out / "web/reader.json").read_bytes())
    (out / "stamp").write_text(digest.hexdigest()[:12])
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir() / "built").write_text(version() + "\n")
    return f"omasteam: {mode} theme built" + ("" if web else " (Steam's web pages keep Valve's colors: that part needs OmaWeb)")


# --------------------------------------------------------------------------- Millennium

def _read_config() -> dict[str, Any]:
    try:
        cfg = json.loads(millennium_config().read_text())
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def _config_to_change() -> dict[str, Any]:
    """Millennium's settings, before writing them back. A file that's there but
    can't be read is left alone: writing would throw the rest of it away."""
    path = millennium_config()
    cfg: Any = {}
    if path.exists():
        try:
            cfg = json.loads(path.read_text())
        except (OSError, ValueError):
            cfg = None
    if not isinstance(cfg, dict) or not isinstance(cfg.get("themes", {}), dict):
        raise SystemExit(f"omasteam: can't read {path}, so it's left as it is; fix or remove it, then try again")
    return cfg


def activate() -> None:
    """Make OmaSteam Millennium's theme, remembering what was active."""
    cfg = _config_to_change()
    themes = cfg.setdefault("themes", {})
    state_dir().mkdir(parents=True, exist_ok=True)
    prev = state_dir() / "previous-theme"
    if themes.get("activeTheme") != THEME_ID and not prev.exists():
        prev.write_text(str(themes.get("activeTheme") or "default"))
    themes["activeTheme"] = THEME_ID
    conds = themes.setdefault("conditions", {}).setdefault(THEME_ID, {})
    conds["Color theme"] = "Omarchy"
    conds["Accent color"] = "Theme default"
    millennium_config().parent.mkdir(parents=True, exist_ok=True)
    write_whole(millennium_config(), json.dumps(cfg, indent=4))


def deactivate() -> None:
    """Back to the theme active before OmaSteam, and the theme folder gone."""
    cfg = _config_to_change()
    prev = state_dir() / "previous-theme"
    before = prev.read_text().strip() if prev.is_file() else "default"
    if before == THEME_ID:
        before = "default"
    themes = cfg.get("themes", {})
    if themes.get("activeTheme") == THEME_ID:
        themes["activeTheme"] = before
        themes.get("conditions", {}).pop(THEME_ID, None)
        write_whole(millennium_config(), json.dumps(cfg, indent=4))
    prev.unlink(missing_ok=True)
    if theme_is_ours():
        shutil.rmtree(theme_dir(), ignore_errors=True)


def status() -> str:
    lines = []
    lines.append("Millennium: " + ("installed" if Path("/usr/lib/millennium").exists() or shutil.which("millennium")
                                   or millennium_config().exists() else "not found"))
    if is_off():
        lines.append("off (omasteam on turns it on)")
    path, name = theme_colors()
    lines.append("theme: " + ("follows the desktop" if name == "auto" else f"pinned to {name}")
                 + ("" if (theme_dir() / "omarchy/colors.css").is_file() else " (not built yet)"))
    lines.append("active in Millennium: " + ("yes" if _read_config().get("themes", {}).get("activeTheme") == THEME_ID else "no"))
    lines.append("Steam's web pages: " + ("OmaWeb's reader" if (theme_dir() / "omarchy/web/reader.json").is_file()
                                          else "Valve's colors (needs OmaWeb)"))
    return "\n".join(lines)


def theme_command(args: list[str]) -> int:
    sub = args[0] if args else "show"
    if sub == "show":
        path, name = theme_colors()
        print(("auto (the desktop's theme)" if name == "auto" else name) + f": {path}")
    elif sub == "list":
        print("\n".join(roles.theme_names()))
    elif sub == "use" and len(args) == 2:
        if not roles.find_theme(args[1]):
            print(f"omasteam: no installed theme called {args[1]}", file=sys.stderr)
            return 1
        state_dir().mkdir(parents=True, exist_ok=True)
        # Using the desktop's own theme follows the desktop again.
        desktop = (home() / ".local/state/omarchy/current/theme.name")
        same = desktop.is_file() and desktop.read_text().strip() == args[1]
        (state_dir() / "theme").write_text("auto" if same else args[1])
        print(sync(fetch=False))
    elif sub == "auto":
        (state_dir() / "theme").unlink(missing_ok=True)
        print(sync(fetch=False))
    else:
        print("usage: omasteam theme [show|list|use <theme>|auto]", file=sys.stderr)
        return 2
    return 0


HELP = """usage: omasteam [status|sync|theme|on|off]

OmaSteam: Steam in your Omarchy theme's colors.

commands:
  status    what's on and which theme it follows (the default)
  sync      rebuild for the current theme
  theme     show | list | use <theme> | auto
  on        turn it on (restart Steam if it's open)
  off       turn it off (restart Steam if it's open)"""


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "sync":
        print(sync(fetch="--no-fetch" not in argv))
    elif cmd == "theme":
        return theme_command(argv[1:])
    elif cmd == "refresh":
        print(refresh())
    elif cmd == "on":
        (state_dir() / "off").unlink(missing_ok=True)
        print(sync())
        activate()
        print("omasteam: on; restart Steam if it's open")
    elif cmd == "off":
        state_dir().mkdir(parents=True, exist_ok=True)
        (state_dir() / "off").touch()
        deactivate()
        print("omasteam: off; restart Steam if it's open")
    elif cmd == "status":
        print(status())
    elif cmd in ("-h", "--help", "help"):
        print(HELP)
    else:
        print("usage: omasteam [status|sync|theme|on|off]", file=sys.stderr)
        return 2
    return 0
