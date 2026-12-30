# Wallpaper and Theme Switcher

Theme Switcher is the shared color engine for Arch Miku Conf. It picks wallpapers from `walapper/`, extracts a readable palette, and applies it to Kitty, Waybar, Wofi, Rofi, Hyprland borders, and RiceKit.

## Shortcuts

- **Super + Tab:** open the wallpaper picker.
- **Super + Caps Lock:** apply a random wallpaper without repeating the last one when another image is available.

## First run

`./install.sh` installs the runtime dependencies and creates an initial palette without needing an active Wayland session. On the next Hyprland login, the switcher restores the saved wallpaper or uses the first supported image.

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
