#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp}"
LOCK_FILE="$RUNTIME_DIR/dotfiles-sync-${UID}.lock"

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    echo "dotfiles sync is already running"
    exit 0
fi

copy_config() {
    local source="$1" target="$ROOT/$2" temporary
    if [[ ! -f "$source" ]]; then
        echo "Missing active config: $source" >&2
        return 1
    fi
    mkdir -p "$(dirname -- "$target")"
    temporary="$(mktemp "${target}.sync.XXXXXX")"
    python - "$source" "$temporary" "$ROOT" <<'PY'
from pathlib import Path
import sys
source, target, root = map(Path, sys.argv[1:])
content = source.read_text(encoding="utf-8").replace(str(root), "@DOTFILES_DIR@")
target.write_text(content, encoding="utf-8")
PY
    chmod --reference="$source" "$temporary"
    if [[ -f "$target" ]] && cmp -s -- "$temporary" "$target"; then
        rm -f -- "$temporary"
        return 0
    fi
    mv -f -- "$temporary" "$target"
}

# Active user configs are the source of truth; the repository is the snapshot.
copy_config "$CONFIG_HOME/hypr/hyprland.lua" hypr/hyprland.lua
copy_config "$CONFIG_HOME/hypr/work.lua" hypr/work.lua
copy_config "$CONFIG_HOME/hypr/scripts/work.sh" hypr/scripts/work.sh
copy_config "$CONFIG_HOME/kitty/kitty.conf" kitty/kitty.conf
copy_config "$CONFIG_HOME/waybar/config.jsonc" waybar/config.jsonc
copy_config "$CONFIG_HOME/waybar/style.css" waybar/style.css
copy_config "$CONFIG_HOME/waybar/boot-cal.sh" waybar/boot-cal.sh
copy_config "$CONFIG_HOME/wofi/config" wofi/config
copy_config "$CONFIG_HOME/wofi/style.css" wofi/style.css
copy_config "$CONFIG_HOME/rofi/wifi.rasi" rofi/wifi.rasi
copy_config "$CONFIG_HOME/rofi/rofi-wifi-menu/rofi-wifi-menu.sh" rofi/rofi-wifi-menu/rofi-wifi-menu.sh
copy_config "$CONFIG_HOME/rofi/rofi-wifi-menu/README.md" rofi/rofi-wifi-menu/README.md

cd "$ROOT"
if ! git diff --cached --quiet; then
    echo "Refusing to commit: the Git index already contains staged user changes." >&2
    exit 1
fi

# Stage only the explicit config/project allowlist. Wallpapers and unrelated
# files in the working tree are intentionally left untouched.
git add -- \
    .gitignore \
    hypr/hyprland.lua kitty/kitty.conf \
    waybar/config.jsonc waybar/style.css waybar/boot-cal.sh \
    hypr/work.lua hypr/scripts/work.sh \
    wofi/config wofi/style.css \
    rofi/wifi.rasi rofi/rofi-wifi-menu/rofi-wifi-menu.sh rofi/rofi-wifi-menu/README.md \
    theme-switcher scripts/sync-dotfiles.sh \
    systemd/dotfiles-sync.service systemd/dotfiles-sync.timer \
    scripts/waybar-gpu.sh RiceKit

if git diff --cached --quiet; then
    echo "No config changes to sync."
    exit 0
fi

git commit -m "Sync active desktop configs"
git push origin HEAD
