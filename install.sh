#!/usr/bin/env bash
#
# OmaSteam installer. Safe to re-run.
#   (no flags)  asks before Millennium and the theme-set hook
#   --yes       says yes to both
#   --quiet     the shell service at start: puts back a hook you said yes to,
#               installs nothing, asks nothing
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Update notice: asked in a terminal; --yes counts as yes; the quiet start-up
# only restores an earlier yes.
case " $* " in
  *" --quiet "*) "$here/bin/oma-update-notice" --restore io.github.alxwolfenstein97.omasteam >/dev/null 2>&1 || true ;;
  *" --yes "*|*" -y "*) "$here/bin/oma-update-notice" --arm io.github.alxwolfenstein97.omasteam || true ;;
  *) "$here/bin/oma-update-notice" --offer io.github.alxwolfenstein97.omasteam || true ;;
esac
quiet=0
yes=0
for arg in "$@"; do
  case $arg in
    --yes|-y) yes=1 ;;
    --quiet) quiet=1 ;;
  esac
done

note() { ((quiet)) || printf 'omasteam: %s\n' "$1"; }
warn() { printf 'omasteam: %s\n' "$1" >&2; }
ask() {
  ((yes)) && return 0
  printf 'omasteam: %s [Y/n] ' "$1"
  local a; read -r a || a=
  case ${a:-Y} in [nN]|[nN][oO]) return 1 ;; *) return 0 ;; esac
}

hooks="$HOME/.config/omarchy/hooks/theme-set.d"
hook="$hooks/omasteam"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omasteam"
omaweb="$HOME/.config/omarchy/plugins/io.github.alxwolfenstein97.omaweb"
mkdir -p "$state"
chmod 755 "$here/bin/omasteam" "$here/omarchy/theme-set-hook" "$here/install.sh" "$here/uninstall.sh" "$here/check.sh" 2>/dev/null || true

hook_is_ours() { [[ -f $hook ]] && grep -qF 'omasteam:managed-hook' "$hook"; }
place_hook() {
  mkdir -p "$hooks"
  if [[ -f $hook ]] && ! hook_is_ours; then
    mv -f "$hook" "$hook.bak-$(date +%s)"
    warn "moved someone else's theme-set.d/omasteam aside"
  fi
  install -m 755 "$here/omarchy/theme-set-hook" "$hook"
}

# The shell service: only what you already said yes to.
if ((quiet)); then
  [[ -f $state/uninstalled ]] && exit 0
  [[ -f $state/armed-theme-hook ]] && place_hook
  # After an update, build once with the new version. In the background.
  setsid nice -n 10 "$here/bin/omasteam" refresh >/dev/null 2>&1 </dev/null &
  exit 0
fi
rm -f "$state/uninstalled"

if ! command -v steam >/dev/null 2>&1; then
  warn "Steam isn't installed. Install it from the Omarchy menu (Install > Gaming > Steam), start it once, then run this again."
  exit 1
fi
[[ -f $omaweb/lib/omaweb/reader.py ]] ||
  note "without OmaWeb, Steam's store and community pages keep Valve's colors; the rest of Steam is themed"
if ! pacman -Q millennium >/dev/null 2>&1; then
  if ask "Steam themes need Millennium (from the AUR). Install it now?"; then
    omarchy pkg aur add millennium
    # The ledger: uninstall offers to drop only what this install added.
    printf '%s\n' millennium >>"$state/pkgs-installed"
  else
    warn "no Millennium, no theme. Run this again when you want it."
    exit 1
  fi
fi

if hook_is_ours || [[ -f $state/armed-theme-hook ]] || ask "Repaint Steam on every theme switch (a theme-set hook)?"; then
  touch "$state/armed-theme-hook"
  place_hook
else
  rm -f "$state/armed-theme-hook"
fi

# The command, on PATH like the rest of the family's.
mkdir -p "$HOME/.local/bin"
if [[ ! -e $HOME/.local/bin/omasteam || $(readlink "$HOME/.local/bin/omasteam") == "$here/bin/omasteam" ]]; then
  ln -sfn "$here/bin/omasteam" "$HOME/.local/bin/omasteam"
fi

note "fetching Adwaita for Steam and building your theme"
"$here/bin/omasteam" on
pgrep -x steam >/dev/null 2>&1 && note "restart Steam to load it; after that, theme switches repaint it live"
exit 0
