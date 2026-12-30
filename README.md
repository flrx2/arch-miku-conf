<div align="center">

![Arch Miku Conf — Hyprland desktop rice](docs/assets/QWER.png)

**Персональный рабочий стол Arch Linux на Hyprland с палитрой от обоев и аудиовиджетами.**

[Русский](#на-русском) · [English](#in-english)

![Arch Linux](https://img.shields.io/badge/Arch_Linux-supported-1793D1?style=flat-square&logo=archlinux&logoColor=white)
![Hyprland](https://img.shields.io/badge/Hyprland-Lua_config-58E1FF?style=flat-square)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=flat-square&logo=python&logoColor=white)

</div>

## На русском

Arch Miku Conf — rice для Hyprland со своим переключателем обоев, генератором общей палитры, Waybar и GTK-виджетами. При смене обоев палитра обновляется в терминале, панелях, лаунчерах, виджетах, рамках окон и поддерживаемых приложениях.

Установщик рассчитан на **Arch Linux x86_64** с Hyprland. Он устанавливает пакеты через `pacman`, разворачивает конфиги в `~/.config`, ставит тему курсора и сохраняет резервные копии перед заменой существующих файлов.

### Возможности

- **Обои и цвета:** выбор обоев или случайная смена. Читаемая палитра применяется к Kitty, Waybar, Wofi, Rofi, рамкам Hyprland и RiceKit.
- **Темы приложений:** Tauon, Firefox и Telegram используют общую палитру. Интерфейс Firefox и сайты получают тёмное оформление; у Telegram тёмная основа и акцент от обоев.
- **Waybar:** рабочие столы, часы, аудио, сеть, датчики системы и опциональная статистика NVIDIA GPU.
- **Аудиовиджет RiceKit:** выбор устройств ввода и вывода, общая и приложенческая громкость, mute, Bluetooth и автоматическое переключение Bluetooth ↔ проводной выход.
- **Аудиовизуализатор обоев:** Kwybars рисует контрастные пиксельные столбцы снизу примерно на треть экрана. В меню обоев остаётся переключатель включения.
- **Музыкальный виджет RiceKit:** управление Tauon, обложка и информация о треке, прошедшее и полное время, перемотка.
- **Hyprland:** Lua-конфиг для рабочих столов, окон, запуска приложений, медиаклавиш, яркости, скриншотов и старта сессии.
- **Терминал и меню:** Kitty с динамической палитрой, Wofi для запуска приложений и Rofi для Wi-Fi.
- **Необязательная Git-синхронизация:** пользовательский systemd-таймер может раз в час коммитить и отправлять выбранные конфиги в `origin`.

### Установка

Клонируй репозиторий в `~/dotfiles`, запусти установщик и подтверди установку пакетов:

```bash
git clone https://github.com/flrx2/arch-miku-conf.git ~/dotfiles
cd ~/dotfiles
./install.sh
```

Установщик запускает `pacman -Syu`, ставит основные зависимости и доступные дополнительные приложения, затем разворачивает конфиги. После установки выбери сессию **Hyprland** на экране входа и войди в систему. Начальная палитра создаётся при установке, а сохранённые обои восстанавливаются при запуске Hyprland.

Параметры установщика:

```bash
./install.sh --skip-packages   # развернуть конфиги без установки пакетов
./install.sh --yes             # пропустить подтверждения установщика и pacman
./install.sh --enable-sync     # включить необязательный почасовой Git sync
```

Для `--enable-sync` нужна настроенная Git-аутентификация для `origin`. По умолчанию таймер выключен. После `git pull` запусти `./install.sh` ещё раз, чтобы развернуть обновления.

### Зависимости

Основные пакеты ставятся из подключённых репозиториев Arch: Hyprland, Waybar, Kitty, Thunar, Wofi, Rofi, Python и GTK bindings, GTK Layer Shell, PipeWire, WirePlumber, Playerctl, BlueZ, `awww`, Hyprshot, управление яркостью, порталы и Nerd Fonts.

Также устанавливаются доступные пакеты Firefox, Telegram, Discord, Steam, OBS Studio и Tauon. Steam пропускается, если не включён `multilib`. Unity Hub и Ren'Py можно установить отдельно.

### Горячие клавиши

| Клавиши | Действие |
| --- | --- |
| `Super + Tab` | Открыть выбор обоев |
| `Super + Caps Lock` | Случайно сменить обои и обновить палитру |
| `Super + A` | Открыть аудиоустройства и управление громкостью |
| `Alt + X` | Открыть музыкальный виджет Tauon |
| `Super + T` | Обновить палитру и запустить Telegram |
| `Alt + S` | Запустить Tauon |
| `Super + Q` / `E` / `R` | Kitty / Thunar / Wofi |
| `Super + Z` / `X` / `D` / `O` | Firefox / Steam / Discord / OBS |
| `Super + 1–0` | Переключить рабочие столы 1–10 |
| `Super + Shift + 1–0` | Переместить окно на рабочие столы 1–10 |
| `Super + S` / `Super + W` | Открыть или скрыть спецпространство Spotify / work |
| `Print` | Выбрать область скриншота |
| `Shift + F1` / `F2` | Выключить компьютер / перезагрузить |

Медиаклавиши управляют воспроизведением и громкостью, клавиши яркости регулируют экран. Остальные бинды находятся в [`hypr/hyprland.lua`](hypr/hyprland.lua).

### Настройка тем приложений

Переключатель генерирует темы при смене обоев и при восстановлении сессии Hyprland.

- **Tauon:** тема `Arch Miku Dynamic` выбирается автоматически.
- **Firefox:** генерируется тёмный `userChrome.css` в профиле Firefox по умолчанию. После первой установки перезапусти браузер. Для сайтов включается предпочтение тёмной схемы.
- **Telegram:** файл темы создаётся в `~/.config/arch-miku/telegram/Arch Miku Dynamic.tdesktop-theme`. Один раз импортируй его через **Settings → Chat Settings → Choose from file**. Хоткей `Super + T` обновляет файл из текущей палитры перед запуском Telegram.

Сгенерированные файлы лежат в пользовательских каталогах настроек. В репозитории находится генератор, поэтому после клонирования их можно создать заново из палитры обоев.

### Структура репозитория

| Путь | Содержимое |
| --- | --- |
| [`hypr/`](hypr/) | Lua-конфиг Hyprland, рабочие столы и команды запуска |
| [`waybar/`](waybar/) | Раскладка, стили и модули состояния системы |
| [`theme-switcher/`](theme-switcher/) | Выбор обоев и генератор общей палитры |
| [`RiceKit/`](RiceKit/) | GTK-виджеты аудио и Tauon, автоматическое переключение выхода |
| [`kitty/`](kitty/) | Конфиг терминала и подключение палитры |
| [`wofi/`](wofi/) и [`rofi/`](rofi/) | Лаунчер приложений и Wi-Fi меню |
| [`walapper/`](walapper/) | Обои для переключателя тем |
| [`systemd/`](systemd/) | Необязательные сервис и таймер Git-синхронизации |
| [`install.sh`](install.sh) | Установка пакетов и развёртывание конфигов |

### Дополнительная настройка

- Добавь PNG, JPG, JPEG, WebP, BMP или GIF в `walapper/`.
- Параметры монитора можно задать в `hypr/hyprland.lua`; по умолчанию используются обнаруженные Hyprland настройки дисплея.
- Wi-Fi меню использует `nmcli` и требует NetworkManager.
- Статус NVIDIA GPU отображается при наличии `nvidia-smi`.
- Профили Bluetooth-аудио используют BlueZ, PipeWire и WirePlumber.

Подробнее: [руководство Theme Switcher](theme-switcher/README.md) и [руководство RiceKit](RiceKit/README.md).

### Удаление

Останови сессию Hyprland, удали развёрнутые конфиги из `~/.config` и тему курсора из `~/.local/share/icons/miku-cursor-linux`. Если включал Git sync, сначала отключи таймер:

```bash
systemctl --user disable --now dotfiles-sync.timer
```

Резервные копии `.bak.*` можно восстановить вручную. Установщик не удаляет пакеты, потому что они могут быть нужны другим приложениям.

---

## In English

## Overview

Arch Miku Conf is a Hyprland desktop rice with its own wallpaper picker, shared color generator, Waybar setup, and GTK widgets. Changing the wallpaper refreshes the palette used by the terminal, bars, launchers, widgets, window borders, and supported apps.

The installer targets **Arch Linux x86_64** with Hyprland. It installs packages with `pacman`, places the configs under `~/.config`, installs the cursor theme, and creates timestamped backups before replacing existing files.

## Features

- **Wallpaper and color themes:** choose a wallpaper or pick one at random. A readable palette is generated for Kitty, Waybar, Wofi, Rofi, Hyprland borders, and RiceKit.
- **App themes:** Tauon, Firefox, and Telegram use the generated palette. Firefox keeps a dark interface and dark page preference. Telegram uses dark surfaces with a changing wallpaper accent.
- **Waybar:** workspace controls, clock, audio, network, system sensors, and optional NVIDIA GPU status.
- **Wallpaper audio visualizer:** Kwybars draws high-contrast pixel bars along the bottom, about one third of the screen high. The wallpaper picker has a single on/off switch.
- **RiceKit audio widget:** choose output and input devices, adjust master and per-app volume, mute devices, and manage Bluetooth and automatic Bluetooth/wired switching.
- **RiceKit music widget:** control Tauon playback, view cover art and track details, see elapsed and total time, and seek through the current track.
- **Hyprland setup:** Lua configuration for workspaces, window controls, app shortcuts, multimedia keys, brightness, screenshots, and session startup.
- **Terminal and launchers:** themed Kitty, Wofi app launcher, and Rofi Wi-Fi menu.
- **Optional Git sync:** an hourly user systemd timer can commit and push configured dotfiles to `origin`.

## Install

Clone the repository to `~/dotfiles`, run the installer, and confirm package installation:

```bash
git clone https://github.com/flrx2/arch-miku-conf.git ~/dotfiles
cd ~/dotfiles
./install.sh
```

The installer runs `pacman -Syu`, installs core packages and available optional apps, and deploys the configuration. After it finishes, choose the **Hyprland** session at your login screen and sign in. The first palette is generated during installation; the saved wallpaper is restored when Hyprland starts.

Installer options:

```bash
./install.sh --skip-packages   # deploy configs without installing packages
./install.sh --yes             # skip installer and pacman confirmation prompts
./install.sh --enable-sync     # enable the optional hourly Git sync timer
```

`--enable-sync` needs Git authentication for the configured `origin`. The timer is off by default. After pulling repository updates, run `./install.sh` again to deploy them.

### Dependencies

Core packages come from the enabled Arch repositories. They include Hyprland, Waybar, Kitty, Thunar, Wofi, Rofi, Python and GTK bindings, GTK Layer Shell, PipeWire, WirePlumber, Playerctl, BlueZ, `awww`, Hyprshot, brightness controls, portals, and Nerd Fonts.

The installer also installs available packages for Firefox, Telegram, Discord, Steam, OBS Studio, and Tauon. Steam is skipped when `multilib` is not enabled. Unity Hub and Ren'Py are optional and can be installed separately.

## Key bindings

| Keys | Action |
| --- | --- |
| `Super + Tab` | Open the wallpaper picker |
| `Super + Caps Lock` | Apply a random wallpaper and refresh the palette |
| `Super + A` | Open the audio devices and volume widget |
| `Alt + X` | Open the Tauon music widget |
| `Super + T` | Refresh the palette, then launch Telegram |
| `Alt + S` | Launch Tauon |
| `Super + Q` / `E` / `R` | Kitty / Thunar / Wofi |
| `Super + Z` / `X` / `D` / `O` | Firefox / Steam / Discord / OBS |
| `Super + 1–0` | Switch workspaces 1–10 |
| `Super + Shift + 1–0` | Move the window to workspaces 1–10 |
| `Super + S` / `Super + W` | Toggle Spotify / work special workspace |
| `Print` | Select a screenshot region |
| `Shift + F1` / `F2` | Shut down / reboot |

Media keys control playback and volume. Brightness keys adjust the display. More bindings are in [`hypr/hyprland.lua`](hypr/hyprland.lua).

## App theme setup

The theme switcher regenerates app colors when a wallpaper is applied and during the Hyprland session restore.

- **Tauon:** the generated `Arch Miku Dynamic` theme is selected automatically.
- **Firefox:** the installer writes a dark `userChrome.css` theme into the default Firefox profile. Restart Firefox after the first install to load it. Websites receive Firefox's dark color-scheme preference.
- **Telegram:** the generated theme is saved to `~/.config/arch-miku/telegram/Arch Miku Dynamic.tdesktop-theme`. Import it once in Telegram through **Settings → Chat Settings → Choose from file**. Launching Telegram with `Super + T` refreshes the theme file from the current wallpaper palette first.

The generated app files live in the user configuration directories. The repository contains the generator, so a fresh clone can recreate them from its current wallpaper palette.

## Repository layout

| Path | Contents |
| --- | --- |
| [`hypr/`](hypr/) | Hyprland Lua config, workspace behavior, and startup commands |
| [`waybar/`](waybar/) | Bar layout, styling, and hardware status modules |
| [`theme-switcher/`](theme-switcher/) | Wallpaper picker and shared palette generator |
| [`RiceKit/`](RiceKit/) | Audio and Tauon GTK widgets, plus automatic output switching |
| [`kitty/`](kitty/) | Terminal config and generated palette integration |
| [`wofi/`](wofi/) and [`rofi/`](rofi/) | App launcher and Wi-Fi menu |
| [`walapper/`](walapper/) | Wallpapers used by the picker |
| [`systemd/`](systemd/) | Optional dotfiles Git sync service and timer |
| [`install.sh`](install.sh) | Package installation and config deployment |

## Configuration

- Add PNG, JPG, JPEG, WebP, BMP, or GIF wallpapers to `walapper/`.
- Set monitor-specific options in `hypr/hyprland.lua` if needed; the default config uses Hyprland's detected display settings.
- The Wi-Fi menu uses `nmcli` and expects NetworkManager.
- NVIDIA GPU status appears when `nvidia-smi` is available.
- Bluetooth audio profiles use BlueZ, PipeWire, and WirePlumber.
- The Telegram and Firefox theme generators are part of `theme-switcher/switcher.py`.

See the [Theme Switcher guide](theme-switcher/README.md) and [RiceKit guide](RiceKit/README.md) for component details.

## Uninstall

Stop the Hyprland session, remove the deployed configs from `~/.config`, and remove the cursor theme from `~/.local/share/icons/miku-cursor-linux`. If Git sync was enabled, disable its timer first:

```bash
systemctl --user disable --now dotfiles-sync.timer
```

Restore any `.bak.*` files manually. The installer does not remove packages, because they may be used by other applications.
