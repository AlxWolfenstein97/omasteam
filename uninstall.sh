#!/usr/bin/env bash
# OmaSteam uninstaller: Millennium goes back to the theme you had before, the
# theme folder, hook and cache go. Steam stays; Millennium goes only if this
# install added it.
set -uo pipefail

# --yes also drops the packages the install added (its ledger); without it, asks.
yes=0
for arg in "$@"; do case $arg in --yes|-y) yes=1 ;; esac; done

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$here/bin/oma-update-notice" --disarm io.github.alxwolfenstein97.omasteam >/dev/null 2>&1 || true
hook="$HOME/.config/omarchy/hooks/theme-set.d/omasteam"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omasteam"

mapfile -t pulled < <(grep -v '^[[:space:]]*$' "$state/pkgs-installed" 2>/dev/null | sort -u)
grep -qF 'omasteam:managed-hook' "$hook" 2>/dev/null && rm -f "$hook"
off=0; "$here/bin/omasteam" off && off=1
[[ $(readlink "$HOME/.local/bin/omasteam") == "$here/bin/omasteam" ]] && rm -f "$HOME/.local/bin/omasteam"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/omasteam"
mkdir -p "$state"
rm -f "$state/armed-theme-hook" "$state/pkgs-installed" "$state/theme"
# Once the old look is back, nothing here is needed; else keep what remembers it.
((off)) && find "$state" -mindepth 1 -delete 2>/dev/null
# Keeps the shell service from putting anything back until you install again.
touch "$state/uninstalled"
if ((off)); then
  echo "omasteam: removed; Millennium is back on your previous theme. Restart Steam if it's open."
else
  echo "omasteam: removed, but Steam's theme couldn't be put back (see above). Pick another theme in Millennium's settings." >&2
fi
if ((${#pulled[@]})); then
  if ((yes)); then
    omarchy pkg drop "${pulled[@]}"
  else
    printf 'omasteam: this install added %s. Remove it too? [y/N] ' "${pulled[*]}"
    read -r a || a=
    case $a in [yY]|[yY][eE][sS]) omarchy pkg drop "${pulled[@]}" ;; esac
  fi
fi
