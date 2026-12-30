# RiceKit

RiceKit is the audio and music part of Arch Miku Conf. It provides two compact GTK 3 layer-shell popovers for Hyprland.

## Controls

- **Super + A:** output and input selectors, master mute and volume, application volume, Bluetooth status, and automatic Bluetooth/wired output switching.
- **Alt + X:** Tauon MPRIS controls, cover art, title and artist, elapsed and total time, seek slider, previous, play/pause, and next.
- **Wallpaper picker controls:** turn the transparent audio visualizer on or off, switch pixel bars / ASCII characters, and move it between the top and bottom edge. It follows the active wallpaper palette and captures the default output monitor.

The audio popover is started hidden with the Hyprland session and keeps its device list warm. Both popovers load the generated wallpaper palette and update their styling when it changes. Tauon uses the matching generated theme file too.

## Requirements

Arch packages installed by the repository installer include `python`, `python-numpy`, `python-gobject`, `gtk3`, `gtk-layer-shell`, `pipewire-pulse`, `wireplumber`, `playerctl`, and `bluez-utils`. The music widget expects Tauon to expose MPRIS metadata. Audio switching uses the PulseAudio compatibility commands provided by PipeWire.

## Run manually

```bash
python3 RiceKit/RiceKit.py audio
python3 RiceKit/RiceKit.py music
python3 RiceKit/visualizer.py toggle
```

The Bluetooth and wired output matching rules are in [`config/config.json`](config/config.json). Manual output selection turns automatic switching off; enable it again in the audio popup.
