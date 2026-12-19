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
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent.parent
THEME_ID = "omasteam"

# Adwaita for Steam, at the commit OmaSteam was checked against.
ADWAITA_REPO = "https://github.com/tkashkin/Adwaita-for-Steam"
ADWAITA_COMMIT = "8af0dd93048dca6609e7a05ff9cd8083531be9c4"

# Catppuccin's own palette (catppuccin/palette 1.8.0, MIT): how Adwaita's
# Catppuccin color themes are read back into roles.
CATPPUCCIN = {
    "latte": {"rosewater": "#dc8a78", "flamingo": "#dd7878", "pink": "#ea76cb", "mauve": "#8839ef", "red": "#d20f39", "maroon": "#e64553", "peach": "#fe640b", "yellow": "#df8e1d", "green": "#40a02b", "teal": "#179299", "sky": "#04a5e5", "sapphire": "#209fb5", "blue": "#1e66f5", "lavender": "#7287fd", "text": "#4c4f69", "subtext1": "#5c5f77", "subtext0": "#6c6f85", "overlay2": "#7c7f93", "overlay1": "#8c8fa1", "overlay0": "#9ca0b0", "surface2": "#acb0be", "surface1": "#bcc0cc", "surface0": "#ccd0da", "base": "#eff1f5", "mantle": "#e6e9ef", "crust": "#dce0e8"},
    "mocha": {"rosewater": "#f5e0dc", "flamingo": "#f2cdcd", "pink": "#f5c2e7", "mauve": "#cba6f7", "red": "#f38ba8", "maroon": "#eba0ac", "peach": "#fab387", "yellow": "#f9e2af", "green": "#a6e3a1", "teal": "#94e2d5", "sky": "#89dceb", "sapphire": "#74c7ec", "blue": "#89b4fa", "lavender": "#b4befe", "text": "#cdd6f4", "subtext1": "#bac2de", "subtext0": "#a6adc8", "overlay2": "#9399b2", "overlay1": "#7f849c", "overlay0": "#6c7086", "surface2": "#585b70", "surface1": "#45475a", "surface0": "#313244", "base": "#1e1e2e", "mantle": "#181825", "crust": "#11111b"},
}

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
    """OmaWeb's library: the family's role mapping and reader."""
    lib = omaweb_lib()
    if not (lib / "omaweb/palette.py").is_file():
        raise SystemExit("omasteam: OmaWeb isn't installed; it gives OmaSteam its colors")
    if str(lib) not in sys.path:
        sys.path.insert(0, str(lib))
    import omaweb.palette as palette  # noqa: PLC0415
    return palette


def current_colors() -> Path:
    return Path(os.environ.get("OMASTEAM_COLORS")
                or home() / ".local/state/omarchy/current/theme/colors.toml")


def theme_roles() -> tuple[dict[str, str], str]:
    palette = _omaweb()
    colors, _ = palette.read_colors(current_colors())
    mode = palette.theme_mode(colors)
    return palette.roles_for(colors, mode), mode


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
        subprocess.run([*git, "fetch", "-q", "--depth", "1", ADWAITA_REPO, ADWAITA_COMMIT], check=True)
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

def colors_css(roles: dict[str, str], mode: str, upstream: Path) -> str:
    """Adwaita's Catppuccin color theme with each color on the Omarchy theme's
    role. The accent goes on the theme's accent (OmaWeb's mauve slot)."""
    flavor = "latte" if mode == "light" else "mocha"
    inverse = {v: k for k, v in CATPPUCCIN[flavor].items()}
    css = (upstream / f"adwaita/colorthemes/catppuccin-{flavor}/catppuccin-{flavor}.css").read_text()
    out = []
    for line in css.splitlines():
        if "--adw-accent-bg-" in line:
            line = re.sub(r"#[0-9a-fA-F]{6}", roles["mauve"], line)
        else:
            line = re.sub(r"#[0-9a-fA-F]{6}\b",
                          lambda m: roles[inverse[m.group(0).lower()]] if m.group(0).lower() in inverse else m.group(0),
                          line)
        out.append(line)
    head = f"/* Adwaita colors from the Omarchy theme, read through Catppuccin {flavor.title()} */"
    return head + "\n" + "\n".join(out) + "\n" + (HERE / "theme/fixes.css").read_text()


def reader_export(dest: Path) -> bool:
    """OmaWeb's reader for Valve's pages: the patched Dark Reader and, per
    site, what OmaWeb would tell the browser. False when OmaWeb's engine
    data isn't there (the reader then stays off in Steam)."""
    _omaweb()
    from omaweb import host, reader, util  # noqa: PLC0415
    try:
        script, _ = reader.packed_script()
        idx = host.Index()
        idx.load()
        index = json.loads(util.index_path().read_text())
    except (OSError, ValueError):
        return False
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "darkreader.js").write_bytes(script)
    sites = {url: idx.reader_for(url) for url in VALVE_SITES}
    (dest / "reader.json").write_text(json.dumps({"theme": reader.theme(index), "sites": sites}))
    return True


def omaweb_caught_up(roles: dict[str, str], wait: float) -> bool:
    """OmaWeb rebuilds after a theme switch too, and Omarchy runs its hook
    after ours. Wait (up to `wait` seconds) until its index has the new roles."""
    _omaweb()
    from omaweb import util  # noqa: PLC0415
    index = util.index_path()
    end = time.monotonic() + wait
    while True:
        try:
            have = json.loads(index.read_text()).get("theme", {}).get("roles", {})
            if all(have.get(k) == v for k, v in roles.items()):
                return True
        except (OSError, ValueError):
            pass
        if time.monotonic() >= end:
            return False
        time.sleep(0.5)


def place_theme(upstream: Path) -> None:
    """The Millennium theme folder: Adwaita for Steam plus OmaSteam's color
    theme ("Omarchy", the default) and scripts."""
    dest = theme_dir()
    marker = dest / "omarchy/upstream"
    if not (marker.is_file() and marker.read_text().strip() == ADWAITA_COMMIT):
        if dest.exists():
            shutil.rmtree(dest)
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
        (dest / "skin.json").write_text(json.dumps(skin, indent=4))
        (dest / "omarchy").mkdir(exist_ok=True)
        marker.write_text(ADWAITA_COMMIT + "\n")
    for name in ("live.js", "web.js"):
        shutil.copy(HERE / "theme" / name, dest / "omarchy" / name)


def sync(*, wait: float = 0.0, fetch: bool = True) -> str:
    """Build for the current theme. Open Steam windows repaint by themselves."""
    roles, mode = theme_roles()
    if not fetch and not (cache_dir() / f"adwaita-{ADWAITA_COMMIT[:12]}/skin.json").is_file():
        return "omasteam: Adwaita isn't fetched yet; run omasteam sync"
    upstream = adwaita()
    place_theme(upstream)
    out = theme_dir() / "omarchy"
    css = colors_css(roles, mode, upstream)
    (out / "colors.css").write_text(css)
    if wait:
        omaweb_caught_up(roles, wait)
    web = reader_export(out / "web")
    if not web:
        shutil.rmtree(out / "web", ignore_errors=True)
    digest = hashlib.sha1(css.encode())
    if web:
        digest.update((out / "web/reader.json").read_bytes())
    (out / "stamp").write_text(digest.hexdigest()[:12])
    return f"omasteam: {mode} theme built" + ("" if web else " (Steam's web pages unthemed: OmaWeb's reader isn't set up)")


# --------------------------------------------------------------------------- Millennium

def _read_config() -> dict[str, Any]:
    try:
        return json.loads(millennium_config().read_text())
    except (OSError, ValueError):
        return {}


def activate() -> None:
    """Make OmaSteam Millennium's theme, remembering what was active."""
    cfg = _read_config()
    themes = cfg.setdefault("themes", {})
    state_dir().mkdir(parents=True, exist_ok=True)
    prev = state_dir() / "previous-theme"
    if themes.get("activeTheme") != THEME_ID and not prev.exists():
        prev.write_text(str(themes.get("activeTheme") or "default"))
    themes["activeTheme"] = THEME_ID
    themes.setdefault("conditions", {}).setdefault(THEME_ID, {})["Color theme"] = "Omarchy"
    millennium_config().parent.mkdir(parents=True, exist_ok=True)
    millennium_config().write_text(json.dumps(cfg, indent=4))


def deactivate() -> None:
    """Back to the theme active before OmaSteam, and the theme folder gone."""
    cfg = _read_config()
    prev = state_dir() / "previous-theme"
    before = prev.read_text().strip() if prev.is_file() else "default"
    if before == THEME_ID:
        before = "default"
    themes = cfg.get("themes", {})
    if themes.get("activeTheme") == THEME_ID:
        themes["activeTheme"] = before
        themes.get("conditions", {}).pop(THEME_ID, None)
        millennium_config().write_text(json.dumps(cfg, indent=4))
    prev.unlink(missing_ok=True)
    shutil.rmtree(theme_dir(), ignore_errors=True)


def status() -> str:
    lines = []
    lines.append("Millennium: " + ("installed" if shutil.which("millennium") or Path("/usr/lib/millennium").exists()
                                   or millennium_config().exists() else "not found"))
    lines.append("theme: " + ("built" if (theme_dir() / "omarchy/colors.css").is_file() else "not built"))
    lines.append("active: " + ("yes" if _read_config().get("themes", {}).get("activeTheme") == THEME_ID else "no"))
    lines.append("Steam's web pages: " + ("OmaWeb's reader" if (theme_dir() / "omarchy/web/reader.json").is_file() else "unthemed"))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "sync":
        print(sync(wait=float(os.environ.get("OMASTEAM_WAIT", "0")), fetch="--no-fetch" not in argv))
    elif cmd == "on":
        print(sync())
        activate()
        print("omasteam: on; restart Steam if it's open")
    elif cmd == "off":
        deactivate()
        print("omasteam: off; restart Steam if it's open")
    elif cmd == "status":
        print(status())
    else:
        print("usage: omasteam [status|sync|on|off]", file=sys.stderr)
        return 2
    return 0
