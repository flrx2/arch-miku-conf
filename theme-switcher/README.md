# Wallpaper & Theme Switcher

Lightweight GTK 4 picker and wallpaper palette generator for this Hyprland setup. `Super+Tab` opens the picker; `Super+Caps Lock` applies a random image without repeating the previous one. Images are read from the existing repository folder `walapper/`.

## Requirements

Python 3, Pillow, PyGObject with GTK 4, Hyprland, `awww`, Kitty, Waybar, Wofi and Rofi. On Arch, these are provided by `python-pillow`, `python-gobject`, `gtk4`, `hyprland`, and `awww`; the desktop applications are already part of the dotfiles setup. No package is installed by this project.

## Install

Keep this repository at its current location, then add the binds and `awww-daemon` startup from the integrated `hypr/hyprland.lua`. At login it restores the last selection (or starts with the first image). Start/reload Hyprland to use the integration. The switcher stores generated themes, thumbnails and current selection in the ignored `.wallpaper-theme/` directory at the repository root. The GTK picker needs a Wayland session.

## Add wallpapers and import Kitty themes

Put image files (`png`, `jpg`, `jpeg`, `webp`, `bmp`, `gif`) in the configured wallpaper folder. Unsupported or unreadable files are skipped. Use `python3 theme-switcher/switcher.py import-theme /path/to/theme.conf` to safely parse a Kitty color file. Imported schemes are saved as data under `.wallpaper-theme/themes/`; they are never executed. Name the scheme after an image's basename (without its extension) to use it for that image.

## What is where

- `switcher.py`: GTK picker, image palette extraction, Kitty parser and application.
- `config.json`: image folders and compact UI settings.
- `style.css`: picker appearance.
- `.wallpaper-theme/`: ignored runtime palettes, cached thumbnails and state.

Kitty colors are written as a generated include and the running Kitty reloads its config. The main foreground, selection text, cursor text, and every ANSI color are adjusted to at least 4.5:1 contrast against their background. Hyprland borders update through `hyprctl`. Waybar imports generated CSS and reloads style changes automatically. Rofi imports generated `.rasi` variables for the Wi-Fi menu. Wofi and the picker import the same generated GTK palette. Active config files are backed up before integration edits.

## Keep dotfiles in sync

`scripts/sync-dotfiles.sh` copies the active Hyprland, Waybar, Kitty, Wofi and Wi-Fi Rofi files from `~/.config` into this repository, then commits and pushes only that explicit allowlist to `origin`. Wallpapers and unrelated working-tree files are never staged. The job stops if anything was already staged by hand. Install the hourly user timer with:

```sh
mkdir -p ~/.config/systemd/user
ln -sf ~/dotfiles/systemd/dotfiles-sync.service ~/.config/systemd/user/dotfiles-sync.service
ln -sf ~/dotfiles/systemd/dotfiles-sync.timer ~/.config/systemd/user/dotfiles-sync.timer
systemctl --user daemon-reload
systemctl --user enable --now dotfiles-sync.timer
```

Run one sync immediately with `systemctl --user start dotfiles-sync.service`; check its result with `systemctl --user status dotfiles-sync.service` or `journalctl --user -u dotfiles-sync.service`. Git must have a working `origin` authentication setup for pushes to succeed.
