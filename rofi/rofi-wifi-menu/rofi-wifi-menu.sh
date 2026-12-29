#!/usr/bin/env bash

export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus"

THEME_PATH="$HOME/.config/rofi/wifi.rasi"

# Проверяем NetworkManager
if ! command -v nmcli >/dev/null 2>&1; then
    notify-send "Wi-Fi" "nmcli не установлен"
    exit 1
fi

# Состояние Wi-Fi
wifi_state=$(nmcli radio wifi)

if [[ "$wifi_state" == "enabled" ]]; then
    toggle="󰖪  Disable Wi-Fi"
else
    toggle="󰖩  Enable Wi-Fi"
fi

# Получаем SSID
wifi_list=$(nmcli -t -f SSID,SECURITY device wifi list |
    awk -F: '
    $1 != "" {
        ssid=$1
        security=$2

        if (security == "")
            print ssid
        else
            print ssid
    }' |
    sort -u)

# Показываем меню
chosen_network=$(printf '%s\n%s\n' "$toggle" "$wifi_list" |
    rofi -dmenu -i \
    -p "Wi-Fi" \
    -theme "$THEME_PATH")

[[ -z "$chosen_network" ]] && exit 0

# Wi-Fi toggle
if [[ "$chosen_network" == "$toggle" ]]; then
    if [[ "$wifi_state" == "enabled" ]]; then
        nmcli radio wifi off
    else
        nmcli radio wifi on
    fi
    exit 0
fi

# Проверяем, есть ли сохранённое соединение
if nmcli -t -f NAME connection show | grep -Fxq "$chosen_network"; then
    nmcli connection up id "$chosen_network"
    exit 0
fi

# Запрашиваем пароль
wifi_password=$(rofi \
    -dmenu \
    -password \
    -p "Password" \
    -theme "$THEME_PATH" \
    -theme-str 'window { height: 120px; } listview { lines: 0; }')

[[ -z "$wifi_password" ]] && exit 0

# Подключаемся
nmcli device wifi connect "$chosen_network" password "$wifi_password"
