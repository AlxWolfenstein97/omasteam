#!/usr/bin/env bash
# Self-check for OmaSteam. Builds into a throwaway Steam folder; never touches
# your real Steam or Millennium settings. Needs the network once, for Adwaita
# for Steam. With OmaWeb (OMASTEAM_OMAWEB_LIB, or the installed plugin) it
# also checks the recipe copy and the reader export.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail=0
pass() { printf 'ok   %s\n' "$1"; }
bad()  { printf 'FAIL %s\n' "$1"; fail=1; }

[[ -x $here/bin/omasteam ]] && pass "omasteam is executable" || bad "omasteam not executable"
python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$here/manifest.json" && pass "manifest parses" || bad "manifest.json"
grep -qF 'omasteam:managed-hook' "$here/omarchy/theme-set-hook" && pass "hook carries its marker" || bad "hook marker"
bash -n "$here/install.sh" "$here/uninstall.sh" "$here/omarchy/theme-set-hook" && pass "shell scripts parse" || bad "shell syntax"
if command -v node >/dev/null 2>&1; then
  for f in "$here"/theme/*.js; do node --check "$f" || bad "syntax: ${f##*/}"; done
  pass "theme scripts parse"
  node "$here/tests/load-limits.mjs" "$here/theme/web.js" || bad "download limits"
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export XDG_CONFIG_HOME="$tmp/config" XDG_STATE_HOME="$tmp/state" OMASTEAM_STEAM_DIR="$tmp/steam"
export XDG_CACHE_HOME="${OMASTEAM_TEST_CACHE:-$tmp/cache}"

python3 - "$here" <<'PY' || fail=1
import json, os, re, sys
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here / "lib"))
import omasteam as o

bad = []
def check(ok, name):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad.append(name)

upstream = o.adwaita()
check((upstream / "skin.json").is_file(), "Adwaita for Steam at the pinned commit")

# Parity: given Catppuccin's own roles, the mapping gives back Adwaita's own
# Catppuccin color themes line for line, with the accent on the theme's
# accent. (How close OmaWeb's roles for a stock theme come to Catppuccin's is
# OmaWeb's test.)
palette = o.roles
lib = o.omaweb_lib()
if (lib / "omaweb/roles.py").is_file():
    check((lib / "omaweb/roles.py").read_bytes() == (here / "lib/roles.py").read_bytes(),
          "lib/roles.py is an exact copy of OmaWeb's color recipe")
else:
    print("skip recipe copy check: no OmaWeb here")
for flavor in ("mocha", "latte"):
    colors, _ = palette.read_colors(here / f"tests/reference/themes/{flavor}/colors.toml")
    mode = palette.theme_mode(colors)
    roles = {**o.roles.CATPPUCCIN[flavor], "mauve": palette.roles_for(colors, mode)["mauve"]}
    ours = o.colors_css(roles, mode, upstream).splitlines()[1:]
    theirs = (upstream / f"adwaita/colorthemes/catppuccin-{flavor}/catppuccin-{flavor}.css").read_text().splitlines()
    # The family puts the theme's accent in Catppuccin's mauve role.
    mauve = o.roles.CATPPUCCIN[flavor]["mauve"]
    same = all(a == re.sub(mauve, roles["mauve"], b, flags=re.I) for a, b in zip(ours, theirs) if "--adw-accent-bg-" not in b)
    check(same, f"Catppuccin {flavor} matches Adwaita's catppuccin-{flavor} outside the accent")
    accent = {m.lower() for line in ours[:len(theirs)] if "--adw-accent-bg-" in line for m in re.findall(r"#[0-9a-fA-F]{6}", line)}
    check(accent == {roles["mauve"].lower()}, f"Catppuccin {flavor} accent is the theme's accent")

# A loud custom theme: every Catppuccin color is replaced, none left behind.
loud = {"accent": "#FF3D9A", "background": "#0B0618", "foreground": "#F2E8FF", "color0": "#070412",
        "color1": "#FF3355", "color2": "#3DFF9A", "color3": "#FFD400", "color4": "#5B7CFF",
        "color5": "#FF3D9A", "color6": "#00E8FF", "color7": "#F2E8FF", "color8": "#5A4A78"}
roles = palette.roles_for(loud, "dark")
css = o.colors_css(roles, "dark", upstream)
left = set(re.findall(r"#[0-9a-f]{6}", css.split("/* Secondary text")[0].lower())) & set(o.roles.CATPPUCCIN["mocha"].values())
left -= {v.lower() for v in roles.values()}
check(not left, "a custom theme leaves no Catppuccin color behind")

# The Millennium theme folder and the switch on and off.
os.environ["OMASTEAM_COLORS"] = str(here / "tests/reference/themes/mocha/colors.toml")
cfg = o.millennium_config()
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(json.dumps({"general": {"injectCSS": True}, "themes": {"activeTheme": "SomethingElse", "conditions": {"SomethingElse": {"x": "y"}}}}))
o.sync()
skin = json.loads((o.theme_dir() / "skin.json").read_text())
check(skin["Conditions"]["Color theme"]["default"] == "Omarchy", "skin.json defaults to the Omarchy color theme")
check(skin["Conditions"]["Accent color"]["default"] == "Theme default",
      "skin.json defaults to the theme's accent, not Steam's black system one")
check((o.theme_dir() / "omarchy/stamp").is_file() and (o.theme_dir() / "omarchy/live.js").is_file(), "colors, scripts and stamp in place")
stamp = (o.theme_dir() / "omarchy/stamp").read_text()
os.environ["OMASTEAM_COLORS"] = str(here / "tests/reference/themes/latte/colors.toml")
o.sync()
check((o.theme_dir() / "omarchy/stamp").read_text() != stamp, "a theme switch moves the stamp (live repaint)")
# Pinning: Steam stays on a theme of its own; auto follows the desktop again.
# The reference themes stand in for installed ones; the desktop is on Latte.
os.environ["OMARCHY_PATH"] = str(here / "tests/reference")
os.environ["HOME"] = str(Path(os.environ["XDG_STATE_HOME"]).parent / "pyhome")
desk = Path(os.environ["HOME"]) / ".local/state/omarchy/current"
desk.mkdir(parents=True)
(desk / "theme.name").write_text("latte\n")
o.theme_command(["use", "mocha"])
check(o.pinned() == "mocha" and "#1e1e2e" in (o.theme_dir() / "omarchy/colors.css").read_text(),
      "theme use: Steam pinned to another theme")
o.theme_command(["use", "latte"])
check(o.pinned() == "auto", "theme use with the desktop's own theme follows the desktop")
o.theme_command(["auto"])
check(o.pinned() == "auto" and "#eff1f5" in (o.theme_dir() / "omarchy/colors.css").read_text(),
      "theme auto: back to the desktop's theme")
check(o.theme_command(["use", "../etc"]) == 1, "theme use refuses a name that isn't an installed theme")
# Without OmaWeb, Steam is themed and its web pages keep Valve's colors.
os.environ["OMASTEAM_OMAWEB_LIB"] = "/nonexistent"
o.sync()
check((o.theme_dir() / "omarchy/colors.css").is_file() and not (o.theme_dir() / "omarchy/web").exists(),
      "without OmaWeb: Steam themed, its web pages left alone")
o.activate()
c = json.loads(cfg.read_text())
check(c["themes"]["activeTheme"] == "omasteam" and c["themes"]["conditions"]["omasteam"]["Color theme"] == "Omarchy"
      and c["themes"]["conditions"]["omasteam"]["Accent color"] == "Theme default"
      and "activeTheme" not in c and c["general"] == {"injectCSS": True}, "on: Millennium uses OmaSteam, other settings kept")
o.activate()
o.deactivate()
c = json.loads(cfg.read_text())
check(c["themes"]["activeTheme"] == "SomethingElse" and c["themes"]["conditions"] == {"SomethingElse": {"x": "y"}}, "off: the earlier theme is back")
check(not o.theme_dir().exists(), "off: theme folder removed")

# Settings that can't be read are never written over.
def refuses(f):
    try:
        f()
    except SystemExit:
        return True
    return False
good = cfg.read_text()
for broken in ('{"general": {"injectCSS": true}, "themes": {', "[]", '{"themes": []}'):
    cfg.write_text(broken)
    check(refuses(o.activate) and refuses(o.deactivate) and cfg.read_text() == broken, f"damaged Millennium settings left alone: {broken[:14]}")
cfg.write_text(good); cfg.chmod(0o600)
link = cfg.with_name("real.json"); cfg.rename(link); cfg.symlink_to(link)
o.activate()
check(cfg.is_symlink() and link.stat().st_mode & 0o777 == 0o600 and json.loads(link.read_text())["themes"]["activeTheme"] == "omasteam",
      "settings written in one step, link and permissions kept")
o.deactivate()
# A theme folder of that name that OmaSteam didn't make.
o.theme_dir().mkdir(parents=True)
(o.theme_dir() / "skin.json").write_text('{"name": "Mine"}')
o.deactivate()
check(refuses(o.sync) and (o.theme_dir() / "skin.json").read_text() == '{"name": "Mine"}', "someone else's omasteam theme folder is left alone")
import shutil
shutil.rmtree(o.theme_dir())
o.sync()
check(o.theme_is_ours() and not o.theme_dir().with_name(".omasteam.new").exists(), "the theme folder is swapped in whole")
o.deactivate()

check(o.main(["off"]) == 0 and not o.theme_dir().exists(), "off: gone")
o.sync(fetch=False); o.refresh(); o.theme_command(["use", "mocha"])
check(not o.theme_dir().exists() and "off (" in o.status(), "off stays off through theme switches, updates and picks")
o.theme_command(["auto"]); o.main(["on"])
check((o.theme_dir() / "omarchy/colors.css").is_file() and not o.is_off(), "on: back again")
web = o.theme_dir() / "omarchy/web.js"
web.write_text("old")
check(o.refresh() == "" and web.read_text() == "old", "the shell's start builds nothing without an update")
(o.state_dir() / "built").write_text("0.0.1")
o.refresh()
check(web.read_text() != "old" and (o.state_dir() / "built").read_text().strip() == o.version(), "after an update it builds once")
o.main(["off"]); (o.state_dir() / "off").unlink()

# Only Valve's own sites, and never checkout.
check(all("steampowered.com" in u or "steamcommunity.com" in u or "steamgames.com" in u for u in o.VALVE_SITES)
      and not any("checkout" in u for u in o.VALVE_SITES), "the reader only goes to Valve's pages, not checkout")
sys.exit(1 if bad else 0)
PY

# The shell service puts back only a hook you said yes to.
export HOME="$tmp/home"
mkdir -p "$HOME"
bash "$here/install.sh" --quiet
[[ ! -e $HOME/.config/omarchy/hooks/theme-set.d/omasteam ]] && pass "quiet install writes no hook unasked" || bad "quiet install wrote a hook"
mkdir -p "$XDG_STATE_HOME/omarchy/omasteam" && touch "$XDG_STATE_HOME/omarchy/omasteam/armed-theme-hook"
bash "$here/install.sh" --quiet
grep -qF 'omasteam:managed-hook' "$HOME/.config/omarchy/hooks/theme-set.d/omasteam" && pass "quiet install restores an armed hook" || bad "armed hook not restored"

# Uninstall leaves only the empty file the README names.
echo tokyo-night >"$XDG_STATE_HOME/omarchy/omasteam/theme"; echo log >"$XDG_STATE_HOME/omarchy/omasteam/last.log"
[[ $XDG_STATE_HOME == "$tmp"/* ]] && bash "$here/uninstall.sh" >/dev/null 2>&1 </dev/null || true
left=$(cd "$XDG_STATE_HOME/omarchy/omasteam" && find . -mindepth 1)
[[ $left == ./uninstalled ]] && pass "uninstall leaves only its one note" || bad "uninstall left: $left"
[[ ! -e $HOME/.config/omarchy/hooks/theme-set.d/omasteam ]] && pass "uninstall removes the hook" || bad "uninstall left the hook"

exit $fail
