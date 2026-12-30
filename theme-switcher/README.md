# Wallpaper and Theme Switcher

Theme Switcher is the shared color engine for Arch Miku Conf. It picks wallpapers from `walapper/`, extracts a readable palette, and applies it to Kitty, Waybar, Wofi, Rofi, Tauon, Firefox, Telegram Desktop, Hyprland borders, RiceKit, and Fastfetch. Fastfetch's logo follows the active wallpaper: Arch uses its built-in ASCII logo, `mi` uses a centered filled ASCII heart, and Hollow Knight, Isaac, One Piece, and Silksong use ASCII conversions of the supplied art. The supplied pixel-art files in `fastfetch/logos/` are used for Miku and Psyho wallpapers. The Miku art is recolored using the wallpaper accent. Interactive Fish shells register for a Fastfetch refresh signal; an idle prompt redraws immediately, and a busy command waits until the shell returns to its prompt. Firefox and Telegram keep dark surfaces while using the wallpaper's accent color.

## Shortcuts

- **Super + Tab:** open the wallpaper picker.
- **Super + Caps Lock:** apply a random wallpaper without repeating the last one when another image is available.

## First run

`./install.sh` installs the runtime dependencies, creates an initial palette and selects the generated `Arch Miku Dynamic` Tauon theme without needing an active Wayland session. On the next Hyprland login, the switcher restores the saved wallpaper or uses the first supported image, updates the app themes, then starts Tauon. Later wallpaper changes reload Tauon and rewrite the Firefox and Telegram theme files.

Firefox uses a generated `userChrome.css` block in its default profile and prefers dark website styles. Restart Firefox after the first setup; later palettes are picked up the next time Firefox starts. Telegram's generated theme is at `~/.config/arch-miku/telegram/Arch Miku Dynamic.tdesktop-theme`. In Telegram, import it once with **Settings → Chat Settings → Choose from file**. Telegram reloads a theme selected this way on launch, so later wallpaper palette changes are picked up when Telegram starts.

## Wallpapers and Kitty themes

Add PNG, JPG, JPEG, WebP, BMP, or GIF files to `walapper/`. Unsupported and unreadable files are skipped. A Kitty color file can be imported as safe color data:

```sh
python3 theme-switcher/switcher.py import-theme /path/to/theme.conf
```

The generated palette, thumbnails, cached extracted themes, and selected wallpaper live under the ignored `.wallpaper-theme/` directory. The runtime palette is generated from wallpaper colors and enforces readable foreground contrast.

## Files

- `switcher.py`: GTK 4 picker, palette generation, and theme application.
- `config.json`: wallpaper folder and picker settings.
- `style.css`: picker styling.
- `.wallpaper-theme/`: generated runtime data; safe to remove and regenerate.
