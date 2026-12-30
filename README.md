# OmaSteam

**Steam keeps Valve's blue in every Omarchy theme. OmaSteam paints it in your
theme instead: the library, the friends list, settings and, with OmaWeb, the
store and community pages inside Steam. Switch themes and Steam repaints while
it's open.**

Catppuccin-inspired: Steam's look comes from [Adwaita for
Steam](https://github.com/tkashkin/Adwaita-for-Steam), colored the way its own
Catppuccin themes are, and it works with every Omarchy theme.

![Steam's settings on Hackerman with OmaSteam: Hackerman's background, its green on the switches and links](preview.png)

## Install

You need Steam first. Install it from the Omarchy menu: **Install > Gaming >
Steam**, and start it once. The [Omarchy
manual](https://learn.omacom.io/2/the-omarchy-manual) has the rest of
gaming on Omarchy.

Have [OmaWeb](https://github.com/AlxWolfenstein97/omaweb) too? Then Steam's
store, community and support pages are themed as well. Without it, the rest
of Steam still is.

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
- **Steam's own pages,** with OmaWeb installed. Inside Steam, the store,
  community, support and Steamworks pages are themed. Other websites you open
  inside Steam keep their own colors (see [Good to know](#good-to-know)).
- **Mix themes.** Give Steam a different theme than your desktop (your
  favorite game's theme, say), like the other Oma plugins:

  ```bash
  omasteam theme use tokyo-night    # Steam stays Tokyo Night
  omasteam theme auto               # follow the desktop again
  ```

  Using your desktop's own theme follows the desktop again too.

## Customizing

Millennium's own settings (in Steam's settings, under Millennium) still work: OmaSteam
is a color theme named "Omarchy" inside Adwaita, so Adwaita's other options
(window controls, corners, fonts, the game page layout) are yours to change.
Picking another color theme there turns OmaSteam's colors off until you pick
"Omarchy" again.

## Turn it off or remove it

```bash
omasteam off       # Millennium goes back to the theme you had before
omasteam on        # and back again
~/.config/omarchy/plugins/io.github.alxwolfenstein97.omasteam/uninstall.sh
omarchy plugin remove io.github.alxwolfenstein97.omasteam
```

Restart Steam after either. Off stays off, through theme switches and updates,
until `omasteam on`. If OmaSteam's install added Millennium, the
uninstaller asks whether to remove it too (`--yes` removes it without asking).

## Good to know

- **Updating:** `omarchy update` doesn't update plugins; `omarchy plugin
  update` does. So none slips by, the end of `omarchy update` tells you
  (in the terminal and as a notification) when OmaSteam or my other plugins
  have a newer version. It only looks, from a post-update hook at
  `~/.config/omarchy/hooks/post-update.d/io.github.alxwolfenstein97.omasteam-update-notice`.
  `install.sh` asks first (`--yes` counts as yes); the quiet start-up never
  turns it on by itself, and it leaves alone any hook of that name it didn't
  write.
  Adwaita for Steam comes with OmaSteam at a version its checks passed, so
  it moves when you update OmaSteam.
  After updating there's nothing to run: at your next login OmaSteam rebuilds
  your theme once with the new version.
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

## Siblings

Same idea for other parts of the desktop, one plugin each:
[Chroma](https://github.com/AlxWolfenstein97/chroma) (GTK apps, matched to
Qt), [OmaBoot](https://github.com/AlxWolfenstein97/omaboot) (the Limine boot
menu), [OmaVT](https://github.com/AlxWolfenstein97/omavt) (the text console),
[OmaOBS](https://github.com/AlxWolfenstein97/omaobs) (OBS Studio),
[OmaOffice](https://github.com/AlxWolfenstein97/omaoffice) (LibreOffice),
[OmaHud](https://github.com/AlxWolfenstein97/omahud) (MangoHud),
[OmaCursor](https://github.com/AlxWolfenstein97/omacursor) (the mouse
pointer), [OmaWeb](https://github.com/AlxWolfenstein97/omaweb) (websites) and
[OmaChat](https://github.com/AlxWolfenstein97/omachat) (Discord).
[OmaMenu](https://github.com/AlxWolfenstein97/omamenu) makes long names in the
Omarchy menu scroll. None of them needs another. [Chroma's
README](https://github.com/AlxWolfenstein97/chroma#why-these-plugins-exist-no-reason-left-for-gray)
tells the longer story.

<details>
<summary><strong>How it works</strong> (for the curious)</summary>

**Not in Omarchy's plugin marketplace,** so it hasn't passed a review there. The
marketplace's own public security scanner, run on OmaSteam 1.1.9 on 2026-12-31,
had no findings; as for any plugin with an installer, it asks for a person to
read the code too. What there is to read is below.

**What it writes**

- `~/.local/share/Steam/millennium/themes/omasteam/`: Adwaita for Steam with
  an extra "Omarchy" color theme (`omarchy/colors.css`), two scripts
  (`omarchy/live.js`, `omarchy/web.js`), and OmaWeb's reader for Steam's web
  pages (`omarchy/web/`).
- `~/.config/millennium/config.json`: the active theme set to OmaSteam,
  "Color theme" set to "Omarchy". The theme you had before is remembered in
  `~/.local/state/omarchy/omasteam/` and restored by `omasteam off`; a pin
  from `omasteam theme use` is kept there too, with whether it's off, the
  version last built and the hook's last output.
- `~/.config/omarchy/hooks/theme-set.d/omasteam`, if you said yes: rebuilds
  on every theme switch. A file of that name that isn't OmaSteam's is moved
  aside, not overwritten.
- `~/.cache/omasteam/`: Adwaita for Steam at the commit OmaSteam was checked
  against, fetched with git, which checks the commit.
- `~/.local/bin/omasteam`: a link to the command, so the ones below work as
  written.

`uninstall.sh` takes all of this back out, except for one empty file,
`~/.local/state/omarchy/omasteam/uninstalled`. It tells the quiet start-up not to
set anything up again; the next install deletes it.

**Colors.** Adwaita ships Catppuccin Mocha and Latte color themes. OmaSteam
takes the one matching your theme's mode and swaps each Catppuccin color for
the same role in your theme. The roles come from the family's color recipe,
`lib/roles.py`: an exact copy of OmaWeb's, which the checks compare, so
OmaSteam works alone and still matches OmaWeb. Colors your theme file names
map straight across; a Catppuccin theme fills the rest with Catppuccin's own
shades, any other theme with blends of its colors. The theme's accent takes
Catppuccin's mauve role, as across the family. A few parts Adwaita leaves in
Steam's own grays are put on the same roles (`theme/fixes.css`).

**Live repaint.** Each build writes a stamp. The color theme's script checks
the stamp every two seconds in every Steam window, through Millennium's local
file server, and swaps in the new colors when it moves.

**Steam's web pages,** with OmaWeb. In Valve's own pages the same script
loads OmaWeb's patched Dark Reader, in Steam's colors (a pinned theme too),
with the fixes and settings OmaWeb gives those sites in the browser.
Dark Reader reads each page's stylesheets, and Valve keeps them on another
server, where a page may not read them. In the browser, OmaWeb's extension
fetches them; inside Steam, Millennium's DevTools connection loads them for
the page, the way DevTools would: https only, up to 5 MiB and 15 seconds a
file, 6 at once.

**Theme switches.** The hook builds in the background, so the switch itself
doesn't wait. A pinned theme stays as it is.

**Commands**

```
omasteam status          what's installed, built and active
omasteam sync            rebuild for the current theme
omasteam theme show      the theme Steam uses
omasteam theme list      installed themes
omasteam theme use <t>   pin Steam to a theme
omasteam theme auto      follow the desktop again
omasteam on|off          make OmaSteam Millennium's theme, or put the old one back
```

**Checks.** `check.sh` builds into a throwaway folder: Catppuccin's own roles
must give back Adwaita's Catppuccin themes line for line (the accent on mauve),
a custom theme must leave no Catppuccin color behind, `lib/roles.py` must
match OmaWeb's byte for byte, pinning and following the desktop must work,
Steam must be themed without OmaWeb, on and off must restore Millennium's
earlier theme, and the shell service must not add a hook you didn't agree to. It runs on every push and weekly on GitHub. The weekly run
also tries Adwaita for Steam's newest commit when it's past the pin, so a
change there shows up before the pin moves.

**Credits.** [Adwaita for Steam](https://github.com/tkashkin/Adwaita-for-Steam)
by Anatoliy Kashkin and contributors (MIT), [Millennium](https://steambrew.app),
[Catppuccin's palette](https://github.com/catppuccin/palette) (MIT), and
[Dark Reader](https://github.com/darkreader/darkreader) (MIT) by way of
OmaWeb.

</details>

## License

MIT
