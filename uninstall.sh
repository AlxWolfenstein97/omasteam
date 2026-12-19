#!/usr/bin/env bash
# OmaSteam uninstaller: Millennium goes back to the theme you had before, the
# theme folder, hook and cache go. Millennium and Steam stay.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
hook="$HOME/.config/omarchy/hooks/theme-set.d/omasteam"
state="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/omasteam"

grep -qF 'omasteam:managed-hook' "$hook" 2>/dev/null && rm -f "$hook"
"$here/bin/omasteam" off 2>/dev/null || true
[[ $(readlink "$HOME/.local/bin/omasteam") == "$here/bin/omasteam" ]] && rm -f "$HOME/.local/bin/omasteam"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/omasteam"
mkdir -p "$state"
rm -f "$state/armed-theme-hook"
# Keeps the shell service from putting anything back until you install again.
touch "$state/uninstalled"
echo "omasteam: removed; Millennium is back on your previous theme. Restart Steam if it's open."
echo "omasteam: Millennium itself stays; remove it with: omarchy pkg drop millennium"
