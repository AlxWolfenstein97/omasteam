# OmaSteam

**Steam keeps Valve's blue in every Omarchy theme. OmaSteam paints it in your
theme instead: the library, the friends list, settings, and the store and
community pages inside Steam. Switch themes and Steam repaints while it's
open.**

Catppuccin-inspired: Steam's look comes from [Adwaita for
Steam](https://github.com/tkashkin/Adwaita-for-Steam), colored the way its own
Catppuccin themes are, and it works with every Omarchy theme.

## Install

You need two things first:

- **Steam.** Install it from the Omarchy menu: **Install > Gaming > Steam**,
  and start it once. The [Omarchy manual's gaming
  page](https://learn.omacom.io/2/the-omarchy-manual) has the rest.
- **[OmaWeb](https://github.com/AlxWolfenstein97/omaweb).** OmaSteam takes its
  colors from OmaWeb, and Steam's store and community pages get OmaWeb's
  reader.

Then add OmaSteam by pasting this into a terminal:

```bash
omarchy plugin add https://github.com/AlxWolfenstein97/omasteam.git --enable
~/.config/omarchy/plugins/io.github.alxwolfenstein97.omasteam/install.sh
```

The second line asks before it installs
[Millennium](https://steambrew.app) (the Steam theme loader, from the AUR) and
before it keeps Steam in step with theme switches. Add `--yes` to answer yes
to both. Restart Steam once afterwards.

## Use it

- **Switch themes as usual.** An open Steam repaints within a few seconds,
  and so do the store, community and support pages inside it.
- **Light themes work too.** Catppuccin Latte and the other light themes get
  Adwaita's light look.
- **Steam's own pages only.** Inside Steam, the store, community, support and
  Steamworks pages are themed. Other websites you open inside Steam keep their
  own colors (see [Good to know](#good-to-know)).

## Customizing

Millennium's own settings (in Steam's settings, under Millennium) still work: OmaSteam
is a color theme named "Omarchy" inside Adwaita, so Adwaita's other options
(window controls, corners, fonts, the game page layout) are yours to change.
Picking another color theme there turns OmaSteam's colors off until you pick
"Omarchy" again.

## Turn off or remove

```bash
omasteam off       # Millennium goes back to the theme you had before
omasteam on        # and back again
~/.config/omarchy/plugins/io.github.alxwolfenstein97.omasteam/uninstall.sh
omarchy plugin remove io.github.alxwolfenstein97.omasteam
```

Restart Steam after either. Uninstalling leaves Millennium installed; remove
it with `omarchy pkg drop millennium` if you're done with Steam themes.

## Good to know

- **Why not a Steam theme file, like other apps?** Steam has no color
  settings. Its whole window is a web page drawn by a built-in browser, so the
  only way to recolor it is CSS laid over that page, which is what Millennium
  loads. OmaSteam only sets colors, never sizes or positions.
- **When Steam updates and something looks off,** it's usually Valve renaming
  the parts the CSS points at. Those spots fall back to Steam's own colors;
  nothing moves or disappears. Adwaita for Steam follows Valve's changes, and
  OmaSteam moves to its newer versions once they pass OmaSteam's checks.
- **Other websites stay as they are inside Steam.** Millennium only lets a
  theme's scripts into Valve's own sites, and keeps them off payment pages.
  Theming every other site too would mean running all of OmaWeb inside Steam,
  and the video servers YouTube uses are closed to scripts anyway. Open those
  sites in your browser, where OmaWeb themes them.
- **Fixes travel.** A fix that OmaWeb gets for Steam's store or community
  pages reaches Steam with the next theme switch or `omasteam sync`.

## More from the family

- [OmaWeb](https://github.com/AlxWolfenstein97/omaweb): every website in
  your theme. OmaSteam uses its colors and its reader.
- [OmaChat](https://github.com/AlxWolfenstein97/omachat): Discord in your
  theme, in the web app and in desktop clients.
- [Chroma](https://github.com/AlxWolfenstein97/chroma): GTK and Qt apps.
- [OmaOffice](https://github.com/AlxWolfenstein97/omaoffice): LibreOffice.

<details>
<summary><b>How it works</b> (for marketplace review)</summary>

**What it writes**

- `~/.local/share/Steam/millennium/themes/omasteam/`: Adwaita for Steam with
  an extra "Omarchy" color theme (`omarchy/colors.css`), two scripts
  (`omarchy/live.js`, `omarchy/web.js`), and OmaWeb's reader for Steam's web
  pages (`omarchy/web/`).
- `~/.config/millennium/config.json`: the active theme set to OmaSteam,
  "Color theme" set to "Omarchy". The theme you had before is remembered in
  `~/.local/state/omarchy/omasteam/` and restored by `omasteam off`.
- `~/.config/omarchy/hooks/theme-set.d/omasteam`, if you said yes: rebuilds
  on every theme switch. A file of that name that isn't OmaSteam's is moved
  aside, not overwritten.
- `~/.cache/omasteam/`: Adwaita for Steam at the commit OmaSteam was checked
  against, fetched with git, which checks the commit.

**Colors.** Adwaita ships Catppuccin Mocha and Latte color themes. OmaSteam
takes the one matching your theme's mode and swaps each Catppuccin color for
the same role in your theme, as OmaWeb maps them. The theme's accent takes
Catppuccin's mauve role, as across the family. A few parts Adwaita leaves in
Steam's own grays are put on the same roles (`theme/fixes.css`).

**Live repaint.** Each build writes a stamp. The color theme's script checks
the stamp every two seconds in every Steam window, through Millennium's local
file server, and swaps in the new colors when it moves.

**Steam's web pages.** In Valve's own pages the same script loads OmaWeb's
patched Dark Reader with the settings OmaWeb gives those sites in the browser.
Dark Reader reads each page's stylesheets, and Valve keeps them on another
server, where a page may not read them. In the browser, OmaWeb's extension
fetches them; inside Steam, Millennium's DevTools connection loads them for
the page, the way DevTools would.

**Theme switches.** Omarchy runs theme-set hooks in name order, so OmaSteam's
runs before OmaWeb's. It builds in the background and waits (up to 30
seconds) for OmaWeb to finish, so both use the same theme.

**Commands**

```
omasteam status    what's installed, built and active
omasteam sync      rebuild for the current theme
omasteam on|off    make OmaSteam Millennium's theme, or put the old one back
```

**Checks.** `check.sh` builds into a throwaway folder: Catppuccin's own roles
must give back Adwaita's Catppuccin themes line for line (the accent on mauve),
a custom theme must leave no Catppuccin color behind, on and off must restore
Millennium's earlier theme, and the shell service must not add a hook you
didn't agree to. It runs on every push and weekly on GitHub.

**Credits.** [Adwaita for Steam](https://github.com/tkashkin/Adwaita-for-Steam)
by Anatoliy Kashkin and contributors (MIT), [Millennium](https://steambrew.app),
[Catppuccin's palette](https://github.com/catppuccin/palette) (MIT), and
[Dark Reader](https://github.com/darkreader/darkreader) (MIT) by way of
OmaWeb.

</details>

## License

MIT
