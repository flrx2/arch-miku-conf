#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
YES=0
SKIP_PACKAGES=0
ENABLE_SYNC=0

usage() {
    cat <<'EOF'
Usage: ./install.sh [options]

Install this Arch Linux / Hyprland rice and its runtime dependencies.

Options:
  --yes            Skip confirmation prompts
  --skip-packages  Install configs only; do not call pacman
  --enable-sync    Enable the optional hourly Git commit and push timer
  -h, --help       Show this help
EOF
}

for arg in "$@"; do
    case "$arg" in
        --yes) YES=1 ;;
        --skip-packages) SKIP_PACKAGES=1 ;;
        --enable-sync) ENABLE_SYNC=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
    esac
done

if [[ $EUID -eq 0 ]]; then
    echo "Run this script as your normal user; it will use sudo for pacman." >&2
    exit 1
fi
if [[ "$ROOT" =~ [[:space:]] ]]; then
    echo "Move or clone this repository to a path without spaces (recommended: ~/dotfiles)." >&2
    exit 1
fi
if [[ ! -f /etc/os-release ]] || ! . /etc/os-release || [[ "${ID:-}" != arch ]]; then
    echo "This installer currently targets Arch Linux. Other distributions need a package mapping first." >&2
    exit 1
fi
if [[ "$(uname -m)" != x86_64 ]]; then
    echo "This package list targets Arch Linux x86_64." >&2
    exit 1
fi
if [[ ! -f "$ROOT/hypr/hyprland.lua" ]]; then
    echo "Run this from the root of the dotfiles repository." >&2
    exit 1
fi

CORE_PACKAGES=(
    hyprland waybar kitty thunar wofi rofi
    python python-pillow python-gobject gtk3 gtk4 gtk-layer-shell
    pipewire-pulse wireplumber playerctl bluez bluez-utils
    awww hyprpolkitagent hyprshot brightnessctl udiskie
    xdg-desktop-portal xdg-desktop-portal-hyprland xdg-desktop-portal-gtk
    networkmanager lm_sensors libnotify grim slurp jq fish
    ttf-jetbrains-mono-nerd ttf-iosevka-nerd
)
APP_PACKAGES=(firefox telegram-desktop discord steam obs-studio tauon-music-box)

if [[ $SKIP_PACKAGES -eq 0 ]]; then
    if ! command -v pacman >/dev/null 2>&1 || ! command -v sudo >/dev/null 2>&1; then
        echo "pacman and sudo are required for package installation." >&2
        exit 1
    fi
    echo "The installer will update Arch and install the required desktop packages."
    printf 'Required packages: %s\n' "${CORE_PACKAGES[*]}"
    if [[ $YES -eq 0 ]]; then
        read -r -p "Continue? [Y/n] " answer
        [[ -z "$answer" || "$answer" =~ ^[Yy]([Ee][Ss])?$ ]] || { echo "Cancelled."; exit 0; }
    fi
    if [[ $YES -eq 1 ]]; then
        sudo pacman -Syu --needed --noconfirm "${CORE_PACKAGES[@]}"
    else
        sudo pacman -Syu --needed "${CORE_PACKAGES[@]}"
    fi

    available_apps=()
    unavailable_apps=()
    for package in "${APP_PACKAGES[@]}"; do
        if pacman -Si "$package" >/dev/null 2>&1; then
            available_apps+=("$package")
        else
            unavailable_apps+=("$package")
        fi
    done
    if ((${#available_apps[@]})); then
        echo "Installing available app packages: ${available_apps[*]}"
        if [[ $YES -eq 1 ]]; then
            sudo pacman -S --needed --noconfirm "${available_apps[@]}"
        else
            sudo pacman -S --needed "${available_apps[@]}"
        fi
    fi
    if ((${#unavailable_apps[@]})); then
        echo "Skipped packages unavailable in enabled repositories: ${unavailable_apps[*]}"
    fi
    sudo systemctl enable --now bluetooth.service
fi

stamp="$(date +%Y%m%d-%H%M%S)"
install_rendered() {
    local source="$1" target="$2" mode temp
    if [[ ! -f "$source" ]]; then
        echo "Missing repository file: $source" >&2
        return 1
    fi
    mkdir -p -- "$(dirname -- "$target")"
    temp="$(mktemp)"
    python - "$source" "$temp" "$ROOT" <<'PY'
from pathlib import Path
import sys
source, target, root = map(Path, sys.argv[1:])
content = source.read_text(encoding="utf-8").replace("@DOTFILES_DIR@", str(root))
target.write_text(content, encoding="utf-8")
PY
    mode="$(stat -c '%a' "$source")"
    if [[ -f "$target" ]] && cmp -s -- "$temp" "$target"; then
        rm -f -- "$temp"
        return 0
    fi
    if [[ -e "$target" || -L "$target" ]]; then
        cp -a -- "$target" "$target.bak.$stamp"
        echo "Backed up $target -> $target.bak.$stamp"
    fi
    if [[ -L "$target" ]]; then
        rm -f -- "$target"
    fi
    install -m "$mode" -- "$temp" "$target"
    rm -f -- "$temp"
    echo "Installed $target"
}

install_rendered "$ROOT/hypr/hyprland.lua" "$CONFIG_HOME/hypr/hyprland.lua"
install_rendered "$ROOT/hypr/work.lua" "$CONFIG_HOME/hypr/work.lua"
install_rendered "$ROOT/hypr/scripts/work.sh" "$CONFIG_HOME/hypr/scripts/work.sh"
install_rendered "$ROOT/fastfetch/config.jsonc" "$CONFIG_HOME/fastfetch/config.jsonc"
install_rendered "$ROOT/kitty/kitty.conf" "$CONFIG_HOME/kitty/kitty.conf"
install_rendered "$ROOT/waybar/config.jsonc" "$CONFIG_HOME/waybar/config.jsonc"
install_rendered "$ROOT/waybar/style.css" "$CONFIG_HOME/waybar/style.css"
install_rendered "$ROOT/wofi/config" "$CONFIG_HOME/wofi/config"
install_rendered "$ROOT/wofi/style.css" "$CONFIG_HOME/wofi/style.css"
install_rendered "$ROOT/rofi/wifi.rasi" "$CONFIG_HOME/rofi/wifi.rasi"
install_rendered "$ROOT/rofi/rofi-wifi-menu/rofi-wifi-menu.sh" "$CONFIG_HOME/rofi/rofi-wifi-menu/rofi-wifi-menu.sh"
install_rendered "$ROOT/rofi/rofi-wifi-menu/README.md" "$CONFIG_HOME/rofi/rofi-wifi-menu/README.md"
install_rendered "$ROOT/fish/config.fish" "$CONFIG_HOME/fish/config.fish"

cursor_source="$ROOT/curcors/miku-cursor-linux"
cursor_target="$DATA_HOME/icons/miku-cursor-linux"
if [[ -d "$cursor_source" ]]; then
    mkdir -p -- "$DATA_HOME/icons"
    if [[ -e "$cursor_target" ]]; then
        cp -a -- "$cursor_target" "$cursor_target.bak.$stamp"
    fi
    rm -rf -- "$cursor_target"
    cp -a -- "$cursor_source" "$cursor_target"
    echo "Installed cursor theme to $cursor_target"
fi

python3 "$ROOT/theme-switcher/switcher.py" init
echo "Generated the initial wallpaper palette. It will be applied at the next Hyprland start."

if [[ $ENABLE_SYNC -eq 1 ]]; then
    install_rendered "$ROOT/systemd/dotfiles-sync.service" "$CONFIG_HOME/systemd/user/dotfiles-sync.service"
    install_rendered "$ROOT/systemd/dotfiles-sync.timer" "$CONFIG_HOME/systemd/user/dotfiles-sync.timer"
    systemctl --user daemon-reload
    systemctl --user enable --now dotfiles-sync.timer
    echo "Enabled the optional hourly Git sync. Make sure origin authentication is configured."
fi

echo
echo "Install complete. Select the Hyprland session at your login screen, then log in again."
echo "See README.md for first-login notes, optional app shortcuts, and hardware-specific setup."
