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

- **Обои и единая палитра:** `Super + Tab` открывает пикер, `Super + Caps Lock` выбирает случайные обои без немедленного повтора. Палитра извлекается из обоев, автоматически корректируется для читаемого контраста и передаётся Kitty, Waybar, Wofi, Rofi, рамкам Hyprland, RiceKit, Tauon, Firefox и Telegram.
- **Fastfetch:** логотип подбирается по активным обоям: встроенный Arch, заполненное ASCII-сердце для `mi`, ASCII-арты Hollow Knight, Isaac, One Piece и Silksong, пиксельные арты Miku и Psyho. Цвет арта Мику следует акценту обоев. Открытые интерактивные Fish-сессии обновляют вывод Fastfetch при смене темы, когда командная строка свободна; если команда выполняется или набрана, обновление ждёт следующего prompt.
- **Темы приложений:** Tauon автоматически получает и выбирает `Arch Miku Dynamic`. Firefox получает тёмный `userChrome.css` и предпочтение тёмного оформления сайтов. Telegram получает тёмную тему с акцентом обоев; её нужно один раз импортировать в настройках Telegram.
- **Waybar:** сверху расположены рабочие столы и активное окно; в центре — переключение аудиоустройства, часы, язык и Bluetooth; справа — загрузка и температура CPU, загрузка и температура NVIDIA GPU (если доступна `nvidia-smi`), память, сеть, громкость и системный трей. Значок слева запускает загрузку Windows.
- **Аудиопанель RiceKit (`Super + A`):** выбор устройств вывода и ввода, громкость и mute, регуляторы громкости отдельных приложений, состояние Bluetooth и автоматическое переключение Bluetooth ↔ проводной выход. Ручной выбор выхода временно отключает автоматику; её можно включить переключателем в панели.
- **Музыкальная панель RiceKit (`Alt + X`):** управление Tauon через MPRIS, обложка, название, исполнитель и альбом, прошедшее и полное время, seek-слайдер, предыдущий трек, play/pause и следующий трек.
- **Пиксельная Мику-компаньонка:** находится в правом нижнем углу поверх рабочего стола, плавно меняет цвет вместе с палитрой. При смене трека рядом ненадолго появляется карточка с обложкой, названием и исполнителем.
- **Аудиовизуализатор обоев:** Kwybars рисует снизу 128 квадратных сегментированных столбцов высотой около 480 px. Чувствительность подстраивается автоматически; визуализатор скрывается в тишине, использует контрастный цвет палитры и прозрачность около 80%. В пикере обоев есть переключатель вкл/выкл.
- **Hyprland:** десять рабочих столов, анимированные переходы, направление фокуса стрелками, перемещение окон, полноэкранный/плавающий/pseudotile режимы, управление мышью, специальные пространства Spotify и work, запуск приложений, медиаклавиши, яркость и скриншоты.
- **Курсор и раскладка:** пиксельная тема курсора Miku; раскладки US/RU переключаются `Super + Space`.
- **Терминал и меню:** Kitty с палитрой обоев, Fish с алиасами и обновлением Fastfetch, Wofi для приложений, Rofi для подключения и управления Wi-Fi.
- **Необязательная Git-синхронизация:** пользовательский systemd-таймер раз в час коммитит и отправляет разрешённый список конфигов в `origin`; по умолчанию таймер выключен.

### Установка

Клонируй репозиторий в `~/dotfiles`, запусти установщик и подтверди установку пакетов:

```bash
git clone https://github.com/flrx2/arch-miku-conf.git ~/dotfiles
cd ~/dotfiles
./install.sh
```

Установщик запускает `pacman -Syu`, ставит основные зависимости и доступные дополнительные приложения, затем разворачивает конфиги. После установки выбери сессию **Hyprland** на экране входа и войди в систему. Начальная палитра создаётся при установке. При старте Hyprland восстанавливаются обои и запускаются Waybar, Miku-компаньон, Tauon в tray и скрытая аудиопанель RiceKit.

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
| `Super + U` / `Alt + R` | Unity Hub / Ren'Py |
| `Super + 1–0` | Переключить рабочие столы 1–10 |
| `Super + Shift + 1–0` | Переместить окно на рабочие столы 1–10 |
| `Super + S` / `Super + W` | Открыть или скрыть спецпространство Spotify / work |
| `Super + Shift + S` | Переместить окно в спецпространство Spotify |
| `Super + C` / `F` / `V` / `P` | Закрыть окно / полный экран / плавающее окно / псевдомозаика |
| `Super + ←` / `→` / `↑` / `↓` | Переместить фокус между окнами |
| `Print` | Выбрать область скриншота |
| `Shift + F1` / `F2` | Выключить компьютер / перезагрузить |

Медиаклавиши управляют воспроизведением Tauon, громкостью и микрофоном; клавиши яркости регулируют экран. `Super + левая кнопка мыши` перемещает окно, `Super + правая кнопка` меняет его размер. Остальные бинды находятся в [`hypr/hyprland.lua`](hypr/hyprland.lua).

### Настройка тем приложений

Переключатель генерирует темы при смене обоев и при восстановлении сессии Hyprland.

- **Tauon:** тема `Arch Miku Dynamic` выбирается автоматически.
- **Firefox:** генерируется тёмный `userChrome.css` в профиле Firefox по умолчанию. После первой установки перезапусти браузер. Для сайтов включается предпочтение тёмной схемы.
- **Telegram:** файл темы создаётся в `~/.config/arch-miku/telegram/Arch Miku Dynamic.tdesktop-theme`. Один раз импортируй его через **Settings → Chat Settings → Choose from file**. Хоткей `Super + T` обновляет файл из текущей палитры перед запуском Telegram.
- **Fastfetch:** при первом развёртывании конфиг ставится в `~/.config/fastfetch/config.jsonc`. При смене обоев логотип и его источник обновляются автоматически. Для уже открытых Fish-сессий один раз выполни `source ~/.config/fish/config.fish`; после этого Fastfetch перерисуется при свободной командной строке.

Сгенерированные файлы лежат в пользовательских каталогах настроек. В репозитории находится генератор, поэтому после клонирования их можно создать заново из палитры обоев.

### Структура репозитория

| Путь | Содержимое |
| --- | --- |
| [`hypr/`](hypr/) | Lua-конфиг Hyprland, рабочие столы и команды запуска |
| [`waybar/`](waybar/) | Раскладка, стили и модули состояния системы |
| [`theme-switcher/`](theme-switcher/) | Выбор обоев и генератор общей палитры |
| [`RiceKit/`](RiceKit/) | GTK-виджеты аудио и Tauon, автоматическое переключение выхода |
| [`fastfetch/`](fastfetch/) | Конфиг и ASCII/пиксельные логотипы для обоев |
| [`fish/`](fish/) | Fish startup, алиасы и безопасное обновление Fastfetch в открытой сессии |
| [`kitty/`](kitty/) | Конфиг терминала и подключение палитры |
| [`wofi/`](wofi/) и [`rofi/`](rofi/) | Лаунчер приложений и Wi-Fi меню |
| [`walapper/`](walapper/) | Обои для переключателя тем |
| [`curcors/`](curcors/) | Пиксельная тема курсора |
| [`systemd/`](systemd/) | Необязательные сервис и таймер Git-синхронизации |
| [`install.sh`](install.sh) | Установка пакетов и развёртывание конфигов |

### Дополнительная настройка

- Добавь PNG, JPG, JPEG, WebP, BMP или GIF в `walapper/`.
- Выход монитора, разрешение и частоту обновления настрой в блоке `hl.monitor` в `hypr/hyprland.lua`; в репозитории сейчас указан `DP-1` с `2560x1440@165`.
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

- **Wallpapers and shared palette:** `Super + Tab` opens the picker; `Super + Caps Lock` picks a random wallpaper without immediately repeating the last one. A readable, contrast-adjusted palette is applied to Kitty, Waybar, Wofi, Rofi, Hyprland borders, RiceKit, Tauon, Firefox, and Telegram.
- **Fastfetch:** the logo follows the wallpaper: built-in Arch, a filled ASCII heart for `mi`, ASCII art for Hollow Knight, Isaac, One Piece, and Silksong, and pixel art for Miku and Psyho. Miku's art is recolored to the wallpaper accent. Open interactive Fish sessions refresh Fastfetch when their command line is empty; if a command is running or typed, the refresh waits until the next prompt.
- **App themes:** Tauon automatically gets and selects the generated `Arch Miku Dynamic` theme. Firefox gets a dark `userChrome.css` and dark website preference. Telegram gets dark surfaces with the wallpaper accent; import its generated theme once in Telegram settings.
- **Waybar:** workspaces and active window on the left; audio device switch, clock, keyboard layout, and Bluetooth in the center; CPU load and temperature, NVIDIA GPU load and temperature (when `nvidia-smi` is available), memory, network, volume, and tray on the right. The left icon starts Windows.
- **RiceKit audio panel (`Super + A`):** select output and input devices, adjust volume and mute, control per-app volume, view Bluetooth status, and enable automatic Bluetooth/wired switching. Manually selecting an output pauses auto switching until it is re-enabled in the panel.
- **RiceKit music panel (`Alt + X`):** Tauon MPRIS controls, cover art, title, artist and album, elapsed and total time, a seek slider, previous, play/pause, and next.
- **Pixel Miku companion:** stays at the bottom-right of the desktop and smoothly changes color with the palette. A brief card with track cover, title, and artist appears when the track changes.
- **Wallpaper audio visualizer:** Kwybars draws 128 square, segmented bars along the bottom, around 480 px high. Sensitivity adjusts automatically; the visualizer hides in silence and uses a high-contrast wallpaper color at about 80% opacity. Toggle it in the wallpaper picker.
- **Hyprland:** ten workspaces, animated transitions, directional focus and window movement, fullscreen/floating/pseudotile modes, mouse move and resize, Spotify and work special workspaces, app shortcuts, media keys, brightness, and screenshots.
- **Cursor and keyboard layout:** a pixel Miku cursor theme; switch between US and RU layouts with `Super + Space`.
- **Terminal and menus:** Kitty with the wallpaper palette, Fish aliases and live Fastfetch refresh, Wofi app launcher, and Rofi Wi-Fi connection controls.
- **Optional Git sync:** a user systemd timer commits and pushes the configured allowlist to `origin` hourly; it is disabled by default.

## Install

Clone the repository to `~/dotfiles`, run the installer, and confirm package installation:

```bash
git clone https://github.com/flrx2/arch-miku-conf.git ~/dotfiles
cd ~/dotfiles
./install.sh
```

The installer runs `pacman -Syu`, installs core packages and available optional apps, and deploys the configuration. After it finishes, choose the **Hyprland** session at your login screen and sign in. The first palette is generated during installation. On Hyprland startup, the saved wallpaper is restored, then Waybar, the Miku companion, Tauon in the tray, and the hidden RiceKit audio panel start.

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
| `Super + U` / `Alt + R` | Unity Hub / Ren'Py |
| `Super + 1–0` | Switch workspaces 1–10 |
| `Super + Shift + 1–0` | Move the window to workspaces 1–10 |
| `Super + S` / `Super + W` | Toggle Spotify / work special workspace |
| `Super + Shift + S` | Move the window to the Spotify special workspace |
| `Super + C` / `F` / `V` / `P` | Close window / fullscreen / floating / pseudotile |
| `Super + ←` / `→` / `↑` / `↓` | Move focus between windows |
| `Print` | Select a screenshot region |
| `Shift + F1` / `F2` | Shut down / reboot |

Media keys control Tauon playback, volume, and microphone mute. Brightness keys adjust the display. `Super + left mouse button` moves a window; `Super + right mouse button` resizes it. More bindings are in [`hypr/hyprland.lua`](hypr/hyprland.lua).

## App theme setup

The theme switcher regenerates app colors when a wallpaper is applied and during the Hyprland session restore.

- **Tauon:** the generated `Arch Miku Dynamic` theme is selected automatically.
- **Firefox:** the installer writes a dark `userChrome.css` theme into the default Firefox profile. Restart Firefox after the first install to load it. Websites receive Firefox's dark color-scheme preference.
- **Telegram:** the generated theme is saved to `~/.config/arch-miku/telegram/Arch Miku Dynamic.tdesktop-theme`. Import it once in Telegram through **Settings → Chat Settings → Choose from file**. Launching Telegram with `Super + T` refreshes the theme file from the current wallpaper palette first.
- **Fastfetch:** the installer places the config at `~/.config/fastfetch/config.jsonc`. Wallpaper changes update the logo source automatically. In already-open Fish sessions, run `source ~/.config/fish/config.fish` once to enable safe in-place Fastfetch refreshes.

The generated app files live in the user configuration directories. The repository contains the generator, so a fresh clone can recreate them from its current wallpaper palette.

## Repository layout

| Path | Contents |
| --- | --- |
| [`hypr/`](hypr/) | Hyprland Lua config, workspace behavior, and startup commands |
| [`waybar/`](waybar/) | Bar layout, styling, and hardware status modules |
| [`theme-switcher/`](theme-switcher/) | Wallpaper picker and shared palette generator |
| [`RiceKit/`](RiceKit/) | Audio and Tauon GTK widgets, plus automatic output switching |
| [`fastfetch/`](fastfetch/) | Config and wallpaper-specific ASCII/pixel logos |
| [`fish/`](fish/) | Fish startup, aliases, and live Fastfetch refresh handling |
| [`kitty/`](kitty/) | Terminal config and generated palette integration |
| [`wofi/`](wofi/) and [`rofi/`](rofi/) | App launcher and Wi-Fi menu |
| [`walapper/`](walapper/) | Wallpapers used by the picker |
| [`curcors/`](curcors/) | Pixel cursor theme |
| [`systemd/`](systemd/) | Optional dotfiles Git sync service and timer |
| [`install.sh`](install.sh) | Package installation and config deployment |

## Configuration

- Add PNG, JPG, JPEG, WebP, BMP, or GIF wallpapers to `walapper/`.
- Set monitor output, resolution, and refresh rate in the `hl.monitor` block in `hypr/hyprland.lua`; the repository currently targets `DP-1` at `2560x1440@165`.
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
